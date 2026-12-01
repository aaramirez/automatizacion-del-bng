"""El servidor RADIUS del operador: autenticación (1812) y contabilidad (1813).

Cada Access-Request recorre cuatro etapas con los nombres de las secciones de
FreeRADIUS (capítulo 06), para que se puedan comparar:

    authorize     ¿quién es? Busca al suscriptor por la línea (IPoE) o por el usuario (PPPoE)
    authenticate  ¿es quien dice? Clave PAP o CHAP; en IPoE, la clave fija y la línea
    post-auth     ¿qué le toca? Según su estado y su plan arma el Access-Accept (o el Reject)
    accounting    (en el otro puerto) guarda la contabilidad y la tabla de sesiones

Lo que el servidor cuida además:
- un secreto por BNG: reconoce al BNG por su NAS-Identifier (en tu computadora todos
  salen de 127.0.0.1) y descarta lo que no viene firmado con el secreto de ESE BNG;
- exige Message-Authenticator en cada Access-Request (defensa contra Blast-RADIUS);
- retransmisiones: si el mismo pedido (mismo origen, identificador y autenticador)
  vuelve a llegar, responde exactamente los mismos bytes sin volver a decidir;
- Status-Server (RFC 5997): responde «estoy vivo» en los dos puertos.

Cada pedido deja una línea en pantalla y una línea JSON en registros/<servidor>.jsonl
(los registros estructurados del capítulo 16).
"""
from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path

from pyrad import packet

from comun import inventario
from comun.radius import NOMBRE_CODIGO, atributos, describir, diccionario, escuchar, nas_identifier

from . import base, contabilidad, estados
from .planes import PlanAbstracto, plan_para_suscriptor, traducir

INTERVALO_INTERIM = 900  # Acct-Interim-Interval: un aviso cada quince minutos
POOL_POR_BNG = {"BNG-NORTE-1": "ACACIAS-CGN", "BNG-NORTE-2": "ACACIAS-CGN", "BNG-SUR-1": "PINOS-CGN"}
POOL_V6 = {"BNG-NORTE-1": "NORTE1-WAN6", "BNG-NORTE-2": "NORTE1-WAN6", "BNG-SUR-1": "SUR1-WAN6"}
POOL_PPPOE = "CENTRO-CGN"  # las cuentas PPPoE del barrio antiguo


class Decision:
    """Lo que decidió el servidor sobre un pedido (para responder y para el registro)."""

    def __init__(self):
        self.aceptar = False
        self.motivo = ""
        self.suscriptor = None
        self.atributos: list[tuple[str, object]] = []
        self.etapas: list[str] = []

    def etapa(self, nombre: str, texto: str) -> None:
        self.etapas.append(f"[{nombre}] {texto}")


class ServidorRadius:
    def __init__(self, ruta_db=None, nombre: str = "radius-1", exigir_ma: bool = True, detalle: bool = False,
                 demora_base: float = 0.0, interim: int = INTERVALO_INTERIM, registros: str | Path = "registros",
                 silencio: bool = False):
        self.nombre = nombre
        self.con = base.conectar(ruta_db)
        self.dic = diccionario()
        self.exigir_ma = exigir_ma
        self.detalle = detalle
        self.silencio = silencio
        self.demora_base = demora_base  # para el capítulo 13: simula una base lenta
        self.interim = interim
        self.clientes = {b["nombre"]: b for b in inventario.todos_los_bng()}  # NAS-Identifier -> datos y secreto
        self.recientes: dict[tuple, tuple[float, bytes]] = {}  # caché de respuestas para retransmisiones
        self.contadores = {"accept": 0, "reject": 0, "descartados": 0, "retransmisiones": 0, "acct": 0}
        self.registro = None
        if registros:
            Path(registros).mkdir(exist_ok=True)
            self.registro = open(Path(registros) / f"{nombre}.jsonl", "a", encoding="utf-8")
        self._planes = None

    # ------------------------------------------------------------ utilidades
    def decir(self, texto: str) -> None:
        if not self.silencio:
            print(f"[{time.strftime('%H:%M:%S')}] {texto}", flush=True)

    def anotar(self, **campos) -> None:
        """Una línea JSON por pedido: quién, qué, resultado, motivo y cuánto tardó."""
        if self.registro:
            campos = {"ts": round(time.time(), 3), "servidor": self.nombre, **campos}
            self.registro.write(json.dumps(campos, ensure_ascii=False, default=str) + "\n")
            self.registro.flush()

    def planes(self):
        if self._planes is None:
            self._planes = base.planes(self.con)
        return self._planes

    def _identificar_bng(self, datos: bytes, origen):
        """Lee el NAS-Identifier (sin secreto todavía) y devuelve los datos de ese BNG, o None."""
        nas = nas_identifier(datos)
        return self.clientes.get(nas), nas

    def _retransmision(self, clave):
        ahora = time.monotonic()
        # Se olvidan las respuestas de hace más de 30 s (un BNG no reintenta tanto tiempo).
        for k in [k for k, (t, _) in self.recientes.items() if ahora - t > 30]:
            del self.recientes[k]
        guardada = self.recientes.get(clave)
        return guardada[1] if guardada else None

    # ------------------------------------------------------------ autenticación
    async def atender_auth(self, datos: bytes, origen) -> bytes | None:
        inicio = time.perf_counter()
        bng, nas = self._identificar_bng(datos, origen)
        if bng is None:
            self.contadores["descartados"] += 1
            self.decir(f"descartado: {nas or 'un BNG sin NAS-Identifier'} desde {origen[0]} no está en la lista de clientes")
            return None
        clave = (origen, datos[1], datos[4:20])  # origen, identificador y autenticador
        repetida = self._retransmision(clave)
        if repetida:
            self.contadores["retransmisiones"] += 1
            self.decir(f"{nas}: retransmisión del pedido {datos[1]}; repito la misma respuesta sin volver a decidir")
            self.anotar(nas=nas, tipo="retransmision", id=datos[1])
            return repetida
        pedido = packet.AuthPacket(secret=bng["secreto"].encode(), dict=self.dic, packet=datos)
        if pedido.message_authenticator:
            if not pedido.verify_message_authenticator():
                self.contadores["descartados"] += 1
                self.decir(f"{nas}: Message-Authenticator inválido (¿secreto equivocado?): descartado")
                self.anotar(nas=nas, tipo="descartado", motivo="firma-invalida")
                return None
        elif self.exigir_ma:
            self.contadores["descartados"] += 1
            self.decir(f"{nas}: pedido sin Message-Authenticator: descartado (se exige por Blast-RADIUS)")
            self.anotar(nas=nas, tipo="descartado", motivo="sin-message-authenticator")
            return None
        if pedido.code == packet.StatusServer:
            respuesta = pedido.CreateReply()
            respuesta["Reply-Message"] = f"{self.nombre} vivo"
            crudo = respuesta.ReplyPacket()
            self.decir(f"{nas}: Status-Server -> Access-Accept («{self.nombre} vivo»)")
            return crudo
        if pedido.code != packet.AccessRequest:
            return None
        if self.detalle:
            self.decir(describir(pedido, f"{nas} -> {self.nombre}: "))

        decision = self.decidir(pedido, bng)

        respuesta = pedido.CreateReply()  # copia el identificador y el autenticador del pedido
        if decision.aceptar:
            respuesta.code = packet.AccessAccept
            for nombre, valor in decision.atributos:
                respuesta.AddAttribute(nombre, valor)
            self.contadores["accept"] += 1
        else:
            respuesta.code = packet.AccessReject
            respuesta["Reply-Message"] = decision.motivo
            self.contadores["reject"] += 1
        crudo = respuesta.ReplyPacket()
        self.recientes[clave] = (time.monotonic(), crudo)
        ms = (time.perf_counter() - inicio) * 1000
        usuario = pedido.get("User-Name", ["?"])[0]
        s = decision.suscriptor
        resumen = f"{NOMBRE_CODIGO[respuesta.code]}"
        if decision.aceptar:
            resumen += f" {dict(decision.atributos).get('X-Perfil-Servicio') or dict(decision.atributos).get('Y-Nombre-Servicio', '')}"
        else:
            resumen += f" ({decision.motivo})"
        self.decir(f"{nas} pregunta por «{usuario}»{' (' + s['nombre'] + ')' if s else ''}: {resumen}  [{ms:.1f} ms]")
        if self.detalle:
            for e in decision.etapas:
                self.decir("    " + e)
            self.decir(describir(respuesta, f"{self.nombre} -> {nas}: "))
        self.anotar(nas=nas, tipo="auth", usuario=usuario, cliente=s["cliente"] if s else None,
                    resultado="accept" if decision.aceptar else "reject", motivo=decision.motivo,
                    plan=(s["plan"] if s else None), estado=(s["estado"] if s else None), ms=round(ms, 2))
        return crudo

    def buscar_suscriptor(self, usuario: str, circuito: str | None):
        """authorize: la búsqueda en la base. Se puede reemplazar (la solución del capítulo 13 le pone caché)."""
        if self.demora_base:
            time.sleep(self.demora_base)  # a propósito bloqueante: así se comporta una base saturada
        fila = base.por_linea(self.con, usuario) or base.por_usuario(self.con, usuario)
        if fila is None and circuito:
            fila = base.por_linea(self.con, circuito)
        return fila

    def decidir(self, pedido, bng) -> Decision:
        d = Decision()
        usuario = pedido.get("User-Name", [""])[0]
        circuito = pedido.get("ADSL-Agent-Circuit-Id", [None])[0]

        # ---- authorize: ¿quién es?
        s = self.buscar_suscriptor(usuario, circuito)
        if s is None:
            d.motivo = "línea o usuario desconocido"
            d.etapa("authorize", f"no encuentro «{usuario}» ni por línea ni por usuario")
            return d
        d.suscriptor = s
        d.etapa("authorize", f"es el cliente {s['cliente']} ({s['nombre']}, {s['acceso']}), plan {s['plan']}, estado {s['estado']}")

        # ---- authenticate: ¿es quien dice?
        if s["acceso"] == "ipoe":
            # La identidad es la línea; la clave es la misma para todas las sesiones IPoE.
            clave = self._clave(pedido)
            if clave is not None and clave != inventario.clave_ipoe():
                d.motivo = "clave IPoE incorrecta"
                d.etapa("authenticate", "la clave fija de IPoE no coincide")
                return d
            d.etapa("authenticate", "IPoE: la línea es la identidad")
        else:
            if "CHAP-Password" in pedido:
                ok = pedido.VerifyChapPasswd(s["clave"])
                metodo = "CHAP"
            else:
                ok = self._clave(pedido) == s["clave"]
                metodo = "PAP"
            if not ok:
                d.motivo = "clave incorrecta"
                d.etapa("authenticate", f"{metodo}: la clave no coincide")
                return d
            # Si la cuenta está atada a una línea, la línea que informa la OLT tiene que ser esa.
            if s["linea"] and circuito and circuito != s["linea"]:
                d.motivo = "la cuenta está atada a otra línea"
                d.etapa("authenticate", f"{metodo} bien, pero viene de «{circuito}» y la cuenta es de «{s['linea']}»")
                return d
            d.etapa("authenticate", f"{metodo}: clave correcta")

        # ---- post-auth: ¿qué le toca?
        estado = s["estado"]
        if not estados.acepta(estado):
            d.motivo = f"servicio en estado {estado}"
            d.etapa("post-auth", f"estado {estado}: {estados.RESPUESTA[estado]}")
            return d
        d.aceptar = True
        d.atributos = self.atributos_para(s, bng)
        d.etapa("post-auth", f"estado {estado}: {estados.RESPUESTA[estado]}; marca {bng['marca']}")
        return d

    def _clave(self, pedido):
        if "User-Password" not in pedido:
            return None
        return pedido.PwDecrypt(pedido["User-Password"][0])

    def plan_para(self, s) -> PlanAbstracto:
        """El plan abstracto que le toca según su estado (aquí no hay ninguna marca)."""
        return plan_para_suscriptor(s, self.planes())

    def atributos_para(self, s, bng) -> list[tuple[str, object]]:
        """Todo el Access-Accept: los atributos estándar, los del plan en la marca del BNG y las excepciones."""
        a: list[tuple[str, object]] = []
        # Dirección: la IP fija es un dato del cliente; si no tiene, que la saque del pool del BNG.
        if s["ip_fija"]:
            a.append(("Framed-IP-Address", s["ip_fija"]))
        else:
            a.append(("Framed-Pool", POOL_PPPOE if s["acceso"] == "pppoe" else POOL_POR_BNG.get(bng["nombre"], "ACACIAS-CGN")))
        if s["prefijo_v6"]:
            a.append(("Delegated-IPv6-Prefix", s["prefijo_v6"]))
            a.append(("Framed-IPv6-Pool", POOL_V6.get(bng["nombre"], "NORTE1-WAN6")))
        # El plan, traducido a la marca de este BNG (capítulo 04).
        a.extend(traducir(self.plan_para(s), bng["marca"]))
        # Tiempos y contabilidad.
        if s["estado"] == "en-prueba" and s["fin_prueba"]:
            a.append(("Session-Timeout", max(60, int(s["fin_prueba"] - time.time()))))
        a.append(("Acct-Interim-Interval", self.interim))
        plan_corto = s["plan"].removeprefix("PLAN-")
        a.append(("Class", f"cli={s['cliente']};plan={plan_corto}".encode()))
        # Excepciones: primero las del plan (grupo) y encima las del cliente, solo si la marca las entiende.
        for atributo, valor in base.excepciones(self.con, s["cliente"], s["plan"]).items():
            if atributo.startswith("X-") and bng["marca"] != "X":
                continue
            if atributo.startswith("Y-") and bng["marca"] != "Y":
                continue
            a = [(n, v) for n, v in a if n != atributo]  # la excepción reemplaza
            a.append((atributo, int(valor) if self.dic.attributes[atributo].type == "integer" else valor))
        return a

    # ------------------------------------------------------------ contabilidad
    async def atender_acct(self, datos: bytes, origen) -> bytes | None:
        bng, nas = self._identificar_bng(datos, origen)
        if bng is None:
            self.contadores["descartados"] += 1
            self.decir(f"contabilidad descartada: {nas or 'sin NAS-Identifier'} no es un cliente conocido")
            return None
        clave = ("acct", origen, datos[1], datos[4:20])
        repetida = self._retransmision(clave)
        if repetida:
            self.contadores["retransmisiones"] += 1
            self.decir(f"{nas}: contabilidad repetida (id {datos[1]}); ya la guardé, solo repito la respuesta")
            return repetida
        pedido = packet.AcctPacket(secret=bng["secreto"].encode(), dict=self.dic, packet=datos)
        if pedido.code == packet.StatusServer:
            if not pedido.VerifyAcctRequest():
                return None
            respuesta = pedido.CreateReply()
            respuesta["Reply-Message"] = f"{self.nombre} vivo"
            return respuesta.ReplyPacket()
        if not pedido.VerifyAcctRequest():
            self.contadores["descartados"] += 1
            self.decir(f"{nas}: la firma de la contabilidad no coincide con su secreto: descartada")
            return None
        if self.detalle:
            self.decir(describir(pedido, f"{nas} -> {self.nombre}: "))
        texto = contabilidad.registrar(self.con, self.nombre, nas, atributos(pedido))
        self.contadores["acct"] += 1
        self.decir(f"{nas} contabilidad: {texto}")
        self.anotar(nas=nas, tipo="acct", estado=str(pedido.get("Acct-Status-Type", ["?"])[0]),
                    usuario=pedido.get("User-Name", [None])[0], sesion=pedido.get("Acct-Session-Id", [None])[0])
        crudo = pedido.CreateReply().ReplyPacket()  # Accounting-Response: «guardado»
        self.recientes[clave] = (time.monotonic(), crudo)
        return crudo

    # ------------------------------------------------------------ arranque
    async def levantar(self, host: str = "127.0.0.1", auth: int = 1812, acct: int = 1813):
        transportes = [await escuchar(self.atender_auth, host, auth)]
        if acct:
            transportes.append(await escuchar(self.atender_acct, host, acct))
        return transportes


async def correr(**opciones) -> None:
    host, auth, acct = opciones.pop("host"), opciones.pop("auth"), opciones.pop("acct")
    servidor = ServidorRadius(**opciones)
    await servidor.levantar(host, auth, acct)
    n = servidor.con.execute("SELECT COUNT(*) FROM suscriptores").fetchone()[0]
    servidor.decir(f"{servidor.nombre}: autenticación en {host}:{auth}, contabilidad en {host}:{acct}; "
                   f"{n} suscriptores; clientes: {', '.join(servidor.clientes)}"
                   f"{'' if servidor.exigir_ma else '; NO exige Message-Authenticator'}")
    await asyncio.Event().wait()  # corre hasta Ctrl+C
