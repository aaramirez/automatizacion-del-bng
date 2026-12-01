"""La API del servicio de órdenes (sin BNG: el trabajador apagado), con el cliente de pruebas de FastAPI."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def cliente(entorno, monkeypatch):
    monkeypatch.setenv("ABNG_TRABAJADOR", "0")
    from servicio_ordenes.api import app
    with TestClient(app) as c:
        yield c


def _orden(c, clave, **cuerpo):
    return c.post("/ordenes", json=cuerpo, headers={"Idempotency-Key": clave} if clave else {})


def test_idempotency_key(cliente):
    r1 = _orden(cliente, "k-1", orden="OS-80455", tipo="cambiar-plan", cliente=48211, plan="PLAN-500")
    assert r1.status_code == 202 and r1.json()["despues"]["plan"] == "PLAN-500"
    r2 = _orden(cliente, "k-1", orden="OS-80455", tipo="cambiar-plan", cliente=48211, plan="PLAN-500")
    assert r2.status_code == 200 and r2.headers["Idempotent-Replayed"] == "true" and r2.json() == r1.json()
    r3 = _orden(cliente, "k-1", orden="OS-80455", tipo="cambiar-plan", cliente=48211, plan="PLAN-1000")
    assert r3.status_code == 422
    assert len(cliente.get("/cola").json()) == 1  # un solo trabajo
    assert _orden(cliente, None, orden="OS-1", tipo="cortar", cliente=48211).status_code == 400


def test_corte_reconexion_y_ordenes_invalidas(cliente):
    assert _orden(cliente, "c-1", orden="OS-1", tipo="cortar", cliente=48211).json()["despues"]["estado"] == "suspendido"
    assert _orden(cliente, "c-2", orden="OS-2", tipo="cortar", cliente=48211).status_code == 202  # mora sobre mora: sigue suspendido
    assert _orden(cliente, "c-3", orden="OS-3", tipo="reconectar", cliente=48211).json()["despues"]["estado"] == "activo"
    assert _orden(cliente, "c-4", orden="OS-4", tipo="regalar", cliente=48211).status_code == 422
    assert _orden(cliente, "c-5", orden="OS-5", tipo="cortar", cliente=99999).status_code == 404
    assert _orden(cliente, "c-6", orden="OS-6", tipo="baja", cliente=48052).status_code == 202
    assert _orden(cliente, "c-7", orden="OS-7", tipo="reconectar", cliente=48052).status_code == 409  # de baja no se reconecta
    auditoria = cliente.get("/auditoria", params={"cliente": 48211}).json()
    assert [a["accion"] for a in auditoria][-1] == "cortar" and auditoria[0]["sistema"] == "bss"


def test_orden_atrasada(cliente):
    r = _orden(cliente, "p-1", orden="OS-10", tipo="reconectar", cliente=48037, emitida="2026-11-30T10:00:00")
    assert r.status_code == 202
    r = _orden(cliente, "p-2", orden="OS-09", tipo="cortar", cliente=48037, emitida="2026-11-29T23:00:00")
    assert r.status_code == 409 and "atrasada" in r.json()["detail"]


def test_pantalla_de_soporte(cliente):
    ficha = cliente.get("/clientes/48211").json()
    assert ficha["ficha"]["nombre"] == "Elena Paredes" and "Accept" in ficha["radius_responderia"]
    assert "clave" not in ficha["ficha"]
