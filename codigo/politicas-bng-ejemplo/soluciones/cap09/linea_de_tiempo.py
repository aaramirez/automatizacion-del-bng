"""Capítulo 09. Reconstruir la línea de tiempo de un cliente desde los registros de contabilidad.

Lee la tabla `contabilidad` (cada Accounting-Request tal cual llegó) y, para un
cliente, arma sus sesiones: cuándo empezó cada una, cuántos avisos llegaron,
cuántos faltan o se repiten, el consumo total (con gigawords) y cómo terminó.
También muestra cuánto se perdería sumando sin gigawords.

    python -m soluciones.cap09.linea_de_tiempo --cliente 48211
    python -m soluciones.cap09.linea_de_tiempo --cliente 48211 --intervalo 15   (si el BNG usa --interim 15)

Para tener algo interesante que mirar: con el BNG simulado levantado,
    python -m bng_simulado.control trafico 48211 --gb 6     (más de 4 GiB: el contador de 32 bits da la vuelta)
    python -m bng_simulado.control interim
    python -m bng_simulado.control cortar-luz --casas 5 --sin-stop   (sesiones fantasma)
"""
from __future__ import annotations

import argparse
from datetime import datetime

from radius_servidor import base
from radius_servidor.contabilidad import DOS_A_LA_32, total


def hora(t):
    return datetime.fromtimestamp(t).strftime("%H:%M:%S")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cliente", type=int, required=True)
    p.add_argument("--intervalo", type=int, default=900, help="Acct-Interim-Interval que usa el BNG")
    a = p.parse_args()
    con = base.conectar()
    s = base.por_cliente(con, a.cliente)
    cuenta = s["linea"] or s["usuario"]
    filas = con.execute("SELECT * FROM contabilidad WHERE usuario = ? ORDER BY recibido", (cuenta,)).fetchall()
    sesiones: dict[tuple, list] = {}
    for f in filas:
        sesiones.setdefault((f["nas"], f["sesion_id"]), []).append(f)
    print(f"{s['nombre']} ({cuenta}): {len(filas)} registros en {len(sesiones)} sesiones\n")
    for (nas, sesion), registros in sesiones.items():
        tipos = [r["tipo"] for r in registros]
        vistos = set()
        repetidos = 0
        for r in registros:  # un registro repetido trae los mismos contadores y la misma duración
            huella = (r["tipo"], r["duracion"], r["salida_oct"], r["salida_gw"])
            repetidos += huella in vistos
            vistos.add(huella)
        ultimo = registros[-1]
        con_gw = total(ultimo["salida_oct"], ultimo["salida_gw"])
        sin_gw = int(ultimo["salida_oct"] or 0)
        duracion = ultimo["duracion"] or 0
        esperados = duracion // a.intervalo
        interims = tipos.count("Interim-Update")
        print(f"sesión {sesion} en {nas}: desde {hora(registros[0]['recibido'])}, {duracion} s")
        print(f"  {'con Start' if 'Start' in tipos else 'SIN Start (se perdió: se reconstruye desde el primer aviso)'}; "
              f"{interims} avisos intermedios (se esperaban unos {esperados}); {repetidos} repetidos")
        print(f"  bajada: {con_gw:,} bytes con gigawords"
              + (f"; sin gigawords serían {sin_gw:,}: se pierden {con_gw - sin_gw:,} "
                 f"({(ultimo['salida_gw'] or 0)} vueltas de {DOS_A_LA_32:,})" if ultimo["salida_gw"] else ""))
        if "Stop" in tipos:
            print(f"  terminó: {ultimo['causa']} a las {hora(ultimo['recibido'])}")
        else:
            fila = con.execute("SELECT estado FROM sesiones WHERE nas = ? AND sesion_id = ?", (nas, sesion)).fetchone()
            estado = fila["estado"] if fila else "?"
            print(f"  sin Stop: en la tabla de sesiones figura «{estado}»"
                  + (" (¿fantasma? compara su último aviso con 2,5 intervalos)" if estado == "viva" else ""))
        print()


if __name__ == "__main__":
    main()
