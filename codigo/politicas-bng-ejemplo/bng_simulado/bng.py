"""El BNG simulado: abre las sesiones de las casas, pregunta a RADIUS, cuenta y obedece CoA.

Lo que hace, como un BNG de verdad (capítulos 03, 07, 09 y 15):
- por cada casa que se conecta manda un Access-Request; con el Accept abre la
  sesión (dirección, política) y manda el Accounting Start;
- cada `interim` segundos manda un Interim-Update con los bytes TOTALES desde el
  inicio, partidos en Octets + Gigawords cuando pasan de 4 GiB;
- escucha CoA y Disconnect (RFC 5176) y responde ACK o NAK con Error-Cause;
- si un servidor RADIUS no responde, pasa al siguiente (y, con --status-server,
  vigila a los caídos con Status-Server para volver a usarlos apenas reviven);
- su configuración (pools, perfiles, servidores) es la del modelo YANG y se cambia
  por NETCONF (netconf.py).

Lo que un BNG de verdad no tiene: el control de los laboratorios (control_api.py),
para provocar lo que en la red pasa solo: un corte de luz, un reinicio, un BNG ocupado.
"""
from __future__ import annotations

import asyncio
import copy
import ipaddress
import itertools
import random
import time
from dataclasses import dataclass, field

from pyrad import packet

from comun import acacias, inventario
from comun.pedidos import access_request, accounting_request, status_server
from comun.radius import SinRespuesta, atributos, describir, diccionario, enviar_async

from . import marcas


@dataclass
class Sesion:
    id: str
    casa: acacias.Casa
    usuario: str
    ip: str
    politica: dict
    inicio: float
    intervalo: int
    clase: bytes | None = None
    prefijo_v6: str | None = None
    session_timeout: int | None = None
    entrada: int = 0  # bytes desde la casa (subida)
    salida: int = 0  # bytes hacia la casa (bajada)
    uso: float = field(default_factory=lambda: random.uniform(0.05, 0.35))  # qué parte del plan usa
    proximo_interim: float = 0.0
    ultimo_conteo: float = field(default_factory=time.time)

    def resumen(self) -> dict:
        return {"sesion": self.id, "cliente": self.casa.cliente, "nombre": self.casa.nombre, "casa": self.casa.casa,
                "usuario": self.usuario, "ip": self.ip, "prefijo_v6": self.prefijo_v6, "politica": self.politica,
                "inicio": round(self.inicio), "duracion": int(time.time() - self.inicio),
                "bajada_bytes": self.salida, "subida_bytes": self.entrada, "interim": self.intervalo}


class BNG:
    def __init__(self, nombre: str, marca: str, secreto: str, config: dict, *, interim: int | None = None,
                 acelerar: float = 1.0, reconectar: float = 3.0, status_server: bool = False, detalle: bool = False,
                 nas_ip: str | None = None):
        self.nombre = nombre
        self.marca = marca.upper()
        self.secreto = secreto
        if nas_ip is None:
            nas_ip = inventario.inventario()["bng"].get(nombre, {}).get("nas_ip", "192.0.2.99")
        self.nas_ip = nas_ip
        self.config = config  # running: el modelo YANG
        self.interim_forzado = interim
        self.acelerar = acelerar
        self.reconectar = reconectar
        self.usar_status_server = status_server
        self.detalle = detalle
        self.dic = diccionario()
        self.sesiones: dict[str, Sesion] = {}
        self.casas = {c.linea or c.usuario: c for c in acacias.para_bng(nombre)}
        self.sin_luz: set[str] = set()  # casas apagadas por el laboratorio
        self.caidos: dict[str, float] = {}  # servidor RADIUS -> hasta cuándo no se usa
        self.ocupado = 0.0  # probabilidad de no poder atender un CoA (laboratorio)
        self.coa_recientes: dict[tuple, tuple[float, bytes]] = {}
        self.contadores = {"accept": 0, "reject": 0, "sin_radius": 0, "coa_ack": 0, "coa_nak": 0,
                           "disconnect": 0, "acct_perdidos": 0}
        self.netconf = None
        self.netconf_conexiones: dict = {}
        self._numeros = itertools.count(1)
        self._prefijo = {"BNG-NORTE-1": "N1", "BNG-NORTE-2": "N2", "BNG-SUR-1": "S1"}.get(nombre, "SIM")
        self._tareas: set = set()

    # ------------------------------------------------------------ utilidades
    def decir(self, texto: str) -> None:
        print(f"[{time.strftime('%H:%M:%S')}] [{self.nombre}] {texto}", flush=True)

    def tarea(self, corrutina):
        t = asyncio.get_running_loop().create_task(corrutina)
        self._tareas.add(t)
        t.add_done_callback(self._tareas.discard)
        return t

    def servidores(self) -> list[dict]:
        return sorted(self.config.get("radius", {}).get("servidor", []), key=lambda s: s.get("prioridad", 1))

    def perfiles(self) -> dict:
        return {p["nombre"]: p for p in self.config.get("perfil", [])}

    def aplicar_config(self, nueva: dict) -> None:
        """Lo llama NETCONF al confirmar (o al volver atrás)."""
        antes = {p["nombre"] for p in self.config.get("perfil", [])}
        self.config = copy.deepcopy(nueva)
        despues = set(self.perfiles())
        if antes != despues:
            self.decir(f"perfiles: {', '.join(sorted(despues))}")

    def sesion_de(self, clave: str) -> Sesion | None:
        """Busca por id de sesión, usuario (línea o PPPoE), IP o número de cliente."""
        if clave in self.sesiones:
            return self.sesiones[clave]
        for s in self.sesiones.values():
            if clave in (s.usuario, s.ip, str(s.casa.cliente), s.casa.casa):
                return s
        return None

    # ------------------------------------------------------------ RADIUS
    async def preguntar(self, pedido, contabilidad: bool = False):
        """Manda a RADIUS, con el servidor que toque. Devuelve (respuesta, servidor) o (None, None)."""
        ahora = time.time()
        candidatos = [s for s in self.servidores() if self.caidos.get(s["nombre"], 0) <= ahora]
        if not candidatos:  # todos caídos: se prueba igual con el primero
            candidatos = self.servidores()[:1]
        for servidor in candidatos:
            puerto = servidor.get("acct", 1813) if contabilidad else servidor.get("auth", 1812)
            try:
                respuesta, _ = await enviar_async(pedido, servidor["direccion"], puerto, espera=1.0, intentos=2)
                self.caidos.pop(servidor["nombre"], None)
                return respuesta, servidor["nombre"]
            except SinRespuesta:
                if servidor["nombre"] not in self.caidos or self.caidos[servidor["nombre"]] <= ahora:
                    self.decir(f"{servidor['nombre']} no responde: lo marco caído y paso al siguiente")
                # Sin Status-Server no hay forma de saber cuándo revive: se espera un rato a ciegas.
                self.caidos[servidor["nombre"]] = time.time() + (3600 if self.usar_status_server else 30)
        return None, None

    async def vigilar_servidores(self) -> None:
        """Status-Server cada 5 s a los servidores caídos: apenas uno responde, vuelve a la lista."""
        while True:
            await asyncio.sleep(5)
            for servidor in self.servidores():
                if servidor["nombre"] not in self.caidos:
                    continue
                pedido = status_server(self.secreto, self.nombre)
                try:
                    await enviar_async(pedido, servidor["direccion"], servidor.get("auth", 1812), espera=1.0, intentos=1)
                    self.caidos.pop(servidor["nombre"], None)
                    self.decir(f"Status-Server: {servidor['nombre']} volvió, lo uso otra vez")
                except SinRespuesta:
                    pass

    # ------------------------------------------------------------ sesiones
    def _ip_para(self, casa, a: dict) -> str | None:
        if a.get("Framed-IP-Address"):
            return a["Framed-IP-Address"]
        pool = next((p for p in self.config.get("pool", []) if p["nombre"] == a.get("Framed-Pool")), None)
        if pool is None:
            return None
        red = ipaddress.ip_network(pool["prefijo"])
        usadas = {s.ip for s in self.sesiones.values()}
        if casa.ip and ipaddress.ip_address(casa.ip) in red and casa.ip not in usadas:
            return casa.ip  # la misma de siempre (en la vida real, la que recuerda el DHCP)
        return next((str(ip) for ip in red.hosts() if str(ip) not in usadas), None)

    async def conectar(self, casa: acacias.Casa) -> Sesion | None:
        """Una casa se conecta: Access-Request; con el Accept, la sesión y el Start."""
        if (casa.linea or casa.usuario) in self.sin_luz:
            return None
        cuenta = casa.linea if casa.acceso == "ipoe" else casa.usuario
        if any(s.usuario == cuenta for s in self.sesiones.values()):
            return None  # ya tiene sesión
        # El número de sesión se reserva al pedir, no al recibir el Accept: así las sesiones se numeran
        # en el orden en que las casas se conectan aunque las respuestas lleguen desordenadas.
        numero = next(self._numeros)
        if casa.acceso == "ipoe":
            pedido = access_request(self.secreto, self.nombre, self.nas_ip, linea=casa.linea)
        else:
            pedido = access_request(self.secreto, self.nombre, self.nas_ip, usuario=casa.usuario, clave=casa.clave,
                                    chap=True, circuito=casa.linea, remoto=casa.ont_serie, mac=casa.mac,
                                    s_vlan=casa.s_vlan, c_vlan=casa.c_vlan)
        respuesta, servidor = await self.preguntar(pedido)
        if respuesta is None:
            self.contadores["sin_radius"] += 1
            self.decir(f"{cuenta}: ningún servidor RADIUS responde; la casa queda sin conexión y reintenta en 20 s")
            self.tarea(self._reintentar(casa, 20))
            return None
        if respuesta.code != packet.AccessAccept:
            self.contadores["reject"] += 1
            motivo = respuesta.get("Reply-Message", [""])[0]
            self.decir(f"{cuenta}: Access-Reject ({motivo}); la casa reintenta en 60 s")
            self.tarea(self._reintentar(casa, 60))
            return None
        a = atributos(respuesta)
        ignorados = [k for k in a if k not in marcas.acepta_en_accept(self.marca)]
        if ignorados:
            self.decir(f"{cuenta}: ignoro atributos que la marca {self.marca} no entiende: {', '.join(ignorados)}")
        politica = marcas.politica(self.marca, a)
        if self.marca == "X" and politica.get("perfil") not in self.perfiles():
            self.contadores["reject"] += 1
            self.decir(f"{cuenta}: RADIUS manda el perfil {politica.get('perfil')!r}, que no existe en mi configuración: no abro la sesión")
            return None
        ip = self._ip_para(casa, a)
        if ip is None:
            self.decir(f"{cuenta}: no hay dirección (pool {a.get('Framed-Pool')!r} inexistente o lleno)")
            return None
        intervalo = self.interim_forzado or int(a.get("Acct-Interim-Interval") or 900)
        s = Sesion(id=f"{self._prefijo}-{numero:06d}", casa=casa, usuario=cuenta, ip=ip,
                   politica=politica, inicio=time.time(), intervalo=intervalo, clase=respuesta.get("Class", [None])[0],
                   prefijo_v6=a.get("Delegated-IPv6-Prefix"), session_timeout=a.get("Session-Timeout"))
        s.proximo_interim = s.inicio + random.uniform(0.2, 1.0) * intervalo  # cada sesión con su fase
        self.sesiones[s.id] = s
        self.contadores["accept"] += 1
        if self.detalle or casa.nombre and not casa.nombre.startswith("Titular"):
            self.decir(f"sesión {s.id} abierta: {casa.nombre} ({cuenta}) {ip} política {politica} (por {servidor})")
        await self.contabilidad(s, "Start")
        return s

    async def _reintentar(self, casa, segundos: float) -> None:
        await asyncio.sleep(segundos * random.uniform(0.8, 1.2))
        await self.conectar(casa)

    async def contabilidad(self, s: Sesion, tipo: str, causa: str | None = None) -> bool:
        self._contar(s)
        pedido = accounting_request(self.secreto, self.nombre, self.nas_ip, tipo, sesion=s.id, usuario=s.usuario,
                                    circuito=s.casa.linea, ip=s.ip, entrada=s.entrada, salida=s.salida,
                                    duracion=int(time.time() - s.inicio), causa=causa, clase=s.clase)
        respuesta, _ = await self.preguntar(pedido, contabilidad=True)
        if respuesta is None:
            self.contadores["acct_perdidos"] += 1
            return False
        return True

    def _contar(self, s: Sesion) -> None:
        """Simula tráfico: la sesión usa una parte de su velocidad durante el tiempo que pasó."""
        ahora = time.time()
        dt = (ahora - s.ultimo_conteo) * self.acelerar
        s.ultimo_conteo = ahora
        bajada = s.politica.get("bajada_kbps") or self.perfiles().get(s.politica.get("perfil", ""), {}).get("bajada-kbps", 1000)
        subida = s.politica.get("subida_kbps") or self.perfiles().get(s.politica.get("perfil", ""), {}).get("subida-kbps", 1000)
        s.salida += int(bajada * 1000 / 8 * s.uso * dt)
        s.entrada += int(subida * 1000 / 8 * s.uso * 0.2 * dt)

    async def cerrar(self, s: Sesion, causa: str, enviar_stop: bool = True) -> None:
        self.sesiones.pop(s.id, None)
        if enviar_stop:
            await self.contabilidad(s, "Stop", causa)
        self.decir(f"sesión {s.id} cerrada ({s.usuario}): {causa}{'' if enviar_stop else ', SIN Stop'}")

    async def bucle_interim(self) -> None:
        """Cada segundo, manda los Interim-Update que vencieron (y cierra lo que llegó a su Session-Timeout)."""
        while True:
            await asyncio.sleep(1)
            ahora = time.time()
            for s in list(self.sesiones.values()):
                if s.session_timeout and ahora - s.inicio >= s.session_timeout:
                    await self.cerrar(s, "Session-Timeout")
                    self.tarea(self._reintentar(s.casa, self.reconectar))
                elif s.proximo_interim <= ahora:
                    s.proximo_interim = ahora + s.intervalo
                    self.tarea(self.contabilidad(s, "Interim-Update"))

    async def abrir_todas(self, cuantas: int | None = None, ritmo: float = 50.0) -> None:
        """Conecta las casas de a `ritmo` por segundo (todas a la vez sería una tormenta)."""
        casas = list(self.casas.values())[:cuantas] if cuantas is not None else list(self.casas.values())
        for i, casa in enumerate(casas):
            self.tarea(self.conectar(casa))
            if ritmo and i % max(1, int(ritmo)) == 0:
                await asyncio.sleep(1 if ritmo >= 1 else 1 / ritmo)
        await asyncio.sleep(2)
        self.decir(f"{len(self.sesiones)} sesiones abiertas de {len(casas)} casas")

    async def anunciar_arranque(self) -> None:
        """Accounting-On: «arranqué; lo que tenías abierto de mí ya no existe»."""
        pedido = accounting_request(self.secreto, self.nombre, self.nas_ip, "Accounting-On")
        respuesta, servidor = await self.preguntar(pedido, contabilidad=True)
        self.decir(f"Accounting-On {'enviado a ' + servidor if respuesta is not None else 'sin respuesta'}")

    # ------------------------------------------------------------ CoA y Disconnect
    async def atender_coa(self, datos: bytes, origen) -> bytes | None:
        permitidos = self.config.get("radius", {}).get("coa", {}).get("cliente-permitido", [])
        if permitidos and origen[0] not in permitidos:
            self.decir(f"CoA desde {origen[0]}, que no está en cliente-permitido: descartado")
            return None
        clave = (origen, datos[1], datos[4:20])
        guardada = self.coa_recientes.get(clave)
        if guardada and time.monotonic() - guardada[0] < 30:
            self.decir(f"CoA repetido (id {datos[1]}): repito la misma respuesta")
            return guardada[1]
        try:
            pedido = packet.CoAPacket(secret=self.secreto.encode(), dict=self.dic, packet=datos)
        except packet.PacketError:
            return None
        if not pedido.VerifyCoARequest():
            self.decir("CoA con firma inválida (¿otro secreto?): descartado")
            return None
        if pedido.message_authenticator and not pedido.verify_message_authenticator():
            self.decir("CoA con Message-Authenticator inválido: descartado")
            return None
        if self.ocupado and random.random() < self.ocupado:
            if random.random() < 0.5:
                self.decir("CoA: estoy ocupado y ni contesto (el que lo mandó tendrá que reintentar)")
                return None
            return self._nak(pedido, clave, "Resources-Unavailable", "estoy ocupado")
        if self.detalle:
            self.decir(describir(pedido, f"{origen[0]} -> {self.nombre}: "))
        respuesta = self._decidir_coa(pedido, clave)
        return respuesta

    def _nak(self, pedido, clave, causa: str, explicacion: str) -> bytes:
        r = pedido.CreateReply()
        r.code = packet.DisconnectNAK if pedido.code == packet.DisconnectRequest else packet.CoANAK
        r["Error-Cause"] = causa
        self.contadores["coa_nak"] += 1
        tipo = "Disconnect" if pedido.code == packet.DisconnectRequest else "CoA"
        self.decir(f"{tipo}-NAK {causa}: {explicacion}")
        crudo = r.ReplyPacket()
        self.coa_recientes[clave] = (time.monotonic(), crudo)
        return crudo

    def _decidir_coa(self, pedido, clave) -> bytes:
        a = atributos(pedido)
        tipo = "Disconnect" if pedido.code == packet.DisconnectRequest else "CoA"
        if a.get("NAS-Identifier") and a["NAS-Identifier"] != self.nombre:
            return self._nak(pedido, clave, "NAS-Identification-Mismatch",
                             f"el pedido es para {a['NAS-Identifier']} y yo soy {self.nombre}")
        reglas = marcas.MARCAS[self.marca]
        presentes = [k for k in reglas["identifica"] if k in a]
        if not presentes:
            otros = [k for k in ("Acct-Session-Id", "User-Name", "Framed-IP-Address") if k in a]
            explicacion = (f"la marca {self.marca} identifica la sesión solo con {', '.join(reglas['identifica'])}"
                           if otros else "no dice a qué sesión")
            return self._nak(pedido, clave, "Missing-Attribute", explicacion)
        s = None
        for k in presentes:
            s = next((x for x in self.sesiones.values() if
                      (k == "Acct-Session-Id" and x.id == a[k]) or (k == "User-Name" and x.usuario == a[k])
                      or (k == "Framed-IP-Address" and x.ip == a[k])), None)
            if s:
                break
        if s is None:
            return self._nak(pedido, clave, "Session-Context-Not-Found",
                             f"no tengo ninguna sesión con {', '.join(f'{k}={a[k]}' for k in presentes)}")
        if pedido.code == packet.DisconnectRequest:
            self.contadores["disconnect"] += 1
            self.tarea(self._desconectar(s))
            r = pedido.CreateReply()
            crudo = r.ReplyPacket()
            self.coa_recientes[clave] = (time.monotonic(), crudo)
            self.decir(f"Disconnect-ACK: cierro la sesión {s.id} ({s.casa.nombre}); la casa vuelve a entrar en {self.reconectar:g} s")
            return crudo
        cambios = {k: v for k, v in a.items() if k not in marcas.IDENTIFICADORES}
        no_soportados = [k for k in cambios if k not in reglas["coa_cambia"]]
        if no_soportados:
            return self._nak(pedido, clave, "Unsupported-Attribute",
                             f"no sé cambiar en caliente {', '.join(no_soportados)}")
        if not cambios:
            return self._nak(pedido, clave, "Invalid-Request", "el CoA no pide ningún cambio")
        nueva = marcas.politica(self.marca, cambios)
        if self.marca == "X" and "perfil" in nueva and nueva["perfil"] not in self.perfiles():
            return self._nak(pedido, clave, "Invalid-Attribute-Value",
                             f"el perfil {nueva['perfil']} no existe en mi configuración")
        for k in ("bajada_kbps", "subida_kbps"):
            if k in nueva and not 64 <= int(nueva[k]) <= 10_000_000:
                return self._nak(pedido, clave, "Invalid-Attribute-Value", f"{k}={nueva[k]} fuera de rango")
        antes = dict(s.politica)
        self._contar(s)
        if self.marca == "X" and "perfil" in nueva and "portal" not in nueva:
            s.politica.pop("portal", None)  # un perfil nuevo sin portal quita la redirección
        if self.marca == "Y" and "filtro" not in nueva and "bajada_kbps" in nueva:
            s.politica.pop("filtro", None)
            s.politica.pop("portal", None)
        s.politica.update(nueva)
        if "Session-Timeout" in cambios:
            s.session_timeout = int(time.time() - s.inicio) + int(cambios["Session-Timeout"])
        if "Acct-Interim-Interval" in cambios and not self.interim_forzado:
            s.intervalo = int(cambios["Acct-Interim-Interval"])
        self.contadores["coa_ack"] += 1
        r = pedido.CreateReply()
        crudo = r.ReplyPacket()
        self.coa_recientes[clave] = (time.monotonic(), crudo)
        igual = " (ya la tenía: no cambia nada, y está bien)" if antes == s.politica else ""
        self.decir(f"{tipo}-ACK sesión {s.id} ({s.casa.nombre}): {antes.get('perfil')} -> {s.politica.get('perfil')} "
                   f"sin cortar la sesión{igual}")
        # Muchos BNG avisan el cambio con un Interim-Update inmediato.
        self.tarea(self.contabilidad(s, "Interim-Update"))
        return crudo

    async def _desconectar(self, s: Sesion) -> None:
        await self.cerrar(s, "Admin-Reset")
        self.tarea(self._reintentar(s.casa, self.reconectar))

    # ------------------------------------------------------------ laboratorios
    async def cortar_luz(self, cuantas: int | None = None, sin_stop: bool = False) -> int:
        """Se va la luz en las casas: las sesiones se cierran (Lost-Carrier) o desaparecen sin Stop."""
        afectadas = list(self.sesiones.values())[:cuantas] if cuantas else list(self.sesiones.values())
        for s in afectadas:
            self.sin_luz.add(s.casa.linea or s.casa.usuario)  # la misma clave que self.casas
            await self.cerrar(s, "Lost-Carrier", enviar_stop=not sin_stop)
        return len(afectadas)

    async def volver_luz(self, dispersion: float = 0.0) -> int:
        """Vuelve la luz: todas las casas piden sesión a la vez (o repartidas en `dispersion` segundos)."""
        casas = [c for c in self.casas.values() if (c.linea or c.usuario) in self.sin_luz]
        self.sin_luz.clear()

        async def una(casa):
            if dispersion:
                await asyncio.sleep(random.uniform(0, dispersion))
            await self.conectar(casa)

        for casa in casas:
            self.tarea(una(casa))
        return len(casas)

    async def reiniciar(self, accounting_on: bool = True) -> int:
        """El BNG se reinicia: pierde todas las sesiones sin mandar ningún Stop."""
        n = len(self.sesiones)
        casas = [s.casa for s in self.sesiones.values()]
        self.sesiones.clear()
        self.decir(f"REINICIO: {n} sesiones perdidas sin Stop")
        await asyncio.sleep(1)
        if accounting_on:
            await self.anunciar_arranque()
        for casa in casas:
            self.tarea(self._reintentar(casa, 2))
        return n
