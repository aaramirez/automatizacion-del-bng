"""Capítulo 03. Un servidor RADIUS mínimo para el BNG, en unas 80 líneas.

Es la práctica del capítulo: reconocer a la casa por su línea, decidir aceptar o
rechazar, devolver los atributos y responder IGUAL a una retransmisión. No usa
la base ni la capa de traducción: los clientes están en un diccionario de Python.
El servidor completo del proyecto (radius_servidor/) hace lo mismo con más cuidado.

    python -m soluciones.cap03.servidor_minimo                 (escucha en 127.0.0.1:1912)
    python -m herramientas.radclient auth --servidor 1912 --linea "OLT-NORTE-1 xpon 0/5/3:1"
    python -m herramientas.radclient auth --servidor 1912 --linea "OLT-NORTE-1 xpon 0/5/3:1" --repetir
    python -m herramientas.radclient auth --servidor 1912 --linea "OLT-NORTE-1 xpon 0/9/9:9"
"""
from __future__ import annotations

import socket
import time

from pyrad import packet

from comun.radius import diccionario

# Un secreto por BNG: el que pregunta se reconoce por su NAS-Identifier.
SECRETOS = {"BNG-NORTE-1": b"secreto-norte-1", "BNG-NORTE-2": b"secreto-norte-2"}

# «Esta línea es de este cliente con este plan»: la base, reducida a lo mínimo.
LINEAS = {
    "OLT-NORTE-1 xpon 0/5/3:1": {"cliente": 48211, "nombre": "Elena Paredes", "perfil": "PLAN-200"},
    "OLT-NORTE-1 xpon 0/5/3:5": {"cliente": 48214, "nombre": "Carmen Díaz", "perfil": "PLAN-500"},
}


def nas_identifier(datos: bytes) -> str | None:
    i = 20
    while i + 2 <= len(datos):
        tipo, largo = datos[i], datos[i + 1]
        if largo < 2:
            return None
        if tipo == 32:
            return datos[i + 2:i + largo].decode()
        i += largo
    return None


def responder(datos: bytes, dic) -> bytes | None:
    secreto = SECRETOS.get(nas_identifier(datos))
    if secreto is None:
        return None  # un BNG que no conozco: ni contesto
    pedido = packet.AuthPacket(secret=secreto, dict=dic, packet=datos)
    if pedido.message_authenticator and not pedido.verify_message_authenticator():
        return None  # firmado con otro secreto
    linea = pedido.get("User-Name", [""])[0]  # en IPoE, el usuario es la línea
    cliente = LINEAS.get(linea)
    respuesta = pedido.CreateReply()  # copia identificador y autenticador
    if cliente:
        respuesta.code = packet.AccessAccept
        respuesta["Framed-Pool"] = "ACACIAS-CGN"
        respuesta["X-Perfil-Servicio"] = cliente["perfil"]
        respuesta["Acct-Interim-Interval"] = 900
        respuesta["Class"] = f"cli={cliente['cliente']}".encode()
        print(f"  {linea}: Access-Accept {cliente['perfil']} ({cliente['nombre']})", flush=True)
    else:
        respuesta.code = packet.AccessReject
        respuesta["Reply-Message"] = "línea desconocida"
        print(f"  {linea}: Access-Reject", flush=True)
    return respuesta.ReplyPacket()


def main(puerto: int = 1912):
    dic = diccionario()
    recientes: dict[tuple, tuple[float, bytes]] = {}
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", puerto))
    if hasattr(socket, "SIO_UDP_CONNRESET"):
        s.ioctl(socket.SIO_UDP_CONNRESET, False)  # Windows: que un ICMP no rompa el socket
    s.settimeout(0.5)  # para que Ctrl+C funcione también en Windows
    print(f"servidor mínimo en 127.0.0.1:{puerto} (Ctrl+C para salir)", flush=True)
    while True:
        try:
            datos, origen = s.recvfrom(4096)
        except (socket.timeout, ConnectionResetError):
            continue
        clave = (origen, datos[1], datos[4:20])  # origen + identificador + autenticador
        if clave in recientes and time.monotonic() - recientes[clave][0] < 30:
            print(f"  retransmisión del id {datos[1]}: mando la MISMA respuesta, sin volver a decidir", flush=True)
            s.sendto(recientes[clave][1], origen)
            continue
        crudo = responder(datos, dic)
        if crudo:
            recientes[clave] = (time.monotonic(), crudo)
            s.sendto(crudo, origen)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
