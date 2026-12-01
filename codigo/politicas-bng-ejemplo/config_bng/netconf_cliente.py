"""Hablarle al BNG por NETCONF con ncclient (capítulo 11): leer, editar el candidato, validar y confirmar.

    with conectar("BNG-NORTE-1") as m:
        vivo = leer(m)                                   # get-config de running -> datos
        aplicar(m, datos, confirmar_en=60)               # candidate + validate + commit confirmado + confirmación

El commit confirmado es la red de seguridad: el BNG aplica el cambio pero lo
deshace solo si nadie lo confirma a tiempo, o si la sesión se corta antes.
Si el cambio dejó al BNG sin gestión, ni siquiera hace falta llegar a él para volver atrás.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET

from ncclient import manager
from ncclient.operations import RPCError

from comun import inventario

from . import modelo


def conectar(nombre_bng: str, timeout: int = 30):
    bng = inventario.bng(nombre_bng)
    usuario, clave = inventario.netconf_credenciales()
    return manager.connect(host=bng["host"], port=bng["netconf"], username=usuario, password=clave,
                           hostkey_verify=False, look_for_keys=False, allow_agent=False, timeout=timeout,
                           device_params={"name": "default"})


def leer(m, fuente: str = "running") -> dict:
    """La configuración del BNG como datos del modelo."""
    respuesta = m.get_config(source=fuente)
    return modelo.de_xml(ET.fromstring(respuesta.data_xml.encode() if isinstance(respuesta.data_xml, str)
                                       else respuesta.data_xml))


def config_xml(datos: dict) -> str:
    """Envuelve los datos en <config> para un edit-config."""
    return f'<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">{modelo.a_xml(datos)}</config>'


def editar_y_validar(m, datos: dict) -> None:
    """Deja `datos` en el candidato (reemplazando todo) y le pide al BNG que lo valide."""
    m.edit_config(target="candidate", config=config_xml(datos), default_operation="replace")
    m.validate(source="candidate")


def aplicar(m, datos: dict, confirmar_en: int | None = 60, confirmar: bool = True, persist: str | None = None,
            avisar=print) -> None:
    """Todo el camino: bloquear, editar el candidato, validar, commit (confirmado) y confirmar.

    confirmar=False deja el commit confirmado pendiente: si después se corta la sesión,
    el BNG vuelve atrás solo (es la práctica del capítulo 11).
    """
    with m.locked(target="candidate"):
        avisar("  lock candidate")
        editar_y_validar(m, datos)
        avisar("  edit-config (replace) en candidate y validate: ok")
        if confirmar_en:
            m.commit(confirmed=True, timeout=str(confirmar_en), persist=persist)
            avisar(f"  commit confirmado: aplicado; el BNG lo deshace solo en {confirmar_en} s si nadie confirma")
            if confirmar:
                m.commit(persist_id=persist) if persist else m.commit()
                avisar("  commit (confirmación): el cambio queda")
        else:
            m.commit()
            avisar("  commit: aplicado")


def explicar_error(e: RPCError) -> str:
    """El rpc-error del BNG en una línea: qué etiqueta, en qué ruta y por qué."""
    ruta = f" en {e.path}" if getattr(e, "path", None) else ""
    return f"{e.tag}{ruta}: {e.message}"
