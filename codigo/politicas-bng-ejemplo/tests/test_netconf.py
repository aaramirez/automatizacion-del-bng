"""NETCONF contra el BNG simulado: candidato, validación y el commit confirmado que se deshace solo."""
from __future__ import annotations

import asyncio
import copy
import time

import pytest
from ncclient.operations import RPCError

from bng_simulado.bng import BNG
from bng_simulado.netconf import levantar_netconf
from comun import inventario
from comun.radius import correr
from config_bng import netconf_cliente

from .conftest import config_de_prueba


@pytest.fixture
def bng_netconf(entorno):
    """Un BNG-NORTE-1 con NETCONF en un hilo aparte (ncclient es síncrono)."""
    import threading

    listo = threading.Event()
    estado = {}

    def en_hilo():
        async def principal():
            inv = inventario.bng("BNG-NORTE-1")
            bng = BNG("BNG-NORTE-1", "X", inv["secreto"], config_de_prueba("BNG-NORTE-1", entorno))
            bng.decir = lambda texto: estado.setdefault("registro", []).append(texto)
            servidor = await levantar_netconf(bng, "127.0.0.1", inv["netconf"])
            estado["bng"], estado["bucle"] = bng, asyncio.get_running_loop()
            estado["parar"] = asyncio.Event()
            listo.set()
            await estado["parar"].wait()
            servidor.close()

        correr(principal())

    hilo = threading.Thread(target=en_hilo, daemon=True)
    hilo.start()
    listo.wait(10)
    yield estado
    estado["bucle"].call_soon_threadsafe(estado["parar"].set)
    hilo.join(5)


POOL_DE_PRUEBA = "PRUEBA-CGN"  # no ACACIAS-2-CGN: el capítulo 10 te pide agregarlo a mano a los datos


def _con_pool_nuevo(config):
    nueva = copy.deepcopy(config)
    nueva["pool"].append({"nombre": POOL_DE_PRUEBA, "tipo": "cgnat", "prefijo": "100.64.24.0/22", "descripcion": "prueba"})
    return nueva


def test_commit_confirmado_y_confirmacion(bng_netconf):
    bng = bng_netconf["bng"]
    nueva = _con_pool_nuevo(bng.config)
    with netconf_cliente.conectar("BNG-NORTE-1") as m:
        assert netconf_cliente.leer(m) == bng.config
        netconf_cliente.aplicar(m, nueva, confirmar_en=30, avisar=lambda t: None)
    assert any(p["nombre"] == POOL_DE_PRUEBA for p in bng.config["pool"])
    assert bng.netconf.pendiente is None


def test_cortar_antes_de_confirmar_vuelve_atras(bng_netconf):
    bng = bng_netconf["bng"]
    original = copy.deepcopy(bng.config)
    m = netconf_cliente.conectar("BNG-NORTE-1")
    netconf_cliente.aplicar(m, _con_pool_nuevo(original), confirmar_en=30, confirmar=False, avisar=lambda t: None)
    assert any(p["nombre"] == POOL_DE_PRUEBA for p in bng.config["pool"])  # aplicado, pero pendiente
    m._session.close()  # se corta la conexión, sin confirmar
    for _ in range(50):
        if bng.netconf.pendiente is None:
            break
        time.sleep(0.1)
    assert bng.config == original
    assert any("VUELVO SOLO" in t for t in bng_netconf["registro"])


def test_el_bng_rechaza_un_valor_fuera_del_modelo(bng_netconf):
    bng = bng_netconf["bng"]
    mala = copy.deepcopy(bng.config)
    mala["perfil"][1]["bajada-kbps"] = 50_000_000
    with netconf_cliente.conectar("BNG-NORTE-1") as m:
        with pytest.raises(RPCError) as error:
            m.edit_config(target="candidate", config=netconf_cliente.config_xml(mala), default_operation="replace")
        assert "fuera de rango" in error.value.message
        assert "bajada-kbps" in (error.value.path or "")
    assert bng.config["perfil"][1]["bajada-kbps"] == 500_000
