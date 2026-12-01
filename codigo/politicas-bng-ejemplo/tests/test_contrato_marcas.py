"""Pruebas de contrato por marca (capítulo 15): lo que el servidor manda, ¿lo entiende el BNG de esa marca?

El servidor RADIUS traduce los planes con radius_servidor/planes.py; cada BNG
simulado dice qué entiende en bng_simulado/marcas.py. Si alguien agrega un
atributo a la traducción de una marca y esa marca no lo acepta, esta prueba
falla ANTES de que un cliente se quede sin servicio.
"""
from __future__ import annotations

import pytest

from bng_simulado import marcas
from comun import inventario
from radius_servidor import base
from radius_servidor.planes import PlanAbstracto, TRADUCTORES, plan_para_suscriptor, traducir
from radius_servidor.servidor import ServidorRadius

PLANES = [
    PlanAbstracto("PLAN-200", 200_000, 100_000),
    PlanAbstracto("PLAN-500", 500_000, 250_000),
    PlanAbstracto("PLAN-1000", 1_000_000, 500_000),
    PlanAbstracto("SUSPENDIDO", 1_000, 1_000, portal="http://pagos.fibraejemplo.example/portal"),
]


@pytest.mark.parametrize("marca", sorted(TRADUCTORES))
@pytest.mark.parametrize("plan", PLANES, ids=lambda p: p.nombre)
def test_la_traduccion_solo_usa_atributos_que_la_marca_entiende(marca, plan, dic):
    for nombre, valor in traducir(plan, marca):
        assert nombre in dic.attributes, f"{nombre} no está en ningún diccionario"
        assert nombre in marcas.acepta_en_accept(marca), f"la marca {marca} no entiende {nombre}"
        assert nombre in marcas.MARCAS[marca]["coa_cambia"] or nombre == "X-Grupo-NAT", \
            f"la marca {marca} no sabe cambiar {nombre} con un CoA"


def test_marca_x_manda_el_perfil_por_nombre():
    assert ("X-Perfil-Servicio", "PLAN-500") in traducir(PLANES[1], "X")


def test_marca_y_manda_las_velocidades():
    atributos = dict(traducir(PLANES[1], "Y"))
    assert atributos["Y-Tasa-Bajada-Kbps"] == 500_000 and atributos["Y-Tasa-Subida-Kbps"] == 250_000


@pytest.mark.parametrize("marca", sorted(TRADUCTORES))
def test_el_portal_llega_en_las_dos_marcas(marca):
    politica = marcas.politica(marca, dict(traducir(PLANES[3], marca)))
    assert politica["portal"].startswith("http://pagos.")


@pytest.mark.parametrize("nombre_bng", ["BNG-NORTE-1", "BNG-SUR-1"])
def test_el_access_accept_completo_cumple_el_contrato(entorno, nombre_bng):
    base.crear(entorno["db"])
    servidor = ServidorRadius(entorno["db"], registros=None, silencio=True)
    bng = inventario.bng(nombre_bng)
    for s in servidor.con.execute("SELECT * FROM suscriptores"):
        for nombre, _ in servidor.atributos_para(s, bng):
            assert nombre in marcas.acepta_en_accept(bng["marca"]), f"{nombre} para {s['nombre']} en {nombre_bng}"


def test_el_plan_depende_del_estado(entorno):
    con = base.crear(entorno["db"])
    planes = base.planes(con)
    marcos = base.por_cliente(con, 48037)
    assert marcos["estado"] == "suspendido"
    assert plan_para_suscriptor(marcos, planes).nombre == "SUSPENDIDO"
    elena = base.por_cliente(con, 48211)
    assert plan_para_suscriptor(elena, planes).nombre == "PLAN-200"
