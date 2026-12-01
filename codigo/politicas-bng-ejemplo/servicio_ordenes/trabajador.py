"""El trabajador: toma los trabajos de la cola y empuja el cambio a la sesión con CoA (capítulos 07 y 08).

Por cada trabajo:
1. busca en la tabla de sesiones vivas (la arma la contabilidad, capítulo 09)
   en qué BNG está el cliente y con qué Acct-Session-Id;
2. si no tiene sesión, no hay nada que empujar: lo nuevo lo recibe en su
   próximo Access-Request (trabajo «hecho», resultado «sin-sesion»);
3. si tiene, manda el CoA con el plan que le toca AHORA según la base (no el que
   decía la orden: si llegaron dos órdenes seguidas, manda la última verdad);
4. ACK: hecho. NAK 503: esa sesión ya no existe (se marca fantasma). NAK 401 o 407:
   plan B, Disconnect. NAK 506 o sin respuesta: se reintenta con espera creciente
   (2, 4, 8, 16 s) y a los 5 intentos el trabajo queda «muerto» para que lo vea alguien.

La espera base se cambia con la variable ABNG_ESPERA_BASE (segundos, 2 por omisión).
"""
from __future__ import annotations

import asyncio
import os
import time

from radius_servidor import base, contabilidad
from radius_servidor.planes import plan_para_suscriptor

from . import coa

MAX_INTENTOS = 5


def espera_base() -> float:
    return float(os.environ.get("ABNG_ESPERA_BASE", "2"))


def _terminar(con, trabajo, estado: str, resultado: str, estado_orden: str | None = None) -> None:
    con.execute("UPDATE cola SET estado = ?, resultado = ? WHERE id = ?", (estado, resultado, trabajo["id"]))
    if estado_orden:
        con.execute("UPDATE ordenes SET estado = ?, detalle = ?, actualizada = ? WHERE clave = ?",
                    (estado_orden, resultado, time.time(), trabajo["clave"]))


async def procesar(con, trabajo, decir=print) -> str:
    """Hace un trabajo de la cola. Devuelve el resultado en una línea."""
    s = base.por_cliente(con, trabajo["cliente"])
    sesiones = contabilidad.vivas(con, cliente=trabajo["cliente"])
    if not sesiones:
        _terminar(con, trabajo, "hecho", "sin-sesion: lo recibirá en su próximo Access-Request", "sin-sesion")
        return f"cliente {s['cliente']}: sin sesión viva; no hay nada que empujar"
    plan = plan_para_suscriptor(s, base.planes(con))
    resultados = []
    reintentar = alarma = False
    for sesion in sesiones:
        if trabajo["accion"] == "disconnect":
            r = await coa.desconectar(sesion["nas"], sesion["sesion_id"])
            texto = f"Disconnect {sesion['sesion_id']} en {sesion['nas']}: {r.causa}"
        else:
            r = await coa.cambiar(sesion["nas"], sesion["sesion_id"], plan)
            texto = f"CoA {plan.nombre} a {sesion['sesion_id']} en {sesion['nas']}: {r.causa}"
            if r.causa == "Invalid-Attribute-Value" and not coa.perfil_en_configuracion(sesion["nas"], plan.nombre):
                # Un Disconnect no lo arregla: la sesión nueva pediría el mismo perfil. Lo tiene que ver red.
                texto += f"; {plan.nombre} no está en la configuración de {sesion['nas']}: no desconecto, ALARMA a red"
                alarma = True
            elif r.plan_b:
                r2 = await coa.desconectar(sesion["nas"], sesion["sesion_id"])
                texto += f"; plan B, Disconnect: {r2.causa}"
                r = r2
        if r.sesion_no_existe:
            # El BNG dice que no la tiene: en la tabla queda como fantasma (capítulo 09).
            con.execute("UPDATE sesiones SET estado = 'fantasma', fin = ultimo_aviso, causa = 'coa-503' "
                        "WHERE nas = ? AND sesion_id = ?", (sesion["nas"], sesion["sesion_id"]))
            texto += " (la marco fantasma)"
        reintentar = reintentar or r.reintentar
        resultados.append(texto)
    resumen = "; ".join(resultados)
    intentos = trabajo["intentos"] + 1
    if reintentar and intentos < MAX_INTENTOS:
        espera = espera_base() * 2 ** (intentos - 1)
        con.execute("UPDATE cola SET estado = 'pendiente', intentos = ?, proximo = ?, resultado = ? WHERE id = ?",
                    (intentos, time.time() + espera, resumen, trabajo["id"]))
        con.execute("UPDATE ordenes SET detalle = ?, actualizada = ? WHERE clave = ?",
                    (f"reintento {intentos} en {espera:g} s: {resumen}", time.time(), trabajo["clave"]))
        return f"cliente {s['cliente']}: {resumen} -> reintento {intentos} en {espera:g} s"
    if reintentar or alarma:
        con.execute("UPDATE cola SET intentos = ? WHERE id = ?", (intentos, trabajo["id"]))
        if alarma:
            _terminar(con, trabajo, "muerto", resumen, "fallida")
            return f"cliente {s['cliente']}: {resumen} -> MUERTO: lo tiene que mirar una persona de red"
        _terminar(con, trabajo, "muerto", resumen, "fallida")
        return f"cliente {s['cliente']}: {resumen} -> MUERTO tras {intentos} intentos (lo encontrará la reconciliación)"
    con.execute("UPDATE cola SET intentos = ? WHERE id = ?", (intentos, trabajo["id"]))
    _terminar(con, trabajo, "hecho", resumen, "aplicada")
    return f"cliente {s['cliente']}: {resumen}"


def tomar(con, limite: int = 20) -> list:
    """Los trabajos listos, marcados en_proceso (para que otro trabajador no los tome)."""
    con.execute("BEGIN IMMEDIATE")
    filas = con.execute("SELECT * FROM cola WHERE estado = 'pendiente' AND proximo <= ? ORDER BY id LIMIT ?",
                        (time.time(), limite)).fetchall()
    for f in filas:
        con.execute("UPDATE cola SET estado = 'en_proceso' WHERE id = ?", (f["id"],))
    con.execute("COMMIT")
    return filas


async def una_vuelta(con, decir=print, concurrencia: int = 10) -> int:
    trabajos = tomar(con)
    if not trabajos:
        return 0
    semaforo = asyncio.Semaphore(concurrencia)

    async def uno(t):
        async with semaforo:
            try:
                decir(f"[trabajador] {await procesar(con, t, decir)}")
            except Exception as e:  # que un trabajo roto no pare a los demás
                con.execute("UPDATE cola SET estado = 'pendiente', proximo = ?, resultado = ? WHERE id = ?",
                            (time.time() + espera_base(), f"error: {e}", t["id"]))
                decir(f"[trabajador] error con el trabajo {t['id']}: {e}")

    await asyncio.gather(*(uno(t) for t in trabajos))
    return len(trabajos)


async def correr(con, decir=print, hasta_vaciar: bool = False) -> None:
    # Lo que quedó en_proceso de una corrida anterior (un corte) vuelve a pendiente.
    con.execute("UPDATE cola SET estado = 'pendiente' WHERE estado = 'en_proceso'")
    while True:
        hechos = await una_vuelta(con, decir)
        if hasta_vaciar and not hechos:
            pendientes = con.execute("SELECT COUNT(*) FROM cola WHERE estado IN ('pendiente', 'en_proceso')").fetchone()[0]
            if not pendientes:
                return
        await asyncio.sleep(0.3 if hechos else 0.5)
