"""Cómo se arma cada pedido RADIUS, en un solo lugar.

Lo usan el BNG simulado (que pregunta por cada casa que se conecta), radclient.py
(que pregunta a mano) y cargar.py (que pregunta miles de veces). Así los tres
mandan exactamente lo mismo que mandaría un BNG de verdad.
"""
from __future__ import annotations

import hashlib
import os
import time

from pyrad import packet

from . import acacias, inventario
from .radius import diccionario

DOS_A_LA_32 = 2 ** 32
_casas_por_linea = None


def casa_de_linea(linea: str):
    """La casa de la población de ejemplo que está en esa línea (o None)."""
    global _casas_por_linea
    if _casas_por_linea is None:
        _casas_por_linea = {c.linea: c for c in acacias.todas() if c.linea}
    return _casas_por_linea.get(linea)


def nas_port_id(s_vlan: int, c_vlan: int) -> str:
    """Cómo escribe el BNG la interfaz y las dos etiquetas: «lag-1:2010.1301»."""
    return f"lag-1:{s_vlan}.{c_vlan}"


def access_request(secreto: str, nas: str, nas_ip: str, *, linea: str | None = None, usuario: str | None = None,
                   clave: str | None = None, chap: bool = False, circuito: str | None = None,
                   remoto: str | None = None, mac: str | None = None, s_vlan: int = 2010, c_vlan: int = 0,
                   firmar: bool = True, extra: dict | None = None) -> packet.AuthPacket:
    """Un Access-Request como lo arma el BNG.

    IPoE: User-Name es la línea (la cuenta es la línea) y la clave es la fija de IPoE.
    PPPoE: User-Name y clave del cliente (PAP en User-Password, o CHAP).
    """
    p = packet.AuthPacket(code=packet.AccessRequest, secret=secreto.encode(), dict=diccionario())
    if firmar:
        p.add_message_authenticator()  # Message-Authenticator primero (defensa contra Blast-RADIUS)
    casa = casa_de_linea(linea or circuito or "") if (linea or circuito) else None
    if casa:
        remoto = remoto or casa.ont_serie
        mac = mac or casa.mac
        c_vlan = c_vlan or casa.c_vlan
        s_vlan = casa.s_vlan
    p["User-Name"] = linea if linea else usuario
    if linea:
        p["User-Password"] = p.PwCrypt(clave or inventario.clave_ipoe())
    elif chap:
        identificador = os.urandom(1)
        desafio = os.urandom(16)
        p["CHAP-Challenge"] = desafio
        p["CHAP-Password"] = identificador + hashlib.md5(identificador + (clave or "").encode() + desafio).digest()
    else:
        p["User-Password"] = p.PwCrypt(clave or "")
    p["NAS-Identifier"] = nas
    p["NAS-IP-Address"] = nas_ip
    p["NAS-Port-Type"] = "Ethernet"
    p["NAS-Port-Id"] = nas_port_id(s_vlan, c_vlan or 1300)
    p["Service-Type"] = "Framed-User"
    if not linea:
        p["Framed-Protocol"] = "PPP"
    if linea or circuito:
        p["ADSL-Agent-Circuit-Id"] = linea or circuito
    if remoto:
        p["ADSL-Agent-Remote-Id"] = remoto
    if mac:
        p["Calling-Station-Id"] = mac
    for nombre, valor in (extra or {}).items():
        p.AddAttribute(nombre, valor)
    return p


def separar(bytes_totales: int) -> tuple[int, int]:
    """bytes -> (gigawords, octetos): lo que cabe en un contador de 32 bits y las vueltas que dio."""
    return bytes_totales // DOS_A_LA_32, bytes_totales % DOS_A_LA_32


def accounting_request(secreto: str, nas: str, nas_ip: str, tipo: str, *, sesion: str | None = None,
                       usuario: str | None = None, ip: str | None = None, entrada: int = 0, salida: int = 0,
                       duracion: int = 0, causa: str | None = None, clase: bytes | None = None,
                       circuito: str | None = None, retraso: int = 0, gigawords: bool = True) -> packet.AcctPacket:
    """Un Accounting-Request: Start, Interim-Update, Stop, Accounting-On o Accounting-Off.

    `entrada` y `salida` son bytes totales desde el inicio de la sesión. Si pasan de
    4 GiB se parten en Gigawords + Octets; con gigawords=False se manda solo la parte
    baja, como un BNG viejo o mal configurado: se pierden las vueltas.
    """
    p = packet.AcctPacket(code=packet.AccountingRequest, secret=secreto.encode(), dict=diccionario())
    p["Acct-Status-Type"] = tipo
    p["NAS-Identifier"] = nas
    p["NAS-IP-Address"] = nas_ip
    p["Event-Timestamp"] = int(time.time())
    if retraso:
        p["Acct-Delay-Time"] = retraso
    if tipo in ("Accounting-On", "Accounting-Off"):
        return p
    p["Acct-Session-Id"] = sesion
    if usuario:
        p["User-Name"] = usuario
    if circuito:
        p["ADSL-Agent-Circuit-Id"] = circuito
    if ip:
        p["Framed-IP-Address"] = ip
    if clase:
        p["Class"] = clase
    p["Acct-Authentic"] = "RADIUS"
    if tipo != "Start":
        gw_in, oct_in = separar(entrada)
        gw_out, oct_out = separar(salida)
        p["Acct-Session-Time"] = int(duracion)
        p["Acct-Input-Octets"] = oct_in
        p["Acct-Output-Octets"] = oct_out
        if gigawords:
            p["Acct-Input-Gigawords"] = gw_in
            p["Acct-Output-Gigawords"] = gw_out
    if tipo == "Stop":
        p["Acct-Terminate-Cause"] = causa or "User-Request"
    return p


def coa_request(secreto: str, *, disconnect: bool = False, nas: str | None = None, sesion: str | None = None,
                usuario: str | None = None, ip: str | None = None, atributos: dict | list | None = None,
                firmar: bool = False) -> packet.CoAPacket:
    """Un CoA-Request (cambiar la sesión) o un Disconnect-Request (cerrarla), RFC 5176.

    Primero lo que IDENTIFICA la sesión (Acct-Session-Id, User-Name o Framed-IP-Address);
    después lo que hay que CAMBIAR (los mismos atributos de un Access-Accept).
    """
    codigo = packet.DisconnectRequest if disconnect else packet.CoARequest
    p = packet.CoAPacket(code=codigo, secret=secreto.encode(), dict=diccionario())
    if firmar:
        p.add_message_authenticator()
    if nas:
        p["NAS-Identifier"] = nas
    if sesion:
        p["Acct-Session-Id"] = sesion
    if usuario:
        p["User-Name"] = usuario
    if ip:
        p["Framed-IP-Address"] = ip
    pares = atributos.items() if isinstance(atributos, dict) else (atributos or [])
    for nombre, valor in pares:
        p.AddAttribute(nombre, valor)
    return p


def status_server(secreto: str, nas: str, contabilidad: bool = False):
    """Status-Server (RFC 5997): «¿estás vivo?». Siempre firmado con Message-Authenticator."""
    clase = packet.AcctPacket if contabilidad else packet.AuthPacket
    p = clase(code=packet.StatusServer, secret=secreto.encode(), dict=diccionario())
    p.add_message_authenticator()
    p["NAS-Identifier"] = nas
    return p
