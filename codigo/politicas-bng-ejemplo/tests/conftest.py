"""Lo que comparten las pruebas: una base temporal y un inventario con puertos libres.

Las pruebas no usan los puertos de siempre (1812, 3799, 8302...): así corren
aunque tengas el servidor RADIUS o el BNG simulado levantados en otra terminal.
"""
from __future__ import annotations

import socket

import pytest
import yaml

from comun import inventario
from comun.radius import diccionario
from config_bng import datos as datos_cfg


def puerto_libre(tipo=socket.SOCK_DGRAM) -> int:
    with socket.socket(socket.AF_INET, tipo) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    """Base nueva en tmp_path e inventario.yaml con puertos libres. Devuelve los puertos."""
    puertos = {
        "auth": puerto_libre(), "acct": puerto_libre(),
        "coa_n1": puerto_libre(), "coa_s1": puerto_libre(),
        "netconf_n1": puerto_libre(socket.SOCK_STREAM), "control_n1": puerto_libre(socket.SOCK_STREAM),
    }
    inv = yaml.safe_load((inventario.RAIZ / "inventario.yaml").read_text(encoding="utf-8"))
    inv["bng"]["BNG-NORTE-1"].update(coa=puertos["coa_n1"], netconf=puertos["netconf_n1"], control=puertos["control_n1"])
    inv["bng"]["BNG-SUR-1"].update(coa=puertos["coa_s1"])
    inv["radius"]["radius-1"] = {"auth": puertos["auth"], "acct": puertos["acct"]}
    ruta_inv = tmp_path / "inventario.yaml"
    ruta_inv.write_text(yaml.safe_dump(inv), encoding="utf-8")
    monkeypatch.setenv("ABNG_INVENTARIO", str(ruta_inv))
    monkeypatch.setenv("ABNG_DB", str(tmp_path / "prueba.db"))
    monkeypatch.setenv("ABNG_ESPERA_BASE", "0.05")
    inventario.inventario.cache_clear()
    puertos["db"] = tmp_path / "prueba.db"
    puertos["tmp"] = tmp_path
    yield puertos
    inventario.inventario.cache_clear()


def config_de_prueba(nombre: str, puertos: dict) -> dict:
    """La configuración del BNG desde los datos del repositorio, apuntando a radius-1 en los puertos de prueba."""
    config = datos_cfg.cargar(nombre)
    config["radius"]["servidor"] = [{"nombre": "radius-1", "direccion": "127.0.0.1", "auth": puertos["auth"],
                                     "acct": puertos["acct"], "prioridad": 1}]
    return config


@pytest.fixture(scope="session")
def dic():
    return diccionario()
