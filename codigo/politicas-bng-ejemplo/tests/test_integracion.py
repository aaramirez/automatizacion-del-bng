"""De punta a punta, en un solo proceso: servidor RADIUS + BNG simulado + servicio de órdenes.

Todo en puertos libres de 127.0.0.1 (ver conftest.py), sin tocar lo que tengas levantado.
"""
from __future__ import annotations

import asyncio

from pyrad import packet

from bng_simulado.bng import BNG
from comun import acacias, inventario
from comun.pedidos import access_request, accounting_request, coa_request, status_server
from comun.radius import SinRespuesta, abrir_socket, correr, enviar, enviar_async, escuchar
from radius_servidor import base, contabilidad
from radius_servidor.planes import PlanAbstracto
from radius_servidor.servidor import ServidorRadius
from servicio_ordenes import coa, ordenes, trabajador

from .conftest import config_de_prueba

ELENA = "OLT-NORTE-1 xpon 0/5/3:1"


async def _levantar(entorno, marca_bng="BNG-NORTE-1"):
    base.crear(entorno["db"])
    servidor = ServidorRadius(entorno["db"], registros=None, silencio=True)
    transportes = await servidor.levantar("127.0.0.1", entorno["auth"], entorno["acct"])
    inv = inventario.bng(marca_bng)
    bng = BNG(marca_bng, inv["marca"], inv["secreto"], config_de_prueba(marca_bng, entorno), reconectar=0.2)
    bng.decir = lambda texto: None  # silencio
    transportes.append(await escuchar(bng.atender_coa, "127.0.0.1", inv["coa"]))
    return servidor, bng, transportes


def _casa(cuenta):
    return next(c for c in acacias.todas() if cuenta in (c.linea, c.usuario))


def test_radius_autentica_por_linea_y_por_usuario(entorno):
    async def prueba():
        servidor, _, transportes = await _levantar(entorno)
        n1 = inventario.bng("BNG-NORTE-1")
        try:
            # IPoE: la cuenta es la línea.
            r, _ = await enviar_async(access_request(n1["secreto"], "BNG-NORTE-1", n1["nas_ip"], linea=ELENA),
                                      "127.0.0.1", entorno["auth"])
            assert r.code == packet.AccessAccept
            assert r["X-Perfil-Servicio"] == ["PLAN-200"] and r["Framed-Pool"] == ["ACACIAS-CGN"]
            assert r["Class"] == [b"cli=48211;plan=200"]
            # PPPoE con PAP y con CHAP.
            for chap in (False, True):
                r, _ = await enviar_async(access_request(n1["secreto"], "BNG-NORTE-1", n1["nas_ip"],
                                                         usuario="jgomez@fibraejemplo", clave="gomez-2024", chap=chap),
                                          "127.0.0.1", entorno["auth"])
                assert r.code == packet.AccessAccept
            r, _ = await enviar_async(access_request(n1["secreto"], "BNG-NORTE-1", n1["nas_ip"],
                                                     usuario="jgomez@fibraejemplo", clave="mala"), "127.0.0.1", entorno["auth"])
            assert r.code == packet.AccessReject
            # Marcos está suspendido: Accept (no Reject) con SUSPENDIDO y el portal.
            r, _ = await enviar_async(access_request(n1["secreto"], "BNG-NORTE-1", n1["nas_ip"],
                                                     linea="OLT-NORTE-1 xpon 0/5/0:27"), "127.0.0.1", entorno["auth"])
            assert r.code == packet.AccessAccept and r["X-Perfil-Servicio"] == ["SUSPENDIDO"]
            assert r["X-Redireccion-Portal"][0].startswith("http://pagos.")
            # Una baja: Reject.
            base.actualizar(servidor.con, 48052, estado="baja")
            r, _ = await enviar_async(access_request(n1["secreto"], "BNG-NORTE-1", n1["nas_ip"],
                                                     linea="OLT-NORTE-1 xpon 0/5/0:26"), "127.0.0.1", entorno["auth"])
            assert r.code == packet.AccessReject
            # Sin Message-Authenticator, o con otro secreto: se descarta en silencio.
            for pedido in (access_request(n1["secreto"], "BNG-NORTE-1", n1["nas_ip"], linea=ELENA, firmar=False),
                           access_request("otro-secreto", "BNG-NORTE-1", n1["nas_ip"], linea=ELENA)):
                try:
                    await enviar_async(pedido, "127.0.0.1", entorno["auth"], espera=0.3, intentos=1)
                    raise AssertionError("debió descartarse")
                except SinRespuesta:
                    pass
            # Status-Server.
            r, _ = await enviar_async(status_server(n1["secreto"], "BNG-NORTE-1"), "127.0.0.1", entorno["auth"])
            assert "vivo" in r["Reply-Message"][0]
        finally:
            for t in transportes:
                t.close()

    correr(prueba())


def test_retransmision_responde_identico(entorno):
    async def prueba():
        servidor, _, transportes = await _levantar(entorno)
        n1 = inventario.bng("BNG-NORTE-1")
        pedido = access_request(n1["secreto"], "BNG-NORTE-1", n1["nas_ip"], linea=ELENA)

        def dos_veces():
            sock = abrir_socket()
            r1, _ = enviar(pedido, "127.0.0.1", entorno["auth"], sock=sock)
            r2, _ = enviar(pedido, "127.0.0.1", entorno["auth"], sock=sock)
            sock.close()
            return r1, r2

        try:
            r1, r2 = await asyncio.to_thread(dos_veces)
            assert r1.raw_packet == r2.raw_packet
            assert servidor.contadores["retransmisiones"] == 1 and servidor.contadores["accept"] == 1
        finally:
            for t in transportes:
                t.close()

    correr(prueba())


def test_sesiones_contabilidad_coa_y_disconnect(entorno):
    async def prueba():
        servidor, bng, transportes = await _levantar(entorno)
        con = servidor.con
        try:
            elena = await bng.conectar(_casa(ELENA))
            marcos = await bng.conectar(_casa("OLT-NORTE-1 xpon 0/5/0:27"))
            gomez = await bng.conectar(_casa("jgomez@fibraejemplo"))
            assert elena.ip == "100.64.12.37" and elena.politica["perfil"] == "PLAN-200"
            assert marcos.politica["perfil"] == "SUSPENDIDO" and gomez.politica["perfil"] == "PLAN-200"
            assert {s["sesion_id"] for s in contabilidad.vivas(con)} == {elena.id, marcos.id, gomez.id}

            # Gigawords: 5 GB de bajada y un Interim.
            elena.salida += 5_000_000_000
            await bng.contabilidad(elena, "Interim-Update")
            assert contabilidad.vivas(con, cliente=48211)[0]["salida"] >= 5_000_000_000

            # CoA de 200 a 500: ACK y la sesión cambia sin cortarse.
            r = await coa.cambiar("BNG-NORTE-1", elena.id, PlanAbstracto("PLAN-500", 500_000, 250_000))
            assert r.ok and bng.sesiones[elena.id].politica["perfil"] == "PLAN-500"
            # El mismo CoA otra vez: también ACK, y nada cambia (repetir es seguro).
            r = await coa.cambiar("BNG-NORTE-1", elena.id, PlanAbstracto("PLAN-500", 500_000, 250_000))
            assert r.ok
            # NAK: sesión inexistente, perfil inexistente, atributo que no se cambia en caliente.
            r = await coa.cambiar("BNG-NORTE-1", "N1-999999", PlanAbstracto("PLAN-500", 500_000, 250_000))
            assert r.causa == "Session-Context-Not-Found" and r.sesion_no_existe
            r = await coa.cambiar("BNG-NORTE-1", elena.id, PlanAbstracto("PLAN-9000", 9_000_000, 1_000))
            assert r.causa == "Invalid-Attribute-Value" and r.plan_b
            n1 = inventario.bng("BNG-NORTE-1")
            pedido = coa_request(n1["secreto"], sesion=elena.id, atributos={"Framed-Pool": "OTRO"})
            respuesta, _ = await enviar_async(pedido, "127.0.0.1", n1["coa"])
            assert respuesta.code == packet.CoANAK and respuesta["Error-Cause"] == ["Unsupported-Attribute"]

            # Disconnect: ACK, Stop en la contabilidad y la casa vuelve a entrar sola.
            r = await coa.desconectar("BNG-NORTE-1", gomez.id)
            assert r.ok
            await asyncio.sleep(0.8)
            fila = con.execute("SELECT * FROM sesiones WHERE sesion_id = ?", (gomez.id,)).fetchone()
            assert fila["estado"] == "cerrada" and fila["causa"] == "Admin-Reset"
            assert any(s.usuario == "jgomez@fibraejemplo" for s in bng.sesiones.values())
        finally:
            for t in transportes:
                t.close()

    correr(prueba())


def test_bng_reiniciado_a_la_fuerza_vuelve_a_numerar(entorno):
    """El BNG se cae y se vuelve a levantar: sus sesiones vuelven a llamarse N1-000001... y valen igual."""
    async def prueba():
        servidor, bng, transportes = await _levantar(entorno)
        try:
            antes = await bng.conectar(_casa(ELENA))
            inv = inventario.bng("BNG-NORTE-1")
            nuevo = BNG("BNG-NORTE-1", inv["marca"], inv["secreto"], config_de_prueba("BNG-NORTE-1", entorno))
            nuevo.decir = lambda texto: None
            await nuevo.anunciar_arranque()
            despues = await nuevo.conectar(_casa(ELENA))
            assert despues.id == antes.id
            vivas = contabilidad.vivas(servidor.con, cliente=48211)
            assert [v["sesion_id"] for v in vivas] == [despues.id]
        finally:
            for t in transportes:
                t.close()

    correr(prueba())


def test_marca_y_solo_identifica_por_acct_session_id(entorno):
    async def prueba():
        servidor, bng, transportes = await _levantar(entorno, "BNG-SUR-1")
        try:
            casa = _casa("OLT-SUR-1 xpon 0/2/4:3")
            s = await bng.conectar(casa)
            assert s.politica["bajada_kbps"] in (200_000, 500_000)
            s1 = inventario.bng("BNG-SUR-1")
            pedido = coa_request(s1["secreto"], usuario=casa.linea, atributos={"Y-Tasa-Bajada-Kbps": 500_000})
            respuesta, _ = await enviar_async(pedido, "127.0.0.1", s1["coa"])
            assert respuesta.code == packet.CoANAK and respuesta["Error-Cause"] == ["Missing-Attribute"]
            r = await coa.cambiar("BNG-SUR-1", s.id, PlanAbstracto("PLAN-500", 500_000, 250_000))
            assert r.ok and bng.sesiones[s.id].politica["bajada_kbps"] == 500_000
        finally:
            for t in transportes:
                t.close()

    correr(prueba())


def test_orden_de_punta_a_punta_con_reintentos(entorno):
    async def prueba():
        servidor, bng, transportes = await _levantar(entorno)
        con = servidor.con
        try:
            elena = await bng.conectar(_casa(ELENA))
            codigo, respuesta, repetida = ordenes.recibir(con, "clave-1", {"orden": "OS-80455", "tipo": "cambiar-plan",
                                                                           "cliente": 48211, "plan": "PLAN-500"})
            assert codigo == 202 and not repetida
            # Repetida: misma respuesta, ningún trabajo nuevo.
            codigo, respuesta2, repetida = ordenes.recibir(con, "clave-1", {"orden": "OS-80455", "tipo": "cambiar-plan",
                                                                            "cliente": 48211, "plan": "PLAN-500"})
            assert (codigo, respuesta2, repetida) == (200, respuesta, True)
            assert con.execute("SELECT COUNT(*) FROM cola").fetchone()[0] == 1
            # El BNG está ocupado: el trabajo se reintenta y, al liberarse, se aplica.
            bng.ocupado = 1.0
            await trabajador.una_vuelta(con, decir=lambda t: None)
            assert con.execute("SELECT estado, intentos FROM cola").fetchone()[:] == ("pendiente", 1)
            bng.ocupado = 0.0
            for _ in range(20):
                await asyncio.sleep(0.1)
                await trabajador.una_vuelta(con, decir=lambda t: None)
                if ordenes.consultar(con, "clave-1")["estado"] == "aplicada":
                    break
            assert ordenes.consultar(con, "clave-1")["estado"] == "aplicada"
            assert bng.sesiones[elena.id].politica["perfil"] == "PLAN-500"
        finally:
            for t in transportes:
                t.close()

    correr(prueba())


def test_perfil_que_el_bng_no_tiene_deja_alarma_sin_desconectar(entorno):
    """NAK 407 por un perfil que no está en la configuración del BNG: un Disconnect no lo arregla."""
    async def prueba():
        servidor, bng, transportes = await _levantar(entorno)
        con = servidor.con
        try:
            elena = await bng.conectar(_casa(ELENA))
            con.execute("INSERT INTO planes VALUES ('PLAN-750', 'Hogar 750', 750000, 375000, NULL)")
            codigo, _, _ = ordenes.recibir(con, "clave-750", {"orden": "OS-80999", "tipo": "cambiar-plan",
                                                              "cliente": 48211, "plan": "PLAN-750"})
            assert codigo == 202
            await trabajador.una_vuelta(con, decir=lambda t: None)
            trabajo = con.execute("SELECT estado, resultado FROM cola").fetchone()
            assert trabajo["estado"] == "muerto" and "ALARMA a red" in trabajo["resultado"]
            assert elena.id in bng.sesiones and bng.sesiones[elena.id].politica["perfil"] == "PLAN-200"
        finally:
            for t in transportes:
                t.close()

    correr(prueba())


def test_vuelve_la_luz_tambien_para_las_cuentas_pppoe(entorno):
    """Después de un corte de luz vuelven todas las casas, también las PPPoE con línea atada."""
    async def prueba():
        _, bng, transportes = await _levantar(entorno)
        try:
            for cuenta in (ELENA, "jgomez@fibraejemplo", "lparedes@fibraejemplo"):
                assert await bng.conectar(_casa(cuenta))
            assert await bng.cortar_luz() == 3 and not bng.sesiones
            assert await bng.volver_luz() == 3
            for _ in range(30):
                await asyncio.sleep(0.05)
                if len(bng.sesiones) == 3:
                    break
            assert {s.usuario for s in bng.sesiones.values()} == {ELENA, "jgomez@fibraejemplo", "lparedes@fibraejemplo"}
        finally:
            for t in transportes:
                t.close()

    correr(prueba())
