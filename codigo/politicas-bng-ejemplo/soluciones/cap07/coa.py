"""Capítulo 07. Mandar un CoA desde el código y decidir qué hacer con cada respuesta.

Busca la sesión viva del cliente en la tabla de sesiones (la arma la contabilidad),
arma el CoA-Request con pyrad y lo manda al BNG que la tiene. Después:

    ACK                       listo
    NAK 503 (no hay sesión)   no insistir: el cliente tomará lo nuevo al volver a entrar
    NAK 401                   el BNG no puede cambiar eso en caliente: plan B, Disconnect-Request
    NAK 407                   el valor no sirve en ese BNG: si el perfil está en su configuración
                              (según el repositorio), plan B; si no, alarma a red (un Disconnect no
                              lo arregla: la sesión nueva pediría lo mismo)
    NAK 506 o sin respuesta   reintentar con espera creciente; repetir es seguro

Necesita levantados el servidor RADIUS y BNG-NORTE-1 (secciones «Levantar las piezas» del README).

    python -m soluciones.cap07.coa --cliente 48211 --perfil PLAN-500        (Elena, de 200 a 500)
    python -m soluciones.cap07.coa --sesion N1-999999 --perfil PLAN-500     (una sesión que no existe: NAK 503)
    python -m soluciones.cap07.coa --cliente 48052 --perfil PLAN-9000       (un perfil que el BNG no tiene: NAK 407 y alarma)
    python -m soluciones.cap07.coa --cliente 48052 -a Framed-Pool=OTRO      (algo que no se cambia en caliente: NAK 401 y plan B)
    python -m bng_simulado.control ocupado 0.7, y otra vez el primero (NAK 506 o silencio: reintentos)
"""
from __future__ import annotations

import argparse
import sys
import time

from pyrad import packet

from comun import inventario
from comun.radius import SinRespuesta, diccionario, enviar
from config_bng import datos as datos_cfg
from radius_servidor import base, contabilidad


def mandar(bng: dict, codigo: int, atributos: list[tuple[str, object]], espera=1.5, intentos=2):
    pedido = packet.CoAPacket(code=codigo, secret=bng["secreto"].encode(), dict=diccionario())
    for nombre, valor in atributos:
        pedido.AddAttribute(nombre, valor)
    tipo = "CoA" if codigo == packet.CoARequest else "Disconnect"
    print(f"-> {tipo}-Request a {bng['nombre']} ({bng['host']}:{bng['coa']}): "
          + ", ".join(f"{n}={v}" for n, v in atributos))
    try:
        respuesta, ms = enviar(pedido, bng["host"], bng["coa"], espera=espera, intentos=intentos,
                               avisar=lambda n: print(f"   sin respuesta: retransmito (intento {n}, mismos bytes)"))
    except SinRespuesta:
        print("<- nada")
        return "sin-respuesta"
    if respuesta.code in (packet.CoAACK, packet.DisconnectACK):
        print(f"<- {tipo}-ACK en {ms:.1f} ms")
        return "ACK"
    causa = str(respuesta.get("Error-Cause", ["(sin Error-Cause)"])[0])
    print(f"<- {tipo}-NAK, Error-Cause = {causa}")
    return causa


def perfiles(nombre_bng: str) -> set[str]:
    """Los perfiles que ese BNG tiene configurados, según el repositorio (config_bng/datos, capítulo 10)."""
    return {p["nombre"] for p in datos_cfg.cargar(nombre_bng).get("perfil", [])}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cliente", type=int)
    p.add_argument("--sesion", help="Acct-Session-Id (si no, se busca la sesión viva del cliente)")
    p.add_argument("--bng", default="BNG-NORTE-1", help="con --sesion: a qué BNG mandar")
    p.add_argument("--perfil", help="el perfil nuevo (PLAN-500 si no se pide otra cosa con -a)")
    p.add_argument("-a", "--atributo", action="append", default=[], help='otro atributo para el CoA: "Nombre=valor"')
    p.add_argument("--reintentos", type=int, default=4)
    a = p.parse_args()
    cambios = [tuple(x.split("=", 1)) for x in a.atributo]
    if a.perfil or not cambios:
        cambios.insert(0, ("X-Perfil-Servicio", a.perfil or "PLAN-500"))

    if a.sesion:
        destinos = [(a.bng, a.sesion)]
    else:
        con = base.conectar()
        vivas = contabilidad.vivas(con, cliente=a.cliente)
        if not vivas:
            sys.exit(f"el cliente {a.cliente} no tiene sesión viva: no hay a quién mandarle el CoA "
                     "(lo nuevo lo recibirá en su próximo Access-Request)")
        destinos = [(v["nas"], v["sesion_id"]) for v in vivas]
        print(f"la tabla de sesiones dice: {', '.join(f'{s} en {n}' for n, s in destinos)}")

    for nombre_bng, sesion in destinos:
        bng = inventario.bng(nombre_bng)
        espera = 1.0
        for intento in range(1, a.reintentos + 1):
            resultado = mandar(bng, packet.CoARequest, [("Acct-Session-Id", sesion)] + cambios)
            if resultado == "ACK":
                break
            if resultado == "Session-Context-Not-Found":
                print("   la sesión ya no existe en ese BNG: no insisto (¿se desconectó? ¿está en el otro BNG?)")
                break
            perfil = dict(cambios).get("X-Perfil-Servicio")
            if resultado == "Invalid-Attribute-Value" and perfil and perfil not in perfiles(nombre_bng):
                print(f"   {perfil} no está en la configuración de {nombre_bng}: un Disconnect no lo arregla")
                print("   (la sesión nueva pediría lo mismo). ALARMA para el área de red; no desconecto")
                break
            if resultado in ("Unsupported-Attribute", "Invalid-Attribute-Value"):
                print("   el BNG no puede aplicarlo en caliente: plan B, cierro la sesión para que vuelva a entrar")
                mandar(bng, packet.DisconnectRequest, [("Acct-Session-Id", sesion)])
                break
            print(f"   reintento en {espera:g} s (un CoA repetido no hace daño: deja el mismo perfil)")
            time.sleep(espera)
            espera *= 2
        else:
            print("   se acabaron los intentos: queda para la reconciliación")


if __name__ == "__main__":
    main()
