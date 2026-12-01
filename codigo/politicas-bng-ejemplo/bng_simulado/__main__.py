"""Levanta un BNG simulado.

    python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
    python -m bng_simulado --nombre BNG-NORTE-2          (lo que falte sale de inventario.yaml y secretos.yaml)
    python -m bng_simulado --nombre BNG-SUR-1            (marca Y, Los Pinos)

Al arrancar: carga su configuración desde config_bng/datos (como si ya estuviera
desplegada), manda Accounting-On y conecta sus casas de a --ritmo por segundo.
El respaldo (BNG-NORTE-2) arranca sin sesiones: --casas todas para que las tome.
"""
from __future__ import annotations

import argparse
import asyncio
import sys

import uvicorn

from comun import inventario
from comun.radius import correr as correr_asyncio, escuchar
from config_bng import datos as datos_cfg

from .bng import BNG
from .control_api import crear_app
from .netconf import levantar_netconf


async def correr(a) -> None:
    config = datos_cfg.cargar(a.nombre)
    bng = BNG(a.nombre, a.marca, a.secreto, config, interim=a.interim, acelerar=a.acelerar, reconectar=a.reconectar,
              status_server=a.status_server, detalle=a.detalle)
    await escuchar(bng.atender_coa, a.host, a.coa)
    if a.netconf:
        await levantar_netconf(bng, a.host, a.netconf)
    servidor_http = uvicorn.Server(uvicorn.Config(crear_app(bng), host=a.host, port=a.control, log_level="warning"))
    bucle = asyncio.get_running_loop()
    bucle.create_task(servidor_http.serve())
    bucle.create_task(bng.bucle_interim())
    if a.status_server:
        bucle.create_task(bng.vigilar_servidores())
    bng.decir(f"marca {bng.marca}, NAS-IP {bng.nas_ip}; CoA en {a.host}:{a.coa}, NETCONF en {a.netconf or '(cerrado)'}, "
              f"control en http://{a.host}:{a.control}; RADIUS: "
              + ", ".join(f"{s['nombre']} ({s['direccion']}:{s['auth']})" for s in bng.servidores())
              + (" con Status-Server" if a.status_server else ""))
    if not a.sin_accounting_on:
        await bng.anunciar_arranque()
    if a.casas != "ninguna":
        await bng.abrir_todas(None if a.casas == "todas" else int(a.casas), a.ritmo)
    await asyncio.Event().wait()


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m bng_simulado", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--nombre", default="BNG-NORTE-1")
    p.add_argument("--marca", help="X o Y (por omisión, la del inventario)")
    p.add_argument("--secreto", help="el secreto RADIUS de este BNG (por omisión, el de secretos.yaml)")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--coa", type=int, help="puerto de CoA y Disconnect (3799 en BNG-NORTE-1)")
    p.add_argument("--netconf", type=int, help="puerto NETCONF (8302 en BNG-NORTE-1; 0 = cerrado)")
    p.add_argument("--control", type=int, help="puerto del control de laboratorio (8091 en BNG-NORTE-1)")
    p.add_argument("--casas", default=None, help="cuántas casas conectar: todas, ninguna o un número")
    p.add_argument("--ritmo", type=float, default=50, help="casas por segundo al arrancar")
    p.add_argument("--interim", type=int, help="segundos entre Interim-Update (por omisión, lo que diga RADIUS: 900)")
    p.add_argument("--acelerar", type=float, default=1.0, help="multiplica el tráfico simulado (para ver gigawords)")
    p.add_argument("--reconectar", type=float, default=3.0, help="segundos hasta que una casa desconectada vuelve")
    p.add_argument("--status-server", action="store_true", help="vigila los servidores RADIUS caídos con Status-Server")
    p.add_argument("--sin-accounting-on", action="store_true", help="no avisa a RADIUS que arrancó (quedan fantasmas)")
    p.add_argument("-v", "--detalle", action="store_true", help="muestra cada sesión y cada CoA completo")
    a = p.parse_args(argv)
    try:
        inv = inventario.bng(a.nombre)
    except KeyError:
        inv = {}
        if not (a.marca and a.secreto and a.coa and a.control):
            sys.exit(f"{a.nombre} no está en inventario.yaml: da --marca, --secreto, --coa y --control")
    a.marca = (a.marca or inv["marca"]).upper()
    a.secreto = a.secreto or inv["secreto"]
    a.coa = a.coa or inv["coa"]
    a.netconf = inv.get("netconf", 0) if a.netconf is None else a.netconf
    a.control = a.control or inv["control"]
    if a.casas is None:
        a.casas = "ninguna" if inv.get("rol") == "respaldo" else "todas"
    try:
        correr_asyncio(correr(a))
    except KeyboardInterrupt:
        print("\napagado")


if __name__ == "__main__":
    main()
