"""Capítulo 13. Se cae un servidor: cuántos pedidos se demoran o se pierden, con y sin Status-Server.

Simula lo que hace un BNG con dos servidores RADIUS (radius-1 y radius-2):
manda una autenticación cada 0,2 s durante --segundos y cuenta las que no
tuvieron respuesta y las que tuvieron que esperar a que venciera el primer servidor. A mitad de la prueba TÚ apagas radius-1 (Ctrl+C en
su terminal) y lo vuelves a levantar.

- Sin --status-server: cuando radius-1 no responde, lo marca caído y lo deja de usar
  30 s a ciegas; después vuelve a probarlo con pedidos de clientes (y los pierde si sigue caído).
- Con --status-server: a los caídos les pregunta «¿estás vivo?» cada 2 s y vuelve a
  usarlos apenas contestan, sin arriesgar pedidos de clientes.

    python -m radius_servidor --nombre radius-2 --auth 1822 --acct 1823    (en otra terminal)
    python -m soluciones.cap13.conmutar --segundos 60
    python -m soluciones.cap13.conmutar --segundos 60 --status-server
"""
from __future__ import annotations

import argparse
import asyncio
import time

from pyrad import packet

from comun import acacias, inventario
from comun.pedidos import access_request, status_server
from comun.radius import SinRespuesta, correr, enviar_async

SERVIDORES = [("radius-1", 1812), ("radius-2", 1822)]


async def principal(a):
    nas = inventario.bng("BNG-NORTE-1")
    lineas = [c.linea for c in acacias.las_acacias()]
    caidos: dict[str, float] = {}
    perdidos = atendidos = demorados = 0
    por_servidor = {n: 0 for n, _ in SERVIDORES}

    async def vigilar():
        while True:
            await asyncio.sleep(2)
            for nombre, puerto in SERVIDORES:
                if nombre in caidos:
                    try:
                        await enviar_async(status_server(nas["secreto"], nas["nombre"]), "127.0.0.1", puerto,
                                           espera=0.5, intentos=1)
                        del caidos[nombre]
                        print(f"   Status-Server: {nombre} volvió")
                    except SinRespuesta:
                        pass

    if a.status_server:
        asyncio.ensure_future(vigilar())
    fin = time.monotonic() + a.segundos
    i = 0
    while time.monotonic() < fin:
        i += 1
        pedido_hecho = False
        fallo_alguno = False
        ahora = time.monotonic()
        for nombre, puerto in SERVIDORES:
            if caidos.get(nombre, 0) > ahora:
                continue
            pedido = access_request(nas["secreto"], nas["nombre"], nas["nas_ip"], linea=lineas[i % len(lineas)])
            try:
                r, _ = await enviar_async(pedido, "127.0.0.1", puerto, espera=0.5, intentos=2)
                atendidos += r.code == packet.AccessAccept
                por_servidor[nombre] += 1
                pedido_hecho = True
                demorados += fallo_alguno
                break
            except SinRespuesta:
                fallo_alguno = True
                caidos[nombre] = time.monotonic() + (3600 if a.status_server else 30)
                print(f"   {nombre} no responde: paso al siguiente")
        if not pedido_hecho:
            perdidos += 1
        await asyncio.sleep(0.2)
    print(f"atendidos {atendidos} ({por_servidor}); demorados {demorados}; perdidos {perdidos}")
    print("Ojo: cada vez que el «primero» no responde, ese pedido esperó 1 s (dos intentos de 0,5 s) antes de ir al segundo.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--segundos", type=float, default=60)
    p.add_argument("--status-server", action="store_true")
    a = p.parse_args()
    correr(principal(a))


if __name__ == "__main__":
    main()
