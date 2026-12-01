"""Prueba de carga del servidor RADIUS (capítulos 13 y 15): ¿cuántas autenticaciones por segundo aguanta?

Manda Access-Request de las casas de Las Acacias (como lo haría un BNG) a un
ritmo fijo, escalón por escalón, y mide cuántas vuelven aceptadas, rechazadas o
sin respuesta, y cuánto tardan (mediana, p95 y p99).

    # escalones de 50, 100, 200 y 400 pedidos por segundo, 5 segundos cada uno
    python -m herramientas.cargar --rps 50,100,200,400 --duracion 5
    # «vuelve la luz»: todas las casas piden a la vez, y otra vez repartidas en 10 s
    python -m herramientas.cargar --tormenta 202
    python -m herramientas.cargar --tormenta 202 --dispersion 10
    # un 10 % de líneas que no existen (rechazos)
    python -m herramientas.cargar --rps 100 --desconocidas 0.1

El punto de quiebre es el escalón donde la latencia se dispara o aparecen
pedidos sin respuesta: hasta ahí llega ese servidor con esa base.
"""
from __future__ import annotations

import argparse
import asyncio
import random
import statistics
import time

from pyrad import packet

from comun import acacias, inventario
from comun.pedidos import access_request
from comun.radius import SinRespuesta, enviar_async, separar_destino


class Resultados:
    def __init__(self):
        self.ms: list[float] = []
        self.accept = self.reject = self.perdidos = 0

    def resumen(self, segundos: float) -> str:
        total = self.accept + self.reject + self.perdidos
        if self.ms:
            orden = sorted(self.ms)
            p = lambda q: orden[min(len(orden) - 1, int(q * len(orden)))]  # noqa: E731
            lat = f"mediana {statistics.median(orden):6.1f} ms  p95 {p(0.95):6.1f}  p99 {p(0.99):6.1f}  máx {orden[-1]:6.1f}"
        else:
            lat = "sin respuestas"
        return (f"{total:5} pedidos en {segundos:5.1f} s ({total / segundos:6.1f}/s)  accept {self.accept:5}  "
                f"reject {self.reject:4}  sin respuesta {self.perdidos:4}  {lat}")


async def un_pedido(destino, nas, linea, espera, res: Resultados):
    pedido = access_request(nas["secreto"], nas["nombre"], nas["nas_ip"], linea=linea)
    try:
        respuesta, ms = await enviar_async(pedido, *destino, espera=espera, intentos=1, propio=True)
    except SinRespuesta:
        res.perdidos += 1
        return
    res.ms.append(ms)
    if respuesta.code == packet.AccessAccept:
        res.accept += 1
    else:
        res.reject += 1


def _linea(lineas, desconocidas):
    if random.random() < desconocidas:
        return f"OLT-NORTE-1 xpon 0/9/9:{random.randint(1, 128)}"  # una línea que no es de nadie
    return random.choice(lineas)


async def escalon(destino, nas, lineas, rps: float, duracion: float, espera: float, desconocidas: float) -> Resultados:
    res = Resultados()
    tareas = []
    inicio = time.perf_counter()
    n = int(rps * duracion)
    for i in range(n):
        # Cada pedido sale a su hora: i / rps segundos después del inicio.
        atraso = inicio + i / rps - time.perf_counter()
        if atraso > 0:
            await asyncio.sleep(atraso)
        tareas.append(asyncio.ensure_future(un_pedido(destino, nas, _linea(lineas, desconocidas), espera, res)))
    await asyncio.gather(*tareas)
    print(f"{rps:7.0f}/s pedidos: {res.resumen(time.perf_counter() - inicio)}", flush=True)
    return res


async def tormenta(destino, nas, lineas, cuantas: int, dispersion: float, espera: float) -> Resultados:
    res = Resultados()
    elegidas = (lineas * (cuantas // len(lineas) + 1))[:cuantas]

    async def una(linea):
        if dispersion:
            await asyncio.sleep(random.uniform(0, dispersion))  # el retraso aleatorio que frena la tormenta
        await un_pedido(destino, nas, linea, espera, res)

    inicio = time.perf_counter()
    await asyncio.gather(*(una(linea) for linea in elegidas))
    texto = "todas a la vez" if not dispersion else f"repartidas en {dispersion:g} s"
    print(f"tormenta de {cuantas} casas, {texto}: {res.resumen(time.perf_counter() - inicio)}", flush=True)
    return res


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m herramientas.cargar", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--servidor", default="127.0.0.1:1812")
    p.add_argument("--nas", default="BNG-NORTE-1")
    p.add_argument("--rps", default="50,100,200", help="pedidos por segundo de cada escalón, separados por comas")
    p.add_argument("--duracion", type=float, default=5, help="segundos de cada escalón")
    p.add_argument("--espera", type=float, default=1.0, help="segundos hasta dar un pedido por perdido")
    p.add_argument("--desconocidas", type=float, default=0.0, help="fracción de líneas que no existen")
    p.add_argument("--tormenta", type=int, help="en lugar de escalones: N casas que piden sesión a la vez")
    p.add_argument("--dispersion", type=float, default=0.0, help="con --tormenta: reparte los pedidos en N segundos")
    a = p.parse_args(argv)
    destino = separar_destino(a.servidor, 1812)
    nas = inventario.bng(a.nas)
    lineas = [c.linea for c in acacias.las_acacias()]
    print(f"prueba de carga contra {destino[0]}:{destino[1]} como {nas['nombre']} ({len(lineas)} líneas de Las Acacias)")
    # Aquí sí el bucle por omisión: en Windows el «selector» no admite más de 512 sockets
    # y cada pedido de la prueba usa el suyo (como si vinieran de muchos BNG).
    if a.tormenta:
        asyncio.run(tormenta(destino, nas, lineas, a.tormenta, a.dispersion, a.espera))
        return
    for rps in [float(x) for x in a.rps.split(",")]:
        asyncio.run(escalon(destino, nas, lineas, rps, a.duracion, a.espera, a.desconocidas))


if __name__ == "__main__":
    main()
