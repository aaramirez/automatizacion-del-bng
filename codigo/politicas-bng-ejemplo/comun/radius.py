"""Lo común de RADIUS para todas las piezas: diccionario, envío con reintentos y cómo mostrar un paquete.

Los paquetes los arma y los firma la biblioteca pública `pyrad` (packet.AuthPacket,
AcctPacket y CoAPacket). Lo que está aquí es el transporte, que es UDP:
no hay conexión ni garantía de entrega, así que quien pregunta espera un rato
y, si no llega nada, REPITE exactamente los mismos bytes (mismo identificador y
mismo autenticador). Así el servidor reconoce que es una retransmisión.

Nota para Windows: el socket del cliente se liga a 127.0.0.1 de forma explícita.
Sin eso, algunas máquinas Windows se quedan esperando una respuesta que sí llegó.
"""
from __future__ import annotations

import asyncio
import socket
import sys
import time
from functools import lru_cache
from pathlib import Path

from pyrad import packet
from pyrad.dictionary import Dictionary

RAIZ = Path(__file__).resolve().parent.parent
DICCIONARIOS = RAIZ / "diccionarios"

NOMBRE_CODIGO = {
    packet.AccessRequest: "Access-Request", packet.AccessAccept: "Access-Accept",
    packet.AccessReject: "Access-Reject", packet.AccountingRequest: "Accounting-Request",
    packet.AccountingResponse: "Accounting-Response", packet.AccessChallenge: "Access-Challenge",
    packet.StatusServer: "Status-Server", packet.DisconnectRequest: "Disconnect-Request",
    packet.DisconnectACK: "Disconnect-ACK", packet.DisconnectNAK: "Disconnect-NAK",
    packet.CoARequest: "CoA-Request", packet.CoAACK: "CoA-ACK", packet.CoANAK: "CoA-NAK",
}


class SinRespuesta(Exception):
    """Se agotaron los intentos y nadie contestó (o contestó con otra firma)."""


@lru_cache
def diccionario(*extra: str) -> Dictionary:
    """El estándar más las marcas X e Y. `extra` agrega otros archivos (por ejemplo, la marca Z)."""
    archivos = [DICCIONARIOS / "dictionary", DICCIONARIOS / "dictionary.marca_x", DICCIONARIOS / "dictionary.marca_y"]
    return Dictionary(*[str(a) for a in archivos], *extra)


def _valor(v) -> str:
    if isinstance(v, bytes):
        try:
            texto = v.decode("utf-8")
            if texto.isprintable():
                return f'"{texto}"'
        except UnicodeDecodeError:
            pass
        return "0x" + v.hex()
    if isinstance(v, str):
        return f'"{v}"'
    return str(v)


def describir(p: packet.Packet, titulo: str = "") -> str:
    """El paquete como lo muestran radclient o Wireshark: el tipo y un atributo por línea."""
    lineas = [f"{titulo}{NOMBRE_CODIGO.get(p.code, p.code)} (id {p.id})"]
    for clave in p.keys():
        nombre = clave if isinstance(clave, str) else f"Atributo-{clave}"
        if nombre == "Message-Authenticator" or clave == 80:
            lineas.append("  Message-Authenticator = (firma de 16 bytes)")
            continue
        try:
            valores = p[clave]
        except Exception:  # un atributo que el diccionario no conoce
            valores = [b"?"]
        for v in valores:
            if nombre == "User-Password":
                v = "(oculta)"
                lineas.append(f"  {nombre} = {v}")
                continue
            lineas.append(f"  {nombre} = {_valor(v)}")
    return "\n".join(lineas)


def atributos(p: packet.Packet) -> dict:
    """Los atributos de un paquete como diccionario {nombre: valor} (el primero de cada uno)."""
    salida = {}
    for clave in p.keys():
        if clave in ("Message-Authenticator", 80):
            continue
        try:
            v = p[clave][0]
        except Exception:
            continue
        salida[clave if isinstance(clave, str) else f"Atributo-{clave}"] = v.decode("utf-8", "replace") if isinstance(v, bytes) else v
    return salida


def nas_identifier(datos: bytes) -> str | None:
    """Busca el NAS-Identifier (atributo 32) en los bytes, sin decodificar nada más.

    El servidor lo necesita ANTES de saber qué secreto usar: primero «¿quién eres?»,
    después «¿lo firmaste con tu secreto?».
    """
    i = 20  # después de código, identificador, largo y autenticador
    while i + 2 <= len(datos):
        tipo, largo = datos[i], datos[i + 1]
        if largo < 2:
            return None
        if tipo == 32:
            return datos[i + 2:i + largo].decode("utf-8", "replace")
        i += largo
    return None


def separar_destino(texto: str, puerto_defecto: int) -> tuple[str, int]:
    """'127.0.0.1:1812' -> ('127.0.0.1', 1812); '1812' -> ('127.0.0.1', 1812)."""
    texto = str(texto)
    if ":" in texto:
        host, puerto = texto.rsplit(":", 1)
        return host or "127.0.0.1", int(puerto)
    if texto.isdigit():
        return "127.0.0.1", int(texto)
    return texto, puerto_defecto


# ---------------------------------------------------------------- cliente síncrono
def _sin_reset_udp(s: socket.socket) -> socket.socket:
    """Windows: que un «puerto inalcanzable» (ICMP) no rompa el socket UDP.

    Si un servidor responde a un cliente que ya cerró su puerto, Windows marca el
    socket del servidor con un error y asyncio deja de leerlo: el servidor queda
    sordo. Esta opción (SIO_UDP_CONNRESET) lo evita. En Linux y macOS no existe.
    """
    if hasattr(socket, "SIO_UDP_CONNRESET"):
        s.ioctl(socket.SIO_UDP_CONNRESET, False)
    return s


def abrir_socket(host: str = "127.0.0.1", puerto: int = 0) -> socket.socket:
    """Un socket UDP ligado a 127.0.0.1 si el destino es local (ver la nota de Windows)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", puerto) if host in ("127.0.0.1", "localhost") else (host if puerto else "0.0.0.0", puerto))
    return _sin_reset_udp(s)


def enviar(pedido: packet.Packet, host: str, puerto: int, espera: float = 2.0,
           intentos: int = 3, avisar=None, sock: socket.socket | None = None) -> tuple[packet.Packet, float]:
    """Manda un pedido y espera la respuesta. Devuelve (respuesta, milisegundos).

    Si no llega nada en `espera` segundos, repite los MISMOS bytes, hasta `intentos` veces.
    `avisar(n)` se llama antes de cada retransmisión (para mostrarla en pantalla).
    Con `sock` se reutiliza un socket: así una retransmisión sale del mismo puerto de origen,
    como la de un BNG de verdad (el servidor reconoce las repetidas por origen, id y autenticador).
    """
    crudo = pedido.RequestPacket() if pedido.raw_packet is None else pedido.raw_packet
    pedido.raw_packet = crudo  # para que un segundo envío mande exactamente los mismos bytes
    propio = sock is None
    s = abrir_socket(host) if propio else sock
    try:
        s.settimeout(espera)
        inicio = time.perf_counter()
        for intento in range(1, intentos + 1):
            if intento > 1 and avisar:
                avisar(intento)
            s.sendto(crudo, (host, puerto))
            fin = time.monotonic() + espera
            while time.monotonic() < fin:
                try:
                    datos, _ = s.recvfrom(4096)
                except (socket.timeout, ConnectionResetError):
                    # En Windows, un puerto cerrado devuelve ConnectionResetError (ICMP).
                    time.sleep(0.05)
                    continue
                respuesta = pedido.CreateReply(packet=datos)
                if pedido.VerifyReply(respuesta, datos):
                    return respuesta, (time.perf_counter() - inicio) * 1000
                # Otra firma (secreto equivocado) o una respuesta vieja: se ignora.
        raise SinRespuesta(f"{host}:{puerto} no respondió después de {intentos} intentos de {espera:g} s")
    finally:
        if propio:
            s.close()


# ---------------------------------------------------------------- cliente asíncrono
class ClienteUDP(asyncio.DatagramProtocol):
    """Un cliente RADIUS con UN solo socket para todos sus pedidos, como un BNG de verdad.

    Muchos pedidos pueden estar esperando a la vez: cada respuesta se entrega al
    pedido cuyo identificador coincide y cuya firma verifica (con 256
    identificadores puede haber dos pedidos con el mismo; la firma los distingue).
    Si el socket se rompe (en Windows pasa con algunos errores ICMP), se abre otro.
    """

    def __init__(self):
        self.transporte = None
        self.pendientes: dict[int, list] = {}
        self.roto = False

    async def _abrir(self):
        if self.transporte is None or self.roto or self.transporte.is_closing():
            if self.transporte is not None:
                self.transporte.close()
            self.roto = False
            bucle = asyncio.get_running_loop()
            self.transporte, _ = await bucle.create_datagram_endpoint(lambda: self, sock=abrir_socket())

    def connection_made(self, transporte):
        self.transporte = transporte

    def datagram_received(self, datos, direccion):
        if len(datos) < 20:
            return
        for pedido, futuro in list(self.pendientes.get(datos[1], [])):
            if futuro.done():
                continue
            try:
                respuesta = pedido.CreateReply(packet=datos)
            except packet.PacketError:
                return
            if pedido.VerifyReply(respuesta, datos):
                futuro.set_result(respuesta)
                return

    def error_received(self, exc):
        self.roto = True  # el próximo envío abre un socket nuevo

    async def enviar(self, pedido: packet.Packet, host: str, puerto: int, espera: float = 2.0,
                     intentos: int = 3, avisar=None) -> tuple[packet.Packet, float]:
        await self._abrir()
        crudo = pedido.RequestPacket() if pedido.raw_packet is None else pedido.raw_packet
        pedido.raw_packet = crudo
        futuro = asyncio.get_running_loop().create_future()
        lista = self.pendientes.setdefault(pedido.id, [])
        lista.append((pedido, futuro))
        inicio = time.perf_counter()
        try:
            for intento in range(1, intentos + 1):
                if intento > 1 and avisar:
                    avisar(intento)
                if self.roto:
                    await self._abrir()
                self.transporte.sendto(crudo, (host, puerto))
                try:
                    respuesta = await asyncio.wait_for(asyncio.shield(futuro), espera)
                    return respuesta, (time.perf_counter() - inicio) * 1000
                except asyncio.TimeoutError:
                    continue
            raise SinRespuesta(f"{host}:{puerto} no respondió después de {intentos} intentos de {espera:g} s")
        finally:
            lista.remove((pedido, futuro))
            if not lista:
                self.pendientes.pop(pedido.id, None)


_clientes: dict = {}


async def enviar_async(pedido: packet.Packet, host: str, puerto: int, espera: float = 2.0,
                       intentos: int = 3, avisar=None, propio: bool = False) -> tuple[packet.Packet, float]:
    """Igual que `enviar`, sin bloquear el bucle de asyncio (lo usan el BNG y el servicio de órdenes).

    Por omisión todos los pedidos del proceso salen por un mismo socket (un ClienteUDP
    por bucle de asyncio). Con propio=True cada pedido usa su propio socket, como si
    cada uno viniera de un BNG distinto (así lo usa la prueba de carga).
    """
    if propio:
        cliente = ClienteUDP()
        try:
            return await cliente.enviar(pedido, host, puerto, espera, intentos, avisar)
        finally:
            if cliente.transporte:
                cliente.transporte.close()
    bucle = asyncio.get_running_loop()
    cliente = _clientes.get(bucle)
    if cliente is None:
        cliente = _clientes[bucle] = ClienteUDP()
    return await cliente.enviar(pedido, host, puerto, espera, intentos, avisar)


def correr(corrutina):
    """asyncio.run, pero en Windows con el bucle «selector».

    El bucle por omisión de Windows (Proactor) tiene un defecto con UDP: después de
    ciertos errores deja de leer el socket para siempre, y el servidor queda sordo
    sin avisar. El bucle selector no tiene ese problema. En Linux y macOS no cambia nada.
    """
    if sys.platform == "win32":
        if sys.version_info >= (3, 12):
            return asyncio.run(corrutina, loop_factory=asyncio.SelectorEventLoop)
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    return asyncio.run(corrutina)


# ---------------------------------------------------------------- servidor
class ServidorUDP(asyncio.DatagramProtocol):
    """Un servidor UDP mínimo: por cada datagrama llama a `atender(datos, origen)`.

    `atender` es una corrutina que devuelve los bytes de la respuesta, o None
    para no responder (un paquete con firma inválida se descarta en silencio).
    """

    def __init__(self, atender):
        self.atender = atender
        self.transporte = None

    def connection_made(self, transporte):
        self.transporte = transporte

    def datagram_received(self, datos, origen):
        asyncio.ensure_future(self._responder(datos, origen))

    async def _responder(self, datos, origen):
        try:
            respuesta = await self.atender(datos, origen)
        except Exception as e:  # un paquete raro no debe tumbar al servidor
            print(f"  [error] {type(e).__name__}: {e}")
            return
        if respuesta:
            self.transporte.sendto(respuesta, origen)

    def error_received(self, exc):
        pass


async def escuchar(atender, host: str, puerto: int):
    """Abre un puerto UDP que responde con `atender`. Devuelve el transporte (para cerrarlo)."""
    bucle = asyncio.get_running_loop()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind((host, puerto))
    transporte, _ = await bucle.create_datagram_endpoint(lambda: ServidorUDP(atender), sock=_sin_reset_udp(s))
    return transporte
