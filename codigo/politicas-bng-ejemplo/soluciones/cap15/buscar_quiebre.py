"""Capítulo 15. Prueba de carga automática: sube los pedidos por segundo hasta encontrar el punto de quiebre.

Empieza en --desde pedidos por segundo y multiplica por 1,5 en cada escalón hasta que
pase una de dos cosas: más de un 1 % de pedidos sin respuesta, o un p95 por encima
de --p95 milisegundos. Ese escalón es el quiebre; el anterior, la capacidad.

    python -m soluciones.cap15.buscar_quiebre [--desde 50] [--p95 100] [--servidor 1812]

Para ver cómo cambia con una base lenta:  python -m radius_servidor --demora-base 0.005
"""
from __future__ import annotations

import argparse
import asyncio

from comun import acacias, inventario
from comun.radius import separar_destino
from herramientas.cargar import escalon


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--servidor", default="127.0.0.1:1812")
    p.add_argument("--desde", type=float, default=50)
    p.add_argument("--p95", type=float, default=100, help="milisegundos aceptables para el percentil 95")
    p.add_argument("--duracion", type=float, default=3)
    p.add_argument("--maximo", type=float, default=3000)
    a = p.parse_args()
    destino = separar_destino(a.servidor, 1812)
    nas = inventario.bng("BNG-NORTE-1")
    lineas = [c.linea for c in acacias.las_acacias()]
    rps, capacidad = a.desde, None
    while rps <= a.maximo:
        r = asyncio.run(escalon(destino, nas, lineas, rps, a.duracion, 1.0, 0.0))
        total = r.accept + r.reject + r.perdidos
        orden = sorted(r.ms)
        p95 = orden[int(0.95 * len(orden))] if orden else float("inf")
        if r.perdidos > 0.01 * total or p95 > a.p95:
            motivo = f"{r.perdidos} sin respuesta" if r.perdidos > 0.01 * total else f"p95 de {p95:.0f} ms"
            print(f"\nquiebre a {rps:.0f} pedidos/s ({motivo}); capacidad: unos {capacidad or 0:.0f} pedidos/s")
            return
        capacidad = rps
        rps *= 1.5
    print(f"\nllegó a {a.maximo:.0f} pedidos/s sin quebrarse")


if __name__ == "__main__":
    main()
