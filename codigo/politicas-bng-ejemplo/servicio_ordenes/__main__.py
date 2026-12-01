"""Línea de comandos del servicio de órdenes (la API se levanta con uvicorn).

    uvicorn servicio_ordenes.api:app --port 8000
    python -m servicio_ordenes trabajador [--hasta-vaciar]   corre el trabajador solo (con ABNG_TRABAJADOR=0 en la API)
    python -m servicio_ordenes reconciliar [--corregir] [--bng BNG-NORTE-1]
    python -m servicio_ordenes cola [--estado muerto]
"""
from __future__ import annotations

import argparse
import asyncio
import time

from comun.radius import correr
from radius_servidor import base

from . import reconciliacion, trabajador


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m servicio_ordenes", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="comando", required=True)
    s = sub.add_parser("trabajador")
    s.add_argument("--hasta-vaciar", action="store_true", help="termina cuando la cola queda vacía")
    s = sub.add_parser("reconciliar")
    s.add_argument("--corregir", action="store_true", help="encola un CoA o Disconnect por cada diferencia")
    s.add_argument("--bng", action="append", help="solo este BNG (se puede repetir)")
    s = sub.add_parser("cola")
    s.add_argument("--estado")
    a = p.parse_args(argv)
    con = base.crear()
    if a.comando == "trabajador":
        try:
            correr(trabajador.correr(con, lambda t: print(f"[{time.strftime('%H:%M:%S')}] {t}", flush=True),
                                          hasta_vaciar=a.hasta_vaciar))
        except KeyboardInterrupt:
            print("\napagado")
    elif a.comando == "reconciliar":
        informe = reconciliacion.comparar(con, a.bng)
        reconciliacion.imprimir(informe)
        if a.corregir:
            n = reconciliacion.corregir(con, informe)
            print(f"encolados {n} arreglos; los manda el trabajador (el de la API o `python -m servicio_ordenes trabajador`)")
    else:
        sql, args = "SELECT * FROM cola", []
        if a.estado:
            sql += " WHERE estado = ?"
            args.append(a.estado)
        for f in con.execute(sql + " ORDER BY id", args):
            print(f"{f['id']:5} {f['clave'][:36]:36} cliente {f['cliente']} {f['accion']:10} {f['estado']:10} "
                  f"intentos {f['intentos']}  {f['resultado'] or ''}")


if __name__ == "__main__":
    main()
