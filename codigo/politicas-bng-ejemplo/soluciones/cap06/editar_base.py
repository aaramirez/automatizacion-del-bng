"""Capítulo 06. Editar la base y mirar cómo cambia el Access-Accept (las tablas de grupo y de cliente).

Es la misma idea de las tablas de FreeRADIUS: `radgroupreply` (atributos de todo
un grupo, aquí `atributos_plan`) y `radreply` (los de un cliente, aquí
`atributos_cliente`). La excepción del cliente gana sobre la del grupo.
Trabaja sobre una copia temporal de la base, no toca tu suscriptores.db.

    python -m soluciones.cap06.editar_base

Pasa cada pedido por las etapas authorize, authenticate y post-auth del servidor,
sin red, y muestra lo que decide cada una.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from comun import inventario
from comun.pedidos import access_request
from radius_servidor import base
from radius_servidor.servidor import ServidorRadius

ELENA = "OLT-NORTE-1 xpon 0/5/3:1"


def mostrar(servidor, titulo):
    bng = inventario.bng("BNG-NORTE-1")
    pedido = access_request(bng["secreto"], "BNG-NORTE-1", bng["nas_ip"], linea=ELENA)
    pedido = type(pedido)(secret=pedido.secret, dict=pedido.dict, packet=pedido.RequestPacket())  # como llega por la red
    d = servidor.decidir(pedido, bng)
    print(f"== {titulo}")
    for etapa in d.etapas:
        print(f"   {etapa}")
    print("   " + ("Access-Accept: " + ", ".join(f"{n}={v}" for n, v in d.atributos) if d.aceptar
                   else f"Access-Reject ({d.motivo})"))
    print()


def main():
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "cap06.db"
        con = base.crear(ruta)
        servidor = ServidorRadius(ruta, registros=None, silencio=True)
        mostrar(servidor, "Elena, como está")
        con.execute("INSERT OR REPLACE INTO atributos_plan VALUES ('PLAN-200', 'Idle-Timeout', '7200')")
        mostrar(servidor, "una fila nueva en el GRUPO PLAN-200 (atributos_plan): todos los de 200 la reciben")
        con.execute("INSERT OR REPLACE INTO atributos_cliente VALUES (48211, 'Idle-Timeout', '0')")
        con.execute("INSERT OR REPLACE INTO atributos_cliente VALUES (48211, 'Session-Timeout', '86400')")
        mostrar(servidor, "dos filas para Elena sola (atributos_cliente): su excepción gana sobre el grupo")
        con.execute("UPDATE suscriptores SET plan = 'PLAN-500' WHERE cliente = 48211")
        mostrar(servidor, "cambio de plan en su ficha: otro perfil; del grupo 200 ya no recibe nada, sus excepciones siguen")
        con.execute("UPDATE suscriptores SET estado = 'baja' WHERE cliente = 48211")
        mostrar(servidor, "dada de baja")
        servidor.con.close()
        con.close()


if __name__ == "__main__":
    main()
