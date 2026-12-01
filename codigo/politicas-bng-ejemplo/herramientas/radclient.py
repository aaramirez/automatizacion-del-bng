"""Un radclient en Python: manda pedidos RADIUS a mano, en Windows, macOS y Linux.

Hace lo mismo que `radclient` y `radtest` de FreeRADIUS, con los atributos que
mandaría un BNG de Fibra Ejemplo ya puestos.

    # Autenticación IPoE de Elena (la cuenta es la línea)
    python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-1
    # Autenticación PPPoE (usuario y clave), con PAP o con CHAP
    python -m herramientas.radclient auth --usuario jgomez@fibraejemplo --clave gomez-2024
    python -m herramientas.radclient auth --usuario jgomez@fibraejemplo --clave gomez-2024 --chap
    # La misma pregunta dos veces (una retransmisión): la respuesta tiene que ser idéntica
    python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --repetir
    # Contabilidad: inicio, intermedio con más de 4 GiB (gigawords) y fin
    python -m herramientas.radclient acct --tipo start   --sesion PRUEBA-1 --linea "OLT-NORTE-1 xpon 0/5/3:1" --ip 100.64.12.37
    python -m herramientas.radclient acct --tipo interim --sesion PRUEBA-1 --linea "OLT-NORTE-1 xpon 0/5/3:1" --salida 6500000000 --duracion 900
    python -m herramientas.radclient acct --tipo stop    --sesion PRUEBA-1 --linea "OLT-NORTE-1 xpon 0/5/3:1" --salida 9000000000 --causa Lost-Carrier
    # CoA y Disconnect al BNG simulado (puerto 3799 de BNG-NORTE-1)
    python -m herramientas.radclient coa --usuario "OLT-NORTE-1 xpon 0/5/3:1" --perfil PLAN-500
    python -m herramientas.radclient disconnect --sesion N1-000001
    # ¿Está vivo? (Status-Server)
    python -m herramientas.radclient status --servidor 1812

El secreto, si no se da, es el del BNG de --nas en secretos.yaml.
"""
from __future__ import annotations

import argparse
import sys

from pyrad import packet

from comun import inventario
from comun.pedidos import access_request, accounting_request, coa_request, status_server
from comun.radius import SinRespuesta, abrir_socket, describir, enviar, separar_destino


def _atributos_extra(lista):
    salida = []
    for texto in lista or []:
        nombre, _, valor = texto.partition("=")
        valor = valor.strip()
        salida.append((nombre.strip(), int(valor) if valor.isdigit() else valor))
    return salida


def _mostrar_envio(pedido, destino, detalle=True):
    print(describir(pedido, f"-> {destino[0]}:{destino[1]}  "))


def _mandar(pedido, destino, a, sock=None):
    try:
        respuesta, ms = enviar(pedido, *destino, espera=a.espera, intentos=a.intentos, sock=sock,
                               avisar=lambda n: print(f"   (sin respuesta: intento {n}, los mismos bytes)"))
    except SinRespuesta as e:
        print(f"<- nada: {e}")
        print("   ¿Está levantado? ¿El secreto es el de ese BNG? (con otro secreto el servidor descarta en silencio)")
        return None
    print(describir(respuesta, f"<- {ms:.1f} ms  "))
    return respuesta


def cmd_auth(a, nas, secreto):
    destino = separar_destino(a.servidor, 1812)
    pedido = access_request(secreto, nas["nombre"], nas["nas_ip"], linea=a.linea, usuario=a.usuario, clave=a.clave,
                            chap=a.chap, circuito=a.circuito, firmar=not a.sin_ma, extra=dict(_atributos_extra(a.atributo)))
    _mostrar_envio(pedido, destino)
    sock = abrir_socket(destino[0])  # el mismo socket para las dos: mismo puerto de origen
    r1 = _mandar(pedido, destino, a, sock)
    if a.repetir and r1 is not None:
        print("\n== el mismo pedido otra vez, desde el mismo puerto (una retransmisión) ==")
        r2 = _mandar(pedido, destino, a, sock)
        if r2 is not None:
            igual = r1.raw_packet == r2.raw_packet
            print(f"\n¿respuesta idéntica, byte por byte? {'sí' if igual else 'NO'}")
    return 0 if r1 is not None and r1.code == packet.AccessAccept else 1


def cmd_acct(a, nas, secreto):
    destino = separar_destino(a.servidor, 1813)
    tipos = {"start": "Start", "interim": "Interim-Update", "stop": "Stop", "on": "Accounting-On", "off": "Accounting-Off"}
    pedido = accounting_request(secreto, nas["nombre"], nas["nas_ip"], tipos[a.tipo], sesion=a.sesion,
                                usuario=a.linea or a.usuario, circuito=a.linea, ip=a.ip, entrada=a.entrada,
                                salida=a.salida, duracion=a.duracion, causa=a.causa, gigawords=not a.sin_gigawords)
    _mostrar_envio(pedido, destino)
    return 0 if _mandar(pedido, destino, a) is not None else 1


def cmd_coa(a, nas, secreto, disconnect=False):
    destino = separar_destino(a.bng or nas["coa"], 3799)
    cambios = _atributos_extra(a.atributo)
    if a.perfil:
        cambios.insert(0, ("X-Perfil-Servicio", a.perfil))
    pedido = coa_request(secreto, disconnect=disconnect, nas=nas["nombre"] if a.con_nas else None, sesion=a.sesion,
                         usuario=a.usuario or a.linea, ip=a.ip, atributos=cambios, firmar=a.firmar)
    _mostrar_envio(pedido, destino)
    r = _mandar(pedido, destino, a)
    if r is None:
        return 1
    if r.code in (packet.CoANAK, packet.DisconnectNAK):
        print("   NAK: el BNG dijo que no. Mira Error-Cause.")
        return 2
    return 0


def cmd_status(a, nas, secreto):
    destino = separar_destino(a.servidor, 1812)
    pedido = status_server(secreto, nas["nombre"], contabilidad=a.contabilidad)
    _mostrar_envio(pedido, destino)
    return 0 if _mandar(pedido, destino, a) is not None else 1


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m herramientas.radclient", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    comun = argparse.ArgumentParser(add_help=False)
    comun.add_argument("--nas", default="BNG-NORTE-1", help="en nombre de qué BNG se pregunta (NAS-Identifier)")
    comun.add_argument("--secreto", help="por omisión, el de ese BNG en secretos.yaml")
    comun.add_argument("--espera", type=float, default=2.0, help="segundos antes de repetir")
    comun.add_argument("--intentos", type=int, default=3)
    comun.add_argument("-a", "--atributo", action="append", help='atributo extra, "Nombre=valor" (se puede repetir)')
    sub = p.add_subparsers(dest="comando", required=True)

    s = sub.add_parser("auth", parents=[comun], help="Access-Request")
    s.add_argument("--servidor", default="127.0.0.1:1812")
    s.add_argument("--linea", help='IPoE: "OLT-NORTE-1 xpon 0/5/3:1"')
    s.add_argument("--usuario", help="PPPoE: usuario@fibraejemplo")
    s.add_argument("--clave")
    s.add_argument("--chap", action="store_true", help="CHAP en lugar de PAP")
    s.add_argument("--circuito", help="PPPoE: la línea que informa la OLT (Agent-Circuit-Id)")
    s.add_argument("--sin-ma", action="store_true", help="sin Message-Authenticator (para ver que se descarta)")
    s.add_argument("--repetir", action="store_true", help="manda el mismo pedido dos veces")

    s = sub.add_parser("acct", parents=[comun], help="Accounting-Request")
    s.add_argument("--servidor", default="127.0.0.1:1813")
    s.add_argument("--tipo", required=True, choices=["start", "interim", "stop", "on", "off"])
    s.add_argument("--sesion", help="Acct-Session-Id")
    s.add_argument("--linea")
    s.add_argument("--usuario")
    s.add_argument("--ip")
    s.add_argument("--entrada", type=int, default=0, help="bytes totales desde la casa (subida)")
    s.add_argument("--salida", type=int, default=0, help="bytes totales hacia la casa (bajada)")
    s.add_argument("--duracion", type=int, default=0, help="Acct-Session-Time en segundos")
    s.add_argument("--causa", default=None, help="Stop: User-Request, Lost-Carrier, Admin-Reset...")
    s.add_argument("--sin-gigawords", action="store_true", help="manda solo los 32 bits bajos (se pierden las vueltas)")

    for nombre in ("coa", "disconnect"):
        s = sub.add_parser(nombre, parents=[comun], help=f"{'CoA' if nombre == 'coa' else 'Disconnect'}-Request al BNG")
        s.add_argument("--bng", help="puerto o host:puerto de CoA (por omisión, el de --nas en inventario.yaml)")
        s.add_argument("--sesion", help="Acct-Session-Id")
        s.add_argument("--usuario", help="User-Name de la sesión")
        s.add_argument("--linea", help="lo mismo que --usuario, para IPoE")
        s.add_argument("--ip", help="Framed-IP-Address de la sesión")
        s.add_argument("--perfil", help="X-Perfil-Servicio nuevo (marca X): PLAN-500, SUSPENDIDO...")
        s.add_argument("--con-nas", action="store_true", help="agrega NAS-Identifier (el BNG lo compara con su nombre)")
        s.add_argument("--firmar", action="store_true", help="agrega Message-Authenticator")

    s = sub.add_parser("status", parents=[comun], help="Status-Server")
    s.add_argument("--servidor", default="127.0.0.1:1812")
    s.add_argument("--contabilidad", action="store_true", help="al puerto de contabilidad (1813)")

    a = p.parse_args(argv)
    nas = inventario.bng(a.nas)
    secreto = a.secreto or nas["secreto"]
    if a.comando == "auth" and not (a.linea or a.usuario):
        p.error("auth necesita --linea (IPoE) o --usuario y --clave (PPPoE)")
    funciones = {"auth": cmd_auth, "acct": cmd_acct, "status": cmd_status,
                 "coa": lambda *x: cmd_coa(*x), "disconnect": lambda *x: cmd_coa(*x, disconnect=True)}
    sys.exit(funciones[a.comando](a, nas, secreto))


if __name__ == "__main__":
    main()
