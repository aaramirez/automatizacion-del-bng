"""Un BSS de mentira: la exportación de cuentas que el BSS de Fibra Ejemplo entrega cada noche.

El BSS es el DUEÑO del estado de la cuenta (capítulo 02); la base de RADIUS es
una copia. Esta exportación sale de la misma población de ejemplo, pero con
cinco diferencias a propósito, las que aparecen en la vida real:

1. Marcos Ibáñez (48037) pagó ayer: en el BSS está activo y en RADIUS sigue suspendido.
2. La casa de la ONT 0/5/2:3 se dio de baja en el BSS y en RADIUS sigue activa.
3. Ana Torres (48052) ya pasó a PLAN-500 en el BSS y en RADIUS sigue en PLAN-200.
4. Un alta nueva (cliente 48999, casa 240) está en el BSS y todavía no en RADIUS.
5. El cliente 47102 (mrivas, PPPoE) está en RADIUS pero el BSS no lo conoce.

Uso: python -m radius_servidor bss --salida bss_acacias.csv
"""
from __future__ import annotations

import csv
from pathlib import Path

from comun import acacias

CAMPOS = ["cliente", "nombre", "casa", "plan", "estado", "cuenta"]


def exportacion() -> list[dict]:
    filas = []
    for c in acacias.todas():
        fila = {"cliente": c.cliente, "nombre": c.nombre, "casa": c.casa, "plan": c.plan,
                "estado": c.estado, "cuenta": c.linea if c.acceso == "ipoe" else c.usuario}
        if c.cliente == 48037:
            fila["estado"] = "activo"  # 1. pagó
        if c.linea == "OLT-NORTE-1 xpon 0/5/2:3":
            fila["estado"] = "baja"  # 2. se dio de baja
        if c.cliente == 48052:
            fila["plan"] = "PLAN-500"  # 3. cambio de plan
        if c.cliente == 47102:
            continue  # 5. el BSS no lo conoce
        filas.append(fila)
    filas.append({"cliente": 48999, "nombre": "Titular casa 240", "casa": "240", "plan": "PLAN-500",
                  "estado": "activo", "cuenta": "OLT-NORTE-1 xpon 0/5/3:9"})  # 4. alta nueva
    return filas


def escribir(ruta: str | Path) -> int:
    filas = exportacion()
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(filas)
    return len(filas)


def leer(ruta: str | Path) -> list[dict]:
    with open(ruta, newline="", encoding="utf-8") as f:
        return [dict(r, cliente=int(r["cliente"])) for r in csv.DictReader(f)]
