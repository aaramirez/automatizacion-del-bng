"""Capítulo 04. Agregar una marca nueva (la Z) a la capa de traducción, sin tocar el resto del código.

La práctica: el mismo plan para tres marcas. Para la marca Z hacen falta dos cosas:
1. su diccionario (soluciones/cap04/dictionary.marca_z), para que los atributos tengan nombre;
2. una función de traducción registrada en TRADUCTORES.
Nada más cambia: ni el servidor ni el servicio de órdenes saben qué marca es cada BNG.

    python -m soluciones.cap04.marca_z
"""
from __future__ import annotations

from pathlib import Path

from pyrad import packet
from pyrad.dictionary import Dictionary

from comun.radius import DICCIONARIOS, describir
from radius_servidor.planes import TRADUCTORES, PlanAbstracto, traducir

DICCIONARIO_Z = Path(__file__).resolve().parent / "dictionary.marca_z"


def _megas(kbps: int) -> int:
    return kbps // 1000


def marca_z(plan: PlanAbstracto) -> list[tuple[str, object]]:
    """Marca Z: «bajada/subida» en megas en un solo texto, y el portal como grupo de acceso 7."""
    atributos = [("Z-Velocidad", f"{_megas(plan.bajada_kbps)}/{_megas(plan.subida_kbps)}")]
    if plan.portal:
        atributos += [("Z-Grupo-Acceso", 7), ("Z-Portal", plan.portal)]
    else:
        atributos.append(("Z-Grupo-Acceso", 0))
    return atributos


TRADUCTORES["Z"] = marca_z  # registrarla: desde aquí, traducir(plan, "Z") funciona


def main():
    planes = [PlanAbstracto("PLAN-200", 200_000, 100_000), PlanAbstracto("PLAN-500", 500_000, 250_000),
              PlanAbstracto("SUSPENDIDO", 1_000, 1_000, portal="http://pagos.fibraejemplo.example/portal")]
    for plan in planes:
        print(plan.nombre)
        for marca in ("X", "Y", "Z"):
            print(f"  {marca}: " + ", ".join(f"{a} = {v}" for a, v in traducir(plan, marca)))

    # Un Access-Accept para un BNG de la marca Z, armado con su diccionario...
    con_z = Dictionary(str(DICCIONARIOS / "dictionary"), str(DICCIONARIO_Z))
    respuesta = packet.AuthPacket(code=packet.AccessAccept, id=7, secret=b"secreto-z", authenticator=b"\0" * 16, dict=con_z)
    for nombre, valor in traducir(planes[1], "Z"):
        respuesta.AddAttribute(nombre, valor)
    crudo = respuesta.ReplyPacket()
    print("\nLos bytes del Access-Accept para la marca Z:")
    print("  " + crudo.hex(" "))
    # ...leído por alguien que SÍ tiene el diccionario...
    print("\nLeído con dictionary.marca_z:")
    print(describir(packet.Packet(secret=b"secreto-z", dict=con_z, packet=crudo), "  "))
    # ...y por alguien que NO lo tiene: el atributo 26 queda como bytes sin nombre.
    sin_z = Dictionary(str(DICCIONARIOS / "dictionary"))
    print("\nLeído sin el diccionario de la marca Z:")
    p = packet.Packet(secret=b"secreto-z", dict=sin_z, packet=crudo)
    for clave in p.keys():
        print(f"  {clave} = {p[clave]}")


if __name__ == "__main__":
    main()
