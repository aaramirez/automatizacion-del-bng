"""Capítulo 05. La máquina de estados del cliente: dispara eventos y mira qué respondería RADIUS.

Usa una base temporal (no toca tu suscriptores.db). Para un cliente recién
instalado (en-portal) recorre: prueba gratis, fin de la prueba, activar, mora,
pago, un evento imposible y la baja; en cada paso arma el Access-Accept (o el
Reject) que recibiría su BNG de la marca X.

    python -m soluciones.cap05.maquina_de_estados
"""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

from comun import inventario
from radius_servidor import base, estados
from radius_servidor.servidor import ServidorRadius


def main():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "estados.db"
        con = base.crear(ruta)
        servidor = ServidorRadius(ruta, registros=None, silencio=True)
        bng = inventario.bng("BNG-NORTE-1")
        cliente = 48052  # Ana Torres: la ponemos como recién instalada
        base.actualizar(con, cliente, estado="en-portal")
        for evento in ["prueba", "fin-prueba", "activar", "mora", "pago", "activar", "baja"]:
            s = base.por_cliente(con, cliente)
            try:
                nuevo = estados.siguiente(s["estado"], evento)
            except estados.TransicionInvalida as e:
                print(f"{s['estado']:10} --{evento}--> NO: {e}\n")
                continue
            campos = {"estado": nuevo}
            if nuevo == "en-prueba":
                campos["fin_prueba"] = time.time() + 7 * 86400
            base.actualizar(con, cliente, **campos)
            s = base.por_cliente(con, cliente)
            print(f"{evento:>10}: {s['estado']}  ->  {estados.RESPUESTA[s['estado']]}")
            if estados.acepta(s["estado"]):
                for nombre, valor in servidor.atributos_para(s, bng):
                    if nombre in ("X-Perfil-Servicio", "X-Redireccion-Portal", "Session-Timeout"):
                        print(f"            {nombre} = {valor}")
            print()
        servidor.con.close()
        con.close()


if __name__ == "__main__":
    main()
