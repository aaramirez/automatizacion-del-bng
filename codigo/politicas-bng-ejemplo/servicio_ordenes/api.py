"""El servicio de órdenes: la API que usa el BSS para cortar, reconectar y cambiar de plan (capítulo 08).

    uvicorn servicio_ordenes.api:app --port 8000        (y http://127.0.0.1:8000/docs para verla)

    POST /ordenes              {"orden": "OS-80455", "tipo": "cambiar-plan", "cliente": 48211, "plan": "PLAN-500"}
                               encabezados: Idempotency-Key (obligatorio), X-Sistema (quién llama), X-Usuario
    GET  /ordenes/{clave}      en qué quedó una orden (y sus trabajos en la cola)
    GET  /ordenes?cliente=     las órdenes de un cliente
    GET  /cola                 los trabajos (?estado=muerto)
    GET  /sesiones?cliente=    la tabla de sesiones vivas: en qué BNG está cada cliente
    GET  /clientes/{cliente}   la pantalla de soporte: ficha, sesiones, órdenes y auditoría lado a lado
    POST /reconciliar          compara la base con las sesiones de los BNG (?corregir=true encola los arreglos)
    GET  /auditoria?cliente=   quién cortó, reconectó o cambió qué, cuándo y por qué orden
    GET  /metricas             contadores para el tablero (capítulo 16)

El trabajador que manda los CoA corre dentro del mismo proceso. Con ABNG_TRABAJADOR=0
no arranca, y las órdenes se quedan en la cola (para verla crecer, o para correrlo
aparte con `python -m servicio_ordenes trabajador`).
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, Field

from radius_servidor import base, contabilidad, estados

from . import ordenes, reconciliacion, trabajador


class Orden(BaseModel):
    orden: str = Field(..., examples=["OS-80455"])
    tipo: str = Field(..., examples=["cambiar-plan"], description="cortar, reconectar, cambiar-plan o baja")
    cliente: int | str = Field(..., examples=[48211], description="número de cliente (o línea, o usuario PPPoE)")
    plan: str | None = Field(None, examples=["PLAN-500"], description="solo en cambiar-plan")
    emitida: str | None = Field(None, examples=["2026-11-30T21:15:00"],
                                description="cuándo la emitió el BSS: una orden más vieja que la última aplicada se rechaza")


def _decir(texto: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {texto}", flush=True)


@asynccontextmanager
async def ciclo(app: FastAPI):
    app.state.con = base.crear()  # crea la base si no existe; si existe, la abre
    tarea = None
    if os.environ.get("ABNG_TRABAJADOR", "1") != "0":
        tarea = asyncio.get_running_loop().create_task(trabajador.correr(app.state.con, _decir))
        _decir("[ordenes] trabajador en marcha")
    else:
        _decir("[ordenes] SIN trabajador (ABNG_TRABAJADOR=0): las órdenes se quedan en la cola")
    yield
    if tarea:
        tarea.cancel()


app = FastAPI(title="Servicio de órdenes de Fibra Ejemplo", description=__doc__, lifespan=ciclo)


@app.post("/ordenes", status_code=202)
async def crear_orden(orden: Orden, response: Response,
                      idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
                      x_sistema: str = Header("bss", alias="X-Sistema"),
                      x_usuario: str | None = Header(None, alias="X-Usuario")):
    cuerpo = orden.model_dump(exclude_none=True)
    try:
        codigo, respuesta, repetida = ordenes.recibir(app.state.con, idempotency_key, cuerpo, x_sistema, x_usuario)
    except ordenes.OrdenInvalida as e:
        raise HTTPException(e.codigo, e.mensaje) from None
    response.status_code = codigo
    if repetida:
        response.headers["Idempotent-Replayed"] = "true"
        _decir(f"[ordenes] {cuerpo['orden']} repetida (clave {idempotency_key}): misma respuesta, nada nuevo")
    else:
        _decir(f"[ordenes] {cuerpo['orden']} {cuerpo['tipo']} cliente {respuesta['cliente']}: "
               f"{respuesta['antes']} -> {respuesta['despues']}; encolada")
    return respuesta


@app.get("/ordenes/{clave}")
async def ver_orden(clave: str):
    o = ordenes.consultar(app.state.con, clave)
    if not o:
        raise HTTPException(404, f"no hay ninguna orden con la clave {clave}")
    return o


@app.get("/ordenes")
async def listar_ordenes(cliente: int | None = None, limite: int = 50):
    sql, args = "SELECT clave, orden, tipo, cliente, estado, detalle, creada FROM ordenes", []
    if cliente:
        sql += " WHERE cliente = ?"
        args.append(cliente)
    return [dict(f) for f in app.state.con.execute(sql + " ORDER BY creada DESC LIMIT ?", [*args, limite])]


@app.get("/cola")
async def ver_cola(estado: str | None = None, limite: int = 100):
    sql, args = "SELECT * FROM cola", []
    if estado:
        sql += " WHERE estado = ?"
        args.append(estado)
    return [dict(f) for f in app.state.con.execute(sql + " ORDER BY id DESC LIMIT ?", [*args, limite])]


@app.get("/sesiones")
async def sesiones(cliente: int | None = None):
    return [dict(f) for f in contabilidad.vivas(app.state.con, cliente=cliente)]


@app.get("/clientes/{cliente}")
async def cliente(cliente: str):
    con = app.state.con
    s = base.buscar(con, cliente)
    if not s:
        raise HTTPException(404, f"no existe el cliente {cliente}")
    ficha = {k: s[k] for k in s.keys() if k != "clave"}
    return {
        "ficha": ficha,
        "radius_responderia": estados.RESPUESTA[s["estado"]],
        "sesiones": [dict(f) for f in contabilidad.vivas(con, cliente=s["cliente"])],
        "ordenes": [dict(f) for f in con.execute("SELECT orden, tipo, estado, detalle, creada FROM ordenes "
                                                 "WHERE cliente = ? ORDER BY creada DESC LIMIT 10", (s["cliente"],))],
        "auditoria": [dict(f) for f in con.execute("SELECT * FROM auditoria WHERE cliente = ? ORDER BY cuando DESC "
                                                   "LIMIT 10", (s["cliente"],))],
    }


@app.post("/reconciliar")
async def reconciliar(corregir: bool = False):
    informe = await asyncio.to_thread(reconciliacion.comparar, base.conectar(base.ruta_por_omision()))
    if corregir:
        informe["encolados"] = reconciliacion.corregir(app.state.con, informe)
    return informe


@app.get("/auditoria")
async def auditoria(cliente: int | None = None, orden: str | None = None, limite: int = 50):
    sql, args, condiciones = "SELECT * FROM auditoria", [], []
    if cliente:
        condiciones.append("cliente = ?")
        args.append(cliente)
    if orden:
        condiciones.append("orden = ?")
        args.append(orden)
    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)
    filas = app.state.con.execute(sql + " ORDER BY cuando DESC LIMIT ?", [*args, limite]).fetchall()
    return [dict(f, antes=json.loads(f["antes"]) if f["antes"] and f["antes"].startswith("{") else f["antes"],
                 despues=json.loads(f["despues"]) if f["despues"] and f["despues"].startswith("{") else f["despues"])
            for f in filas]


@app.get("/metricas")
async def metricas():
    con = app.state.con

    def contar(sql):
        return {f[0]: f[1] for f in con.execute(sql)}

    return {
        "ordenes_por_estado": contar("SELECT estado, COUNT(*) FROM ordenes GROUP BY estado"),
        "cola_por_estado": contar("SELECT estado, COUNT(*) FROM cola GROUP BY estado"),
        "sesiones_por_estado": contar("SELECT estado, COUNT(*) FROM sesiones GROUP BY estado"),
        "sesiones_vivas_por_bng": contar("SELECT nas, COUNT(*) FROM sesiones WHERE estado = 'viva' GROUP BY nas"),
        "suscriptores_por_estado": contar("SELECT estado, COUNT(*) FROM suscriptores GROUP BY estado"),
    }
