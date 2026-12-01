"""Pruebas sin red: población, base, estados, contabilidad y configuración como código."""
from __future__ import annotations

import time

import pytest

from comun import acacias
from comun.pedidos import separar
from config_bng import datos as datos_cfg
from config_bng import modelo, render
from radius_servidor import base, contabilidad, estados


# ------------------------------------------------------------------ población y base
def test_las_acacias_tiene_los_personajes_de_la_ficha():
    casas = {c.cliente: c for c in acacias.las_acacias()}
    assert len(casas) == 202
    elena, carmen = casas[acacias.CLIENTE_ELENA], casas[acacias.CLIENTE_CARMEN]
    assert (elena.linea, elena.ip, elena.plan, elena.c_vlan) == ("OLT-NORTE-1 xpon 0/5/3:1", "100.64.12.37", "PLAN-200", 1301)
    assert (carmen.linea, carmen.ip, carmen.plan, carmen.voz) == ("OLT-NORTE-1 xpon 0/5/3:5", "100.64.12.142", "PLAN-500", True)
    assert casas[48037].estado == "suspendido" and casas[48037].nombre == "Marcos Ibáñez"
    assert casas[48052].nombre == "Ana Torres"


def test_la_poblacion_coincide_con_la_olt_simulada_del_otro_curso():
    # La primera ONT del puerto 0/5/0 en la OLT simulada de «Gestores de OLT».
    primera = acacias.las_acacias()[0]
    assert (primera.linea, primera.ont_serie, primera.casa) == ("OLT-NORTE-1 xpon 0/5/0:1", "EJMP0001786F", "62")


def test_la_base_se_crea_y_valida(entorno):
    con = base.crear(entorno["db"])
    assert con.execute("SELECT COUNT(*) FROM suscriptores").fetchone()[0] == 225
    assert base.buscar(con, "OLT-NORTE-1 xpon 0/5/3:1")["nombre"] == "Elena Paredes"
    assert base.buscar(con, "jgomez@fibraejemplo")["acceso"] == "pppoe"


@pytest.mark.parametrize("cambio, mensaje", [
    ({"linea": "casa 14"}, "línea"),
    ({"plan": "PLAN-300"}, "plan"),
    ({"estado": "moroso"}, "estado"),
    ({"ip_fija": "10.0.0.1"}, "ip_fija"),
])
def test_el_modelo_del_suscriptor_rechaza_datos_malos(cambio, mensaje):
    datos = dict(cliente=1, nombre="x", casa="1", barrio="Las Acacias", acceso="ipoe", plan="PLAN-200",
                 estado="activo", bng="BNG-NORTE-1", linea="OLT-NORTE-1 xpon 0/5/3:1")
    datos.update(cambio)
    with pytest.raises(base.DatoInvalido, match=mensaje):
        base.Suscriptor(**datos).validar(["PLAN-200", "PLAN-500", "SUSPENDIDO"])


# ------------------------------------------------------------------ estados
def test_transiciones_del_servicio():
    assert estados.siguiente("activo", "mora") == "suspendido"
    assert estados.siguiente("suspendido", "pago") == "activo"
    assert estados.siguiente("en-portal", "prueba") == "en-prueba"
    assert estados.siguiente("en-prueba", "fin-prueba") == "en-portal"
    assert estados.siguiente("suspendido", "baja") == "baja"
    with pytest.raises(estados.TransicionInvalida):
        estados.siguiente("baja", "pago")
    assert not estados.acepta("baja") and estados.acepta("suspendido")


def test_orden_de_conexion_del_bng():
    """En una corrida limpia, las sesiones que citan los capítulos: Elena N1-000075, Carmen N1-000079, Ana N1-000143."""
    lugar = {c.cliente: i for i, c in enumerate(acacias.para_bng("BNG-NORTE-1"), 1)}
    assert (lugar[acacias.CLIENTE_ELENA], lugar[acacias.CLIENTE_CARMEN], lugar[48052]) == (75, 79, 143)
    assert len(lugar) == 205


# ------------------------------------------------------------------ contabilidad
def test_gigawords():
    assert separar(6_500_000_000) == (1, 6_500_000_000 - 2 ** 32)
    assert contabilidad.total(2205032704, 1) == 6_500_000_000


def _registro(tipo, sesion="S-1", salida=0, duracion=0, **extra):
    gw, octetos = separar(salida)
    a = {"Acct-Status-Type": tipo, "Acct-Session-Id": sesion, "User-Name": "OLT-NORTE-1 xpon 0/5/3:1",
         "Framed-IP-Address": "100.64.12.37", "Acct-Output-Octets": octetos, "Acct-Output-Gigawords": gw,
         "Acct-Input-Octets": 0, "Acct-Session-Time": duracion}
    a.update(extra)
    return a


def test_contabilidad_reconstruye_la_sesion(entorno):
    con = base.crear(entorno["db"])
    contabilidad.registrar(con, "radius-1", "BNG-NORTE-1", _registro("Start"))
    contabilidad.registrar(con, "radius-1", "BNG-NORTE-1", _registro("Interim-Update", salida=6_500_000_000, duracion=900))
    # Un Interim viejo que llega tarde no baja los contadores.
    contabilidad.registrar(con, "radius-1", "BNG-NORTE-1", _registro("Interim-Update", salida=100, duracion=10))
    viva = contabilidad.vivas(con, cliente=acacias.CLIENTE_ELENA)[0]
    assert viva["salida"] == 6_500_000_000
    contabilidad.registrar(con, "radius-1", "BNG-NORTE-1",
                           _registro("Stop", salida=9_000_000_000, duracion=1800, **{"Acct-Terminate-Cause": "Lost-Carrier"}))
    assert not contabilidad.vivas(con, cliente=acacias.CLIENTE_ELENA)
    fila = con.execute("SELECT * FROM sesiones WHERE sesion_id = 'S-1'").fetchone()
    assert fila["estado"] == "cerrada" and fila["salida"] == 9_000_000_000 and fila["causa"] == "Lost-Carrier"
    # ¿Quién tenía 100.64.12.37 en ese momento?
    a_mitad = (fila["inicio"] + fila["fin"]) / 2
    assert contabilidad.quien_tenia(con, "100.64.12.37", a_mitad)[0]["cliente"] == acacias.CLIENTE_ELENA


def test_interim_sin_start_y_accounting_on(entorno):
    con = base.crear(entorno["db"])
    texto = contabilidad.registrar(con, "radius-1", "BNG-NORTE-1", _registro("Interim-Update", "S-2", 100, 900))
    assert "no vi el Start" in texto
    assert len(contabilidad.vivas(con, nas="BNG-NORTE-1")) == 1
    contabilidad.registrar(con, "radius-1", "BNG-NORTE-1", {"Acct-Status-Type": "Accounting-On"})
    assert not contabilidad.vivas(con, nas="BNG-NORTE-1")


def test_el_bng_reiniciado_reusa_el_numero_de_sesion(entorno, monkeypatch):
    """Un BNG que se reinicia a la fuerza vuelve a numerar desde N1-000001: es otra sesión, no un Start repetido."""
    con = base.crear(entorno["db"])
    reloj = [10_000.0]
    monkeypatch.setattr(contabilidad.time, "time", lambda: reloj[0])

    def llega(segundo, registro):
        reloj[0] = 10_000.0 + segundo
        return contabilidad.registrar(con, "radius-1", "BNG-NORTE-1", registro)

    # Con Accounting-On: la sesión vieja quedó cerrada por NAS-Reboot y el Start nuevo abre otra.
    llega(0, _registro("Start", "N1-000001"))
    llega(600, _registro("Interim-Update", "N1-000001", 1000, 600))
    llega(900, {"Acct-Status-Type": "Accounting-On"})
    assert "volvió a usar" in llega(901, _registro("Start", "N1-000001"))
    assert "Start repetido" in llega(902, _registro("Start", "N1-000001"))  # una retransmisión sí es repetida
    filas = con.execute("SELECT * FROM sesiones ORDER BY inicio").fetchall()
    assert [(f["sesion_id"].split("@")[0], f["estado"]) for f in filas] == [("N1-000001", "cerrada"),
                                                                           ("N1-000001", "viva")]
    assert filas[1]["sesion_id"] == "N1-000001" and filas[1]["inicio"] == 10_901.0
    assert filas[0]["fin"] == 10_900.0 and filas[0]["causa"] == "NAS-Reboot"
    llega(1500, _registro("Interim-Update", "N1-000001", 5000, 599))
    assert contabilidad.vivas(con)[0]["salida"] == 5000

    # Sin Accounting-On: la vieja sigue «viva»; el Start nuevo la deja como fantasma.
    llega(2000, _registro("Start", "N1-000002"))
    assert "volvió a usar" in llega(2600, _registro("Start", "N1-000002"))
    viejas = con.execute("SELECT * FROM sesiones WHERE sesion_id LIKE 'N1-000002@%'").fetchall()
    assert len(viejas) == 1 and viejas[0]["estado"] == "fantasma" and viejas[0]["fin"] == 12_000.0

    # Un Interim o un Stop atrasados de una sesión cerrada siguen siendo de ella.
    llega(3000, _registro("Start", "N1-000003"))
    llega(3100, _registro("Stop", "N1-000003", 700, 100))
    assert "volvió a usar" not in llega(3105, _registro("Interim-Update", "N1-000003", 600, 90))
    assert con.execute("SELECT COUNT(*) FROM sesiones WHERE sesion_id LIKE 'N1-000003%'").fetchone()[0] == 1


def test_sesiones_fantasma(entorno):
    con = base.crear(entorno["db"])
    contabilidad.registrar(con, "radius-1", "BNG-NORTE-1", _registro("Start", "S-3"))
    con.execute("UPDATE sesiones SET ultimo_aviso = ? WHERE sesion_id = 'S-3'", (time.time() - 3000,))
    assert len(contabilidad.fantasmas(con, intervalo=900)) == 1
    assert contabilidad.cerrar_fantasmas(con, intervalo=900) == 1
    assert not contabilidad.vivas(con)


# ------------------------------------------------------------------ configuración como código
def test_el_modelo_yang_se_lee():
    esquema = modelo.esquema()
    perfil = esquema.hijos["perfil"]
    assert perfil.tipo == "list" and perfil.clave == "nombre"
    assert perfil.hijos["bajada-kbps"].rango == (64, 10_000_000)


@pytest.mark.parametrize("nombre", ["BNG-NORTE-1", "BNG-NORTE-2", "BNG-SUR-1"])
def test_los_datos_del_repositorio_son_validos(nombre):
    d = datos_cfg.cargar(nombre)
    assert modelo.validar(d) == []
    assert modelo.buscar_secretos(d) == []
    assert modelo.de_xml(modelo.a_xml(d)) == d  # ida y vuelta por XML sin perder nada


def test_la_validacion_encuentra_los_errores():
    d = datos_cfg.cargar("BNG-NORTE-1")
    d["perfil"][1]["bajada-kbps"] = 50_000_000
    d["pool"].append({"nombre": "PISA", "tipo": "cgnat", "prefijo": "100.64.13.0/24"})
    d["perfil"] = [p for p in d["perfil"] if p["nombre"] != "SUSPENDIDO"]
    errores = " | ".join(str(e) for e in modelo.validar(d))
    assert "fuera de rango" in errores
    assert "se pisa con el pool ACACIAS-CGN" in errores
    assert "SUSPENDIDO" in errores
    d["radius"]["servidor"][0]["secreto"] = "no"
    assert modelo.buscar_secretos(d)


def test_render_por_marca_y_diff():
    x = render.render(datos_cfg.cargar("BNG-NORTE-1"))
    y = render.render(datos_cfg.cargar("BNG-SUR-1"))
    assert "subscriber-profile PLAN-500\n  rate-limit downstream 500000 upstream 250000" in x
    assert "qos-policy PLAN-500 down=500m up=250m" in y
    assert "secreto" not in x and "boveda" in x  # el secreto nunca está en el texto generado
    d = datos_cfg.cargar("BNG-NORTE-1")
    d["pool"].append({"nombre": "ACACIAS-2-CGN", "tipo": "cgnat", "prefijo": "100.64.16.0/22"})
    cambios = render.diff(x, render.render(d))
    assert "+address-pool ACACIAS-2-CGN" in cambios
    assert not [linea for linea in cambios.splitlines() if linea.startswith("-") and not linea.startswith("---")]
