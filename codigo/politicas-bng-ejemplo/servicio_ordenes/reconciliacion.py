"""La reconciliación: comparar lo que DEBERÍA ser (la base) con lo que ES (las sesiones en los BNG) (capítulo 08).

Lo que falló en el día (un CoA sin respuesta, un trabajo muerto, un cambio a mano)
lo encuentra esta comparación, no el cliente. Para cada sesión viva de cada BNG:

- política distinta de la que corresponde según la base    -> se corrige con un CoA
- cliente dado de baja con sesión abierta                    -> se corrige con un Disconnect
- sesión que el BNG tiene y la base no conoce                -> se informa (alguien tiene que mirarla)
- sesión «viva» en la tabla de sesiones que el BNG ya no tiene -> fantasma (se marca)

Lo que «es» se lee del control de laboratorio de cada BNG simulado (GET /sesiones).
En una red de verdad se leería de la API de gestión de cada BNG o de un
volcado de sus sesiones.

Uso: python -m servicio_ordenes reconciliar [--corregir]
"""
from __future__ import annotations

import time

import httpx

from comun import inventario
from radius_servidor import base
from radius_servidor.planes import plan_para_suscriptor


def _sesiones_del_bng(bng: dict) -> list[dict] | None:
    try:
        r = httpx.get(f"http://{bng['host']}:{bng['control']}/sesiones", timeout=10)
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError:
        return None  # BNG apagado: no se puede comparar


def _politica_esperada(s, planes: dict) -> dict:
    p = plan_para_suscriptor(s, planes)
    return {"perfil": p.nombre, "portal": p.portal}


def comparar(con, bngs: list[str] | None = None) -> dict:
    planes = base.planes(con)
    informe = {"revisadas": 0, "bien": 0, "diferencias": [], "bng_sin_respuesta": [], "fantasmas": []}
    for bng in inventario.todos_los_bng():
        if bngs and bng["nombre"] not in bngs:
            continue
        sesiones = _sesiones_del_bng(bng)
        if sesiones is None:
            informe["bng_sin_respuesta"].append(bng["nombre"])
            continue
        en_el_bng = {s["sesion"] for s in sesiones}
        for ses in sesiones:
            informe["revisadas"] += 1
            s = base.por_cliente(con, ses["cliente"])
            if s is None:
                informe["diferencias"].append({"tipo": "desconocida", "bng": bng["nombre"], "sesion": ses["sesion"],
                                               "usuario": ses["usuario"], "detalle": "la base no conoce a este cliente"})
                continue
            if s["estado"] == "baja":
                informe["diferencias"].append({"tipo": "baja-con-sesion", "bng": bng["nombre"], "sesion": ses["sesion"],
                                               "cliente": s["cliente"], "accion": "disconnect",
                                               "detalle": "dado de baja y sigue navegando"})
                continue
            esperada = _politica_esperada(s, planes)
            tiene = {"perfil": ses["politica"].get("perfil"), "portal": ses["politica"].get("portal")}
            if tiene != esperada:
                informe["diferencias"].append({"tipo": "politica", "bng": bng["nombre"], "sesion": ses["sesion"],
                                               "cliente": s["cliente"], "nombre": s["nombre"], "accion": "coa",
                                               "tiene": tiene["perfil"], "deberia": esperada["perfil"],
                                               "detalle": f"tiene {tiene['perfil']} y según la base ({s['estado']}, "
                                                          f"{s['plan']}) debería tener {esperada['perfil']}"})
            else:
                informe["bien"] += 1
        # La tabla de sesiones dice «viva» pero el BNG no la tiene: fantasma.
        for f in con.execute("SELECT * FROM sesiones WHERE nas = ? AND estado = 'viva'", (bng["nombre"],)):
            if f["sesion_id"] not in en_el_bng:
                informe["fantasmas"].append({"bng": bng["nombre"], "sesion": f["sesion_id"], "usuario": f["usuario"]})
    return informe


def corregir(con, informe: dict, sistema: str = "reconciliacion") -> int:
    """Encola un CoA (o un Disconnect) por cada diferencia corregible y marca los fantasmas. Devuelve cuántos encoló."""
    ahora = time.time()
    n = 0
    for d in informe["diferencias"]:
        if d.get("accion") not in ("coa", "disconnect"):
            continue
        clave = f"reconciliacion-{int(ahora)}-{d['sesion']}"
        con.execute("INSERT OR IGNORE INTO ordenes (clave, orden, tipo, cliente, cuerpo, respuesta, estado, creada, actualizada, emitida) "
                    "VALUES (?, ?, 'reconciliar', ?, '{}', '{}', 'encolada', ?, ?, NULL)",
                    (clave, f"REC-{int(ahora)}", d["cliente"], ahora, ahora))
        con.execute("INSERT INTO cola (clave, cliente, accion, proximo, creado) VALUES (?, ?, ?, ?, ?)",
                    (clave, d["cliente"], d["accion"], ahora, ahora))
        base.auditar(con, sistema, f"corregir {d['tipo']}", cliente=d["cliente"], despues=d["detalle"])
        n += 1
    for f in informe["fantasmas"]:
        con.execute("UPDATE sesiones SET estado = 'fantasma', fin = ultimo_aviso, causa = 'reconciliacion' "
                    "WHERE nas = ? AND sesion_id = ?", (f["bng"], f["sesion"]))
    return n


def imprimir(informe: dict) -> None:
    print(f"sesiones revisadas: {informe['revisadas']}, bien: {informe['bien']}, "
          f"con diferencias: {len(informe['diferencias'])}, fantasmas en la tabla: {len(informe['fantasmas'])}")
    for d in informe["diferencias"]:
        print(f"  [{d['tipo']}] {d['bng']} {d['sesion']} cliente {d.get('cliente', '-')}: {d['detalle']}")
    for f in informe["fantasmas"][:20]:
        print(f"  [fantasma] {f['bng']} {f['sesion']} {f['usuario']}: viva en la tabla, el BNG no la tiene")
    if len(informe["fantasmas"]) > 20:
        print(f"  ... y {len(informe['fantasmas']) - 20} fantasmas más")
    for nombre in informe["bng_sin_respuesta"]:
        print(f"  (no pude preguntar a {nombre}: ¿está levantado?)")
