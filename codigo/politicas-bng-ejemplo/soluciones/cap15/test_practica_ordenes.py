"""Capítulo 15. Escribe la prueba: corte, reconexión y cambio de plan, contra un servidor y un BNG simulados.

Cada prueba levanta en el mismo proceso (puertos libres, base temporal) el servidor
RADIUS y un BNG-NORTE-1 simulado, conecta a una casa, manda la orden por el
servicio de órdenes, corre el trabajador y comprueba TRES cosas:
la base (lo que debería ser), la sesión en el BNG (lo que es) y lo que RADIUS
respondería si la casa se reconectara (lo que será).

    python -m pytest soluciones/cap15 -q
"""
from __future__ import annotations

import pytest
from pyrad import packet

from bng_simulado.bng import BNG
from comun import acacias, inventario
from comun.pedidos import access_request
from comun.radius import correr, enviar_async, escuchar
from radius_servidor import base
from radius_servidor.servidor import ServidorRadius
from servicio_ordenes import ordenes, trabajador
from tests.conftest import config_de_prueba


def casa(cuenta):
    return next(c for c in acacias.todas() if c.linea == cuenta)


async def escenario(entorno, cuenta, orden: dict):
    """Levanta todo, conecta la casa, aplica la orden y devuelve (base, sesión, respuesta de RADIUS)."""
    base.crear(entorno["db"])
    servidor = ServidorRadius(entorno["db"], registros=None, silencio=True)
    transportes = await servidor.levantar("127.0.0.1", entorno["auth"], entorno["acct"])
    inv = inventario.bng("BNG-NORTE-1")
    bng = BNG("BNG-NORTE-1", "X", inv["secreto"], config_de_prueba("BNG-NORTE-1", entorno))
    bng.decir = lambda t: None
    transportes.append(await escuchar(bng.atender_coa, "127.0.0.1", inv["coa"]))
    try:
        sesion = await bng.conectar(casa(cuenta))
        codigo, _, _ = ordenes.recibir(servidor.con, f"prueba-{orden['tipo']}", orden)
        assert codigo == 202
        await trabajador.una_vuelta(servidor.con, decir=lambda t: None)
        ficha = base.buscar(servidor.con, cuenta)
        r, _ = await enviar_async(access_request(inv["secreto"], "BNG-NORTE-1", inv["nas_ip"], linea=cuenta),
                                  "127.0.0.1", entorno["auth"])
        return ficha, bng.sesiones.get(sesion.id), r
    finally:
        for t in transportes:
            t.close()


def test_corte_deja_la_sesion_en_el_portal(entorno):
    ficha, sesion, r = correr(escenario(entorno, "OLT-NORTE-1 xpon 0/5/3:1",
                                        {"orden": "OS-1", "tipo": "cortar", "cliente": 48211}))
    assert ficha["estado"] == "suspendido"
    assert sesion is not None, "un corte NO cierra la sesión: la deja en el portal"
    assert sesion.politica["perfil"] == "SUSPENDIDO" and sesion.politica["portal"].startswith("http://pagos.")
    assert r.code == packet.AccessAccept and r["X-Perfil-Servicio"] == ["SUSPENDIDO"]


def test_reconexion_de_marcos(entorno):
    ficha, sesion, r = correr(escenario(entorno, "OLT-NORTE-1 xpon 0/5/0:27",
                                        {"orden": "OS-2", "tipo": "reconectar", "cliente": 48037}))
    assert ficha["estado"] == "activo"
    assert sesion.politica["perfil"] == "PLAN-500" and "portal" not in sesion.politica
    assert r["X-Perfil-Servicio"] == ["PLAN-500"]


def test_cambio_de_plan_de_elena(entorno):
    ficha, sesion, r = correr(escenario(entorno, "OLT-NORTE-1 xpon 0/5/3:1",
                                        {"orden": "OS-80455", "tipo": "cambiar-plan", "cliente": 48211, "plan": "PLAN-500"}))
    assert ficha["plan"] == "PLAN-500"
    assert sesion.politica["perfil"] == "PLAN-500"
    assert r["Class"] == [b"cli=48211;plan=500"]


@pytest.mark.xfail(reason="a propósito: así se ve una prueba que falla (Ana no tiene plan 1000)", strict=True)
def test_que_falla_a_proposito(entorno):
    ficha, sesion, r = correr(escenario(entorno, "OLT-NORTE-1 xpon 0/5/0:26",
                                        {"orden": "OS-3", "tipo": "cambiar-plan", "cliente": 48052, "plan": "PLAN-500"}))
    assert sesion.politica["perfil"] == "PLAN-1000"
