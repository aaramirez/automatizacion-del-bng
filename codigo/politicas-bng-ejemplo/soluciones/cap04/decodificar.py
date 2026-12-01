"""Capítulo 04. Leer una respuesta RADIUS byte por byte: con y sin el diccionario del fabricante.

    python -m soluciones.cap04.decodificar                  (un Access-Accept de ejemplo para Elena, marca X)
    python -m soluciones.cap04.decodificar --hex "02 07 00 2f ..."
    python -m soluciones.cap04.decodificar --sin-marcas     (solo el diccionario estándar)

Recorre los atributos a mano (tipo, largo, valor) y, en el 26 (Vendor-Specific),
el número de fabricante y sus subatributos. Con el diccionario de la marca, cada
subatributo tiene nombre; sin él, solo números y bytes.
"""
from __future__ import annotations

import argparse
import struct

from pyrad import packet

from pyrad.dictionary import Dictionary

from comun.radius import DICCIONARIOS, NOMBRE_CODIGO, diccionario


def ejemplo() -> bytes:
    p = packet.AuthPacket(code=packet.AccessAccept, id=42, secret=b"secreto-norte-1", authenticator=b"\0" * 16,
                          dict=diccionario())
    p["Framed-Pool"] = "ACACIAS-CGN"
    p["X-Perfil-Servicio"] = "PLAN-500"
    p["Acct-Interim-Interval"] = 900
    return p.ReplyPacket()


def nombre_de(dic, clave):
    try:
        return dic.attrindex.GetBackward(clave)
    except KeyError:
        return None


def recorrer(crudo: bytes, dic) -> None:
    codigo, ident, largo = struct.unpack("!BBH", crudo[:4])
    print(f"código {codigo} ({NOMBRE_CODIGO.get(codigo, '?')}), id {ident}, largo {largo}")
    print(f"autenticador {crudo[4:20].hex()}")
    i = 20
    while i < largo:
        tipo, l = crudo[i], crudo[i + 1]
        valor = crudo[i + 2:i + l]
        if tipo == 26:
            fabricante = struct.unpack("!L", valor[:4])[0]
            j = 4
            while j < len(valor):
                sub, sl = valor[j], valor[j + 1]
                dato = valor[j + 2:j + sl]
                nombre = nombre_de(dic, (fabricante, sub))
                print(f"  26 Vendor-Specific  fabricante {fabricante}  sub {sub}: "
                      f"{nombre or '(sin nombre: falta el diccionario)'} = {dato!r}")
                j += sl
        else:
            print(f"  {tipo:3} {nombre_de(dic, tipo) or '?':22} largo {l:3}  {valor!r}")
        i += l


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hex", help="los bytes del paquete, en hexadecimal")
    p.add_argument("--sin-marcas", action="store_true")
    a = p.parse_args()
    crudo = bytes.fromhex(a.hex.replace(" ", "")) if a.hex else ejemplo()
    dic = Dictionary(str(DICCIONARIOS / "dictionary")) if a.sin_marcas else diccionario()
    recorrer(crudo, dic)


if __name__ == "__main__":
    main()
