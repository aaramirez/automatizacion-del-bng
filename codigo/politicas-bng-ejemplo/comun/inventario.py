"""Lee inventario.yaml y secretos.yaml (en la raíz del proyecto).

Un secreto se puede reemplazar con una variable de entorno, sin tocar archivos:
    ABNG_SECRETO_BNG_NORTE_1=otro    (el nombre del BNG en mayúsculas y con _)
Otro inventario (las pruebas usan uno con puertos libres): ABNG_INVENTARIO=ruta.yaml
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent


@lru_cache
def inventario() -> dict:
    ruta = Path(os.environ.get("ABNG_INVENTARIO") or RAIZ / "inventario.yaml")
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


@lru_cache
def _secretos() -> dict:
    return yaml.safe_load((RAIZ / "secretos.yaml").read_text(encoding="utf-8"))


def bng(nombre: str) -> dict:
    """Los datos de un BNG del inventario, con su nombre y su secreto."""
    try:
        datos = dict(inventario()["bng"][nombre])
    except KeyError:
        raise KeyError(f"{nombre} no está en inventario.yaml") from None
    datos["nombre"] = nombre
    datos["host"] = datos.get("host", "127.0.0.1")
    datos["secreto"] = secreto_radius(nombre)
    return datos


def todos_los_bng() -> list[dict]:
    return [bng(n) for n in inventario()["bng"]]


def secreto_radius(nombre_bng: str) -> str:
    variable = "ABNG_SECRETO_" + nombre_bng.upper().replace("-", "_")
    return os.environ.get(variable) or _secretos()["radius"][nombre_bng]


def netconf_credenciales() -> tuple[str, str]:
    n = _secretos()["netconf"]
    return os.environ.get("ABNG_NETCONF_USUARIO", n["usuario"]), os.environ.get("ABNG_NETCONF_CLAVE", n["clave"])


def clave_ipoe() -> str:
    return os.environ.get("ABNG_CLAVE_IPOE", _secretos()["clave_ipoe"])


def radius_servidores() -> dict:
    return inventario()["radius"]
