"""NETCONF del BNG simulado (RFC 6241 sobre SSH, RFC 6242), en versión de curso (capítulo 11).

Lo que hay:
- dos almacenes: `running` (lo que el BNG usa) y `candidate` (el borrador que se edita);
- get, get-config, edit-config (solo sobre candidate; merge o replace, y
  nc:operation="delete" en un elemento de lista), validate, commit, discard-changes,
  lock, unlock, close-session y cancel-commit;
- el commit confirmado (:confirmed-commit:1.1): <commit><confirmed/><confirm-timeout>60</confirm-timeout></commit>
  aplica el cambio y arranca un reloj. Si nadie lo confirma con otro <commit/> antes
  de que venza, o si la sesión se corta antes (sin <persist>), el BNG VUELVE SOLO a
  la configuración anterior;
- validación contra el modelo YANG del curso (config_bng/yang/ejemplo-bng.yang):
  lo que no cumple se responde con rpc-error y no entra.

Solo el marco de NETCONF 1.0 (cada mensaje termina en ]]>]]>). get-config devuelve
siempre la configuración entera (sin filtros).
"""
from __future__ import annotations

import asyncio
import copy
import time
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import asyncssh

from comun import inventario
from config_bng import modelo

NC = "urn:ietf:params:xml:ns:netconf:base:1.0"
FIN = "]]>]]>"
CAPACIDADES = [
    "urn:ietf:params:netconf:base:1.0",
    "urn:ietf:params:netconf:capability:candidate:1.0",
    "urn:ietf:params:netconf:capability:confirmed-commit:1.0",
    "urn:ietf:params:netconf:capability:confirmed-commit:1.1",
    "urn:ietf:params:netconf:capability:validate:1.0",
    "urn:ietf:params:netconf:capability:validate:1.1",
    f"{modelo.NS}?module=ejemplo-bng&revision=2026-11-30",
]


class ErrorRPC(Exception):
    def __init__(self, etiqueta: str, mensaje: str, ruta: str = ""):
        super().__init__(mensaje)
        self.etiqueta, self.mensaje, self.ruta = etiqueta, mensaje, ruta


def _local(etiqueta: str) -> str:
    return etiqueta.split("}", 1)[-1]


def _hijo(elemento, nombre: str):
    for h in elemento:
        if _local(h.tag) == nombre:
            return h
    return None


def _mezclar(base, nuevo, nodo: modelo.Nodo):
    """edit-config con operación merge: campo por campo; las listas se juntan por su clave."""
    salida = copy.deepcopy(base)
    for nombre, valor in nuevo.items():
        hijo = nodo.hijos.get(nombre)
        if hijo is None or hijo.tipo in ("leaf", "leaf-list"):
            salida[nombre] = valor
        elif hijo.tipo == "container":
            salida[nombre] = _mezclar(salida.get(nombre, {}), valor, hijo)
        else:  # list
            actuales = {e.get(hijo.clave): e for e in salida.get(nombre, [])}
            for elemento in valor:
                k = elemento.get(hijo.clave)
                if elemento.pop("__borrar__", False):
                    actuales.pop(k, None)
                else:
                    actuales[k] = _mezclar(actuales.get(k, {}), elemento, hijo)
            salida[nombre] = list(actuales.values())
    return salida


def _marcar_borrados(elemento_xml, datos, nodo: modelo.Nodo):
    """Pasa nc:operation="delete"/"remove" de los elementos de lista a una marca en los datos."""
    for hijo_xml in elemento_xml:
        nombre = _local(hijo_xml.tag)
        hijo = nodo.hijos.get(nombre)
        if hijo is None or hijo.tipo not in ("list", "container"):
            continue
        if hijo.tipo == "container":
            _marcar_borrados(hijo_xml, datos.get(nombre, {}), hijo)
            continue
        operacion = hijo_xml.get(f"{{{NC}}}operation")
        clave_xml = _hijo(hijo_xml, hijo.clave)
        clave = (clave_xml.text or "").strip() if clave_xml is not None else None
        for e in datos.get(nombre, []):
            if str(e.get(hijo.clave)) == clave and operacion in ("delete", "remove"):
                e["__borrar__"] = True


class Almacenes:
    """running, candidate y el commit confirmado pendiente."""

    def __init__(self, bng):
        self.bng = bng  # el BNG simulado: running vive en bng.config
        self.candidato: dict | None = None  # None = igual a running
        self.dueno_bloqueo: int | None = None
        self.pendiente: dict | None = None  # {"anterior", "sesion", "persist", "tarea", "vence"}

    def running(self) -> dict:
        return self.bng.config

    def candidate(self) -> dict:
        return copy.deepcopy(self.candidato if self.candidato is not None else self.bng.config)

    def editar(self, config_xml, defecto: str) -> None:
        bng_xml = next((e for e in config_xml.iter() if _local(e.tag) == "bng"), None)
        if bng_xml is None:
            raise ErrorRPC("unknown-element", f"edit-config espera <bng xmlns=\"{modelo.NS}\">")
        nuevo = modelo.de_xml(bng_xml)
        if defecto == "replace" or bng_xml.get(f"{{{NC}}}operation") == "replace":
            self.candidato = modelo.con_defectos(nuevo)
        else:
            _marcar_borrados(bng_xml, nuevo, modelo.esquema())
            self.candidato = modelo.con_defectos(_mezclar(self.candidate(), nuevo, modelo.esquema()))
        # Se valida ya: un dato fuera del modelo no llega ni al borrador.
        errores = modelo.validar(self.candidato, extra=False)
        if errores:
            self.candidato = None
            e = errores[0]
            raise ErrorRPC("invalid-value", e.mensaje + (f" (y {len(errores) - 1} errores más)" if len(errores) > 1 else ""), e.ruta)

    def validar(self) -> None:
        errores = modelo.validar(self.candidate())
        if errores:
            e = errores[0]
            raise ErrorRPC("invalid-value", e.mensaje, e.ruta)

    def confirmar(self, sesion: int, op) -> str:
        """commit: aplica el candidato. Con <confirmed/>, deja un reloj para volver atrás."""
        confirmado = _hijo(op, "confirmed") is not None
        persist = _hijo(op, "persist")
        persist = (persist.text or "").strip() if persist is not None else None
        persist_id = _hijo(op, "persist-id")
        persist_id = (persist_id.text or "").strip() if persist_id is not None else None
        espera = _hijo(op, "confirm-timeout")
        espera = int(espera.text) if espera is not None and espera.text else 600

        if self.pendiente and not confirmado:
            # Un <commit/> mientras hay uno confirmado pendiente: es la CONFIRMACIÓN.
            if self.pendiente["persist"] and persist_id != self.pendiente["persist"]:
                raise ErrorRPC("invalid-value", "hay un commit confirmado con persist: confírmalo con su <persist-id>")
            if not self.pendiente["persist"] and self.pendiente["sesion"] != sesion:
                raise ErrorRPC("in-use", f"el commit confirmado pendiente es de la sesión {self.pendiente['sesion']}")
            self._aplicar_candidato()
            self.pendiente["tarea"].cancel()
            self.pendiente = None
            self.bng.decir("[netconf] commit confirmado: el cambio queda")
            return "confirmado"
        self.validar()
        if confirmado and self.pendiente is None:
            anterior = copy.deepcopy(self.bng.config)
            self._aplicar_candidato()
            self.pendiente = {"anterior": anterior, "sesion": sesion, "persist": persist, "vence": time.time() + espera,
                              "tarea": asyncio.get_running_loop().create_task(self._vencer(espera))}
            self.bng.decir(f"[netconf] commit con confirmación: aplicado; si nadie lo confirma en {espera} s, vuelvo atrás")
            return "pendiente"
        if confirmado:  # otro commit confirmado: extiende el plazo
            self._aplicar_candidato()
            self.pendiente["tarea"].cancel()
            self.pendiente["tarea"] = asyncio.get_running_loop().create_task(self._vencer(espera))
            self.pendiente["vence"] = time.time() + espera
            return "extendido"
        self._aplicar_candidato()
        self.bng.decir("[netconf] commit: configuración nueva en running")
        return "aplicado"

    def _aplicar_candidato(self) -> None:
        if self.candidato is not None:
            self.bng.aplicar_config(self.candidato)
            self.candidato = None

    async def _vencer(self, espera: int) -> None:
        await asyncio.sleep(espera)
        self.volver_atras(f"pasaron {espera} s y nadie confirmó")

    def volver_atras(self, motivo: str) -> None:
        if not self.pendiente:
            return
        anterior = self.pendiente["anterior"]
        self.pendiente["tarea"].cancel()
        self.pendiente = None
        self.candidato = None
        self.bng.aplicar_config(anterior)
        self.bng.decir(f"[netconf] {motivo}: VUELVO SOLO a la configuración anterior")

    def sesion_cerrada(self, sesion: int) -> None:
        if self.dueno_bloqueo == sesion:
            self.dueno_bloqueo = None
            self.candidato = None  # al soltar el bloqueo se descarta el borrador (RFC 6241, 7.5)
        if self.pendiente and self.pendiente["sesion"] == sesion and not self.pendiente["persist"]:
            self.volver_atras("la sesión NETCONF se cortó antes de confirmar")


def _respuesta(rpc, cuerpo: str) -> str:
    atributos = "".join(f' {k}="{escape(v)}"' for k, v in rpc.attrib.items() if "}" not in k)
    return f'<?xml version="1.0" encoding="UTF-8"?><rpc-reply xmlns="{NC}"{atributos}>{cuerpo}</rpc-reply>'


def _error(e: ErrorRPC) -> str:
    ruta = f"<error-path>{escape(e.ruta)}</error-path>" if e.ruta else ""
    return (f"<rpc-error><error-type>application</error-type><error-tag>{e.etiqueta}</error-tag>"
            f"<error-severity>error</error-severity>{ruta}"
            f'<error-message xml:lang="es">{escape(e.mensaje)}</error-message></rpc-error>')


def atender(alm: Almacenes, sesion: int, texto: str) -> tuple[str, bool]:
    """Procesa un <rpc>. Devuelve (respuesta, cerrar_sesion)."""
    try:
        rpc = ET.fromstring(texto)
    except ET.ParseError as e:
        return _respuesta(ET.Element("rpc"), _error(ErrorRPC("malformed-message", str(e)))), False
    if len(rpc) == 0:
        return _respuesta(rpc, _error(ErrorRPC("missing-element", "rpc vacío"))), False
    op = rpc[0]
    nombre = _local(op.tag)
    try:
        if nombre in ("get-config", "get"):
            fuente = "running"
            origen = _hijo(op, "source")
            if origen is not None and len(origen):
                fuente = _local(origen[0].tag)
            datos = alm.running() if fuente == "running" else alm.candidate()
            return _respuesta(rpc, f"<data>{modelo.a_xml(datos)}</data>"), False
        if nombre == "edit-config":
            destino = _hijo(op, "target")
            destino = _local(destino[0].tag) if destino is not None and len(destino) else ""
            if destino != "candidate":
                raise ErrorRPC("operation-not-supported", "este BNG solo acepta edit-config sobre <candidate/> y después <commit/>")
            if alm.dueno_bloqueo not in (None, sesion):
                raise ErrorRPC("in-use", f"el candidato está bloqueado por la sesión {alm.dueno_bloqueo}")
            defecto = _hijo(op, "default-operation")
            defecto = defecto.text.strip() if defecto is not None and defecto.text else "merge"
            config = _hijo(op, "config")
            if config is None:
                raise ErrorRPC("missing-element", "edit-config necesita <config>")
            alm.editar(config, defecto)
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "validate":
            alm.validar()
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "commit":
            alm.confirmar(sesion, op)
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "cancel-commit":
            if not alm.pendiente:
                raise ErrorRPC("operation-failed", "no hay ningún commit confirmado pendiente")
            alm.volver_atras("cancel-commit")
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "discard-changes":
            alm.candidato = None
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "lock":
            if alm.dueno_bloqueo not in (None, sesion):
                raise ErrorRPC("lock-denied", f"bloqueado por la sesión {alm.dueno_bloqueo}")
            alm.dueno_bloqueo = sesion
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "unlock":
            if alm.dueno_bloqueo == sesion:
                alm.dueno_bloqueo = None
            return _respuesta(rpc, "<ok/>"), False
        if nombre == "close-session":
            return _respuesta(rpc, "<ok/>"), True
        raise ErrorRPC("operation-not-supported", f"la operación {nombre} no está soportada")
    except ErrorRPC as e:
        return _respuesta(rpc, _error(e)), False


def _hola(sesion: int) -> str:
    capacidades = "".join(f"<capability>{escape(c)}</capability>" for c in CAPACIDADES)
    return (f'<?xml version="1.0" encoding="UTF-8"?><hello xmlns="{NC}"><capabilities>{capacidades}'
            f"</capabilities><session-id>{sesion}</session-id></hello>{FIN}")


class _Autenticacion(asyncssh.SSHServer):
    def begin_auth(self, username: str) -> bool:
        return True

    def password_auth_supported(self) -> bool:
        return True

    def validate_password(self, username: str, password: str) -> bool:
        return (username, password) == inventario.netconf_credenciales()


def _crear_sesion(alm: Almacenes):
    contador = {"n": 0}

    async def sesion(proceso: asyncssh.SSHServerProcess) -> None:
        if proceso.subsystem != "netconf":
            proceso.stdout.write("Este puerto solo habla NETCONF (subsistema netconf).\n")
            proceso.exit(1)
            return
        contador["n"] += 1
        numero = contador["n"]
        alm.bng.netconf_conexiones[numero] = proceso.channel.get_connection()
        alm.bng.decir(f"[netconf] sesión {numero} abierta")
        try:
            proceso.stdout.write(_hola(numero))
            buffer, saludado = "", False
            while True:
                trozo = await proceso.stdin.read(65536)
                if not trozo:
                    break
                buffer += trozo
                while FIN in buffer:
                    mensaje, buffer = buffer.split(FIN, 1)
                    if not saludado:  # el primer mensaje del cliente es su <hello>
                        saludado = True
                        continue
                    respuesta, cerrar = atender(alm, numero, mensaje.strip())
                    proceso.stdout.write(respuesta + FIN)
                    if cerrar:
                        proceso.exit(0)
                        return
            proceso.exit(0)
        except (asyncssh.Error, ConnectionError, BrokenPipeError, OSError):
            pass
        finally:
            alm.bng.netconf_conexiones.pop(numero, None)
            alm.bng.decir(f"[netconf] sesión {numero} cerrada")
            alm.sesion_cerrada(numero)

    return sesion


async def levantar_netconf(bng, host: str, puerto: int):
    alm = Almacenes(bng)
    bng.netconf = alm
    clave_host = asyncssh.generate_private_key("ecdsa-sha2-nistp256")
    return await asyncssh.create_server(
        _Autenticacion, host, puerto, server_host_keys=[clave_host],
        process_factory=_crear_sesion(alm), encoding="utf-8", line_editor=False,
        gss_host=None,  # sin Kerberos/GSSAPI: en Windows demora cada conexión casi un segundo
    )
