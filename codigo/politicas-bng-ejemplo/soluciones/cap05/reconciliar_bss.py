"""Capítulo 05. Reconciliar la base de RADIUS con el BSS (el dueño del estado de la cuenta).

Compara cliente por cliente la exportación nocturna del BSS con la base de
suscriptores y decide qué se corrige en cada lado. La regla: el estado y el
plan los manda el BSS; si el BSS no conoce a alguien que está en RADIUS, no se
borra solo (alguien tiene que mirarlo).

    python -m radius_servidor bss --salida bss_acacias.csv      (la exportación de ejemplo, con 5 diferencias)
    python -m soluciones.cap05.reconciliar_bss bss_acacias.csv
    python -m soluciones.cap05.reconciliar_bss bss_acacias.csv --corregir     (corrige la base de RADIUS)
"""
from __future__ import annotations

import argparse
import json

from radius_servidor import base, bss


def comparar(con, filas_bss: list[dict]) -> list[dict]:
    en_bss = {f["cliente"]: f for f in filas_bss}
    en_radius = {s["cliente"]: s for s in con.execute("SELECT * FROM suscriptores")}
    diferencias = []
    for cliente, f in en_bss.items():
        s = en_radius.get(cliente)
        if s is None:
            diferencias.append({"cliente": cliente, "que": "falta en RADIUS", "decision": "crear en RADIUS (alta que no llegó)",
                                "bss": f})
            continue
        for campo in ("estado", "plan"):
            if s[campo] != f[campo]:
                diferencias.append({"cliente": cliente, "que": f"{campo}: RADIUS {s[campo]}, BSS {f[campo]}",
                                    "decision": f"poner {campo}={f[campo]} en RADIUS (manda el BSS) y empujar un CoA",
                                    "campo": campo, "valor": f[campo]})
    for cliente, s in en_radius.items():
        if cliente not in en_bss:
            diferencias.append({"cliente": cliente, "que": f"{s['nombre']} está en RADIUS y el BSS no lo conoce",
                                "decision": "NO borrar solo: avisar a facturación (¿cliente sin cobrar?)"})
    return diferencias


def main():
    p = argparse.ArgumentParser()
    p.add_argument("archivo", nargs="?", default="bss_acacias.csv")
    p.add_argument("--corregir", action="store_true")
    a = p.parse_args()
    con = base.crear()
    diferencias = comparar(con, bss.leer(a.archivo))
    for d in diferencias:
        print(f"cliente {d['cliente']}: {d['que']}\n   -> {d['decision']}")
    print(f"{len(diferencias)} diferencias")
    if a.corregir:
        for d in diferencias:
            if "campo" in d:
                antes = base.por_cliente(con, d["cliente"])[d["campo"]]
                base.actualizar(con, d["cliente"], **{d["campo"]: d["valor"]})
                base.auditar(con, "reconciliacion-bss", f"corregir {d['campo']}", cliente=d["cliente"],
                             antes=json.dumps({d["campo"]: antes}), despues=json.dumps({d["campo"]: d["valor"]}))
        print("base corregida (estado y plan). Las sesiones abiertas no cambian hasta un CoA: "
              "para eso, python -m servicio_ordenes reconciliar --corregir")


if __name__ == "__main__":
    main()
