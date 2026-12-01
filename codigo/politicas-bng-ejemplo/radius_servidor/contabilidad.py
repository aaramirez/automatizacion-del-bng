"""La contabilidad (capítulo 09): guardar cada registro tal cual y reconstruir las sesiones.

Los registros llegan incompletos y desordenados: un Start que se perdió, un
Interim repetido, un Stop que nunca llega porque se cortó la luz. Por eso:

1. cada Accounting-Request se guarda TAL CUAL en `contabilidad` (no se corrige nada);
2. la tabla `sesiones` se reconstruye a partir de ellos, con cuidado:
   - un Interim de una sesión desconocida la crea («se perdió el Start»);
   - los contadores son TOTALES desde el inicio, no incrementos: se reemplazan, no se suman;
   - un contador de 32 bits da la vuelta a los 4 GiB: el BNG cuenta las vueltas en
     Acct-Input/Output-Gigawords y el total es gigawords * 2^32 + octetos;
   - Accounting-On (el BNG arrancó) cierra todas las sesiones viejas de ese BNG;
   - una sesión sin avisos desde hace más de 2,5 intervalos es una sesión fantasma;
   - un BNG que se reinicia puede volver a usar los mismos Acct-Session-Id: la sesión
     se reconoce por su identificador Y su hora de inicio (ver `_es_otra_sesion`).
"""
from __future__ import annotations

import time

from . import base

DOS_A_LA_32 = 2 ** 32
HOLGURA = 2.0  # segundos: lo que puede variar la hora de inicio calculada de una misma sesión
HOLGURA_START = 5.0  # un Start repetido (retransmisión) llega a lo sumo unos segundos después


def total(octetos, gigawords) -> int:
    """Bytes de verdad: las vueltas del contador de 32 bits más lo que marca ahora."""
    return int(gigawords or 0) * DOS_A_LA_32 + int(octetos or 0)


def _cliente_de(con, usuario):
    if not usuario:
        return None
    fila = base.por_linea(con, usuario) or base.por_usuario(con, usuario)
    return fila["cliente"] if fila else None


def _es_otra_sesion(fila, tipo: str, inicio: float) -> bool:
    """¿Este registro es de una sesión NUEVA que reusa el identificador de una vieja?

    Pasa cuando el BNG se reinicia y vuelve a numerar desde el principio (N1-000001...).
    La hora de inicio lo dice: el registro de una sesión nueva empieza después de que la
    vieja terminó; uno atrasado de la vieja (un Interim o un Stop que llega tarde)
    empieza a la misma hora que ella.
    """
    if fila["estado"] == "cerrada" and fila["causa"] == "NAS-Reboot" and tipo == "Start":
        return True  # el BNG se reinició y olvidó lo pendiente: un Start después del Accounting-On es nuevo
    if abs(inicio - fila["inicio"]) <= HOLGURA:
        return False
    if fila["estado"] in ("cerrada", "fantasma"):
        return inicio >= (fila["fin"] or fila["ultimo_aviso"]) - HOLGURA
    # Sigue «viva» (el BNG se reinició sin Accounting-On): solo un Start puede abrir otra.
    return tipo == "Start" and inicio > fila["ultimo_aviso"] + HOLGURA_START


def _archivar(con, nas: str, sesion: str, fila) -> str:
    """Le cambia el nombre a la sesión vieja (identificador@hora de inicio) para dejar libre el suyo."""
    base_nombre = f"{sesion}@{time.strftime('%Y%m%d-%H%M%S', time.localtime(fila['inicio']))}"
    nombre, n = base_nombre, 1
    while con.execute("SELECT 1 FROM sesiones WHERE nas = ? AND sesion_id = ?", (nas, nombre)).fetchone():
        n += 1
        nombre = f"{base_nombre}-{n}"
    # Si seguía «viva», nunca mandó su Stop: queda como fantasma, terminada en su último aviso.
    con.execute("UPDATE sesiones SET sesion_id = ?, "
                "fin = COALESCE(fin, ultimo_aviso), causa = COALESCE(causa, 'sin-stop'), "
                "estado = CASE WHEN estado = 'viva' THEN 'fantasma' ELSE estado END "
                "WHERE nas = ? AND sesion_id = ?", (nombre, nas, sesion))
    return nombre


def registrar(con, servidor: str, nas: str, a: dict) -> str:
    """Guarda un Accounting-Request (sus atributos ya decodificados) y actualiza `sesiones`.

    Devuelve una línea corta para el registro del servidor.
    """
    ahora = time.time()
    tipo = str(a.get("Acct-Status-Type", "?"))
    sesion = a.get("Acct-Session-Id")
    usuario = a.get("User-Name")
    entrada = total(a.get("Acct-Input-Octets"), a.get("Acct-Input-Gigawords"))
    salida = total(a.get("Acct-Output-Octets"), a.get("Acct-Output-Gigawords"))
    duracion = a.get("Acct-Session-Time")
    retraso = int(a.get("Acct-Delay-Time") or 0)  # cuánto lleva el BNG reintentando este registro
    cuando = ahora - retraso
    con.execute("BEGIN IMMEDIATE")
    try:
        con.execute(
            "INSERT INTO contabilidad (recibido, servidor, nas, tipo, sesion_id, usuario, ip, entrada_oct, entrada_gw, "
            "salida_oct, salida_gw, duracion, causa, clase) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (ahora, servidor, nas, tipo, sesion, usuario, a.get("Framed-IP-Address"), a.get("Acct-Input-Octets"),
             a.get("Acct-Input-Gigawords"), a.get("Acct-Output-Octets"), a.get("Acct-Output-Gigawords"), duracion,
             a.get("Acct-Terminate-Cause"), a.get("Class")))
        if tipo in ("Accounting-On", "Accounting-Off"):
            n = con.execute("UPDATE sesiones SET estado = 'cerrada', fin = ?, causa = 'NAS-Reboot' "
                            "WHERE nas = ? AND estado != 'cerrada'", (cuando, nas)).rowcount
            con.execute("COMMIT")
            return f"{tipo}: {nas} arrancó o se apaga; cierro sus {n} sesiones abiertas"
        if not sesion:
            con.execute("COMMIT")
            return f"{tipo} sin Acct-Session-Id: guardado, no se puede asociar a una sesión"
        fila = con.execute("SELECT * FROM sesiones WHERE nas = ? AND sesion_id = ?", (nas, sesion)).fetchone()
        inicio = cuando - int(duracion or 0)
        nota = ""
        if fila is not None and _es_otra_sesion(fila, tipo, inicio):
            viejo = _archivar(con, nas, sesion, fila)
            nota = f" (el BNG volvió a usar {sesion}: es otra sesión; la anterior queda como {viejo})"
            fila = None
        if fila is None:
            if tipo != "Start":
                nota += " (no vi el Start: la sesión se reconstruye desde este registro)"
            con.execute("INSERT INTO sesiones (nas, sesion_id, cliente, usuario, ip, inicio, ultimo_aviso, entrada, salida) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (nas, sesion, _cliente_de(con, usuario), usuario, a.get("Framed-IP-Address"), inicio, cuando,
                         entrada, salida))
        elif tipo == "Start":
            nota = " (Start repetido: ya la tenía)"
        else:
            # Totales desde el inicio: se reemplazan. Un registro viejo que llega tarde no los baja.
            con.execute("UPDATE sesiones SET entrada = MAX(entrada, ?), salida = MAX(salida, ?), "
                        "ultimo_aviso = MAX(ultimo_aviso, ?), estado = CASE WHEN estado = 'fantasma' THEN 'viva' "
                        "ELSE estado END WHERE nas = ? AND sesion_id = ?", (entrada, salida, cuando, nas, sesion))
        if tipo == "Stop":
            con.execute("UPDATE sesiones SET estado = 'cerrada', fin = ?, causa = ? WHERE nas = ? AND sesion_id = ?",
                        (cuando, str(a.get("Acct-Terminate-Cause", "")), nas, sesion))
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    gw = ""
    if a.get("Acct-Output-Gigawords") or a.get("Acct-Input-Gigawords"):
        gw = (f" [gigawords: bajada {a.get('Acct-Output-Gigawords', 0)} vueltas + {a.get('Acct-Output-Octets', 0)}"
              f" = {salida:,} bytes]")
    return f"{tipo} {sesion} {usuario}: bajada {salida / 1e9:.2f} GB, subida {entrada / 1e9:.2f} GB{gw}{nota}"


# ------------------------------------------------------------------ consultas
def vivas(con, cliente: int | None = None, nas: str | None = None) -> list:
    sql, args = "SELECT * FROM sesiones WHERE estado = 'viva'", []
    if cliente is not None:
        sql += " AND cliente = ?"
        args.append(cliente)
    if nas:
        sql += " AND nas = ?"
        args.append(nas)
    return con.execute(sql + " ORDER BY ultimo_aviso DESC", args).fetchall()


def fantasmas(con, intervalo: int = 900, factor: float = 2.5, ahora: float | None = None) -> list:
    """Sesiones «vivas» sin ningún aviso desde hace más de factor * intervalo segundos."""
    limite = (ahora or time.time()) - factor * intervalo
    return con.execute("SELECT * FROM sesiones WHERE estado = 'viva' AND ultimo_aviso < ? ORDER BY ultimo_aviso",
                       (limite,)).fetchall()


def cerrar_fantasmas(con, intervalo: int = 900, factor: float = 2.5) -> int:
    """Marca como fantasma (cerrada sin Stop) cada sesión que dejó de avisar. Devuelve cuántas."""
    filas = fantasmas(con, intervalo, factor)
    for f in filas:
        # El fin real no se sabe: la mejor estimación es el último aviso.
        con.execute("UPDATE sesiones SET estado = 'fantasma', fin = ultimo_aviso, causa = 'sin-stop' "
                    "WHERE nas = ? AND sesion_id = ?", (f["nas"], f["sesion_id"]))
    return len(filas)


def quien_tenia(con, ip: str, cuando: float) -> list:
    """¿Qué sesión tenía esta dirección a esta hora? (la pregunta de un pedido judicial)."""
    return con.execute("SELECT * FROM sesiones WHERE ip = ? AND inicio <= ? AND (fin IS NULL OR fin >= ?) "
                       "ORDER BY inicio", (ip, cuando, cuando)).fetchall()
