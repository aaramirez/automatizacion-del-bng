"""La base de suscriptores en SQLite: identidad, plan, estado e IP fija.

Es una COPIA operativa: el dueño del estado de la cuenta es el BSS y el del
inventario, el OSS (capítulo 02). Por eso se tiene que poder borrar y
reconstruir desde cero: `python -m radius_servidor init --borrar`.

Tablas:
- planes             el plan como grupo: velocidades y portal (como radgroupreply en FreeRADIUS)
- atributos_plan     atributos extra comunes a todos los clientes de un plan
- suscriptores       una fila por cliente: identidad (línea o usuario y clave), plan, estado, IP fija
- atributos_cliente  las excepciones de un cliente (como radreply en FreeRADIUS)
- contabilidad       cada Accounting-Request tal cual llegó (capítulo 09)
- sesiones           la tabla de sesiones vivas, reconstruida desde la contabilidad
- ordenes, cola, auditoria   las usa el servicio de órdenes (capítulos 08 y 14)

La base es un archivo `suscriptores.db` en la carpeta donde corres el comando;
otra ruta con la variable de entorno ABNG_DB.
"""
from __future__ import annotations

import ipaddress
import os
import re
import sqlite3
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from comun import acacias

from .estados import ESTADOS

ESQUEMA = """
CREATE TABLE IF NOT EXISTS planes (
    nombre       TEXT PRIMARY KEY,          -- PLAN-200: el nombre de la política en el BNG
    comercial    TEXT NOT NULL,             -- «Hogar 200»
    bajada_kbps  INTEGER NOT NULL CHECK (bajada_kbps > 0),
    subida_kbps  INTEGER NOT NULL CHECK (subida_kbps > 0),
    portal       TEXT                       -- solo SUSPENDIDO: a dónde se redirige
);
CREATE TABLE IF NOT EXISTS atributos_plan (
    plan      TEXT NOT NULL REFERENCES planes(nombre),
    atributo  TEXT NOT NULL,
    valor     TEXT NOT NULL,
    PRIMARY KEY (plan, atributo)
);
CREATE TABLE IF NOT EXISTS suscriptores (
    cliente     INTEGER PRIMARY KEY,         -- el número de cliente del BSS
    nombre      TEXT NOT NULL,
    casa        TEXT NOT NULL,
    barrio      TEXT NOT NULL,
    acceso      TEXT NOT NULL CHECK (acceso IN ('ipoe', 'pppoe')),
    linea       TEXT UNIQUE,                 -- IPoE: la cuenta es la línea (Agent-Circuit-Id)
    usuario     TEXT UNIQUE,                 -- PPPoE: usuario@fibraejemplo
    clave       TEXT,                        -- PPPoE (en claro: CHAP la necesita así; ver capítulo 14)
    ont_serie   TEXT,
    plan        TEXT NOT NULL REFERENCES planes(nombre),
    estado      TEXT NOT NULL,
    ip_fija     TEXT,                        -- dato del cliente, no del pool
    prefijo_v6  TEXT,                        -- el /56 delegado, también del cliente
    voz         INTEGER NOT NULL DEFAULT 0,
    fin_prueba  REAL,                        -- en-prueba: hasta cuándo (segundos Unix)
    bng         TEXT NOT NULL,               -- el BNG que lo atiende normalmente
    actualizado REAL NOT NULL,
    CHECK (linea IS NOT NULL OR usuario IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS atributos_cliente (
    cliente   INTEGER NOT NULL REFERENCES suscriptores(cliente),
    atributo  TEXT NOT NULL,
    valor     TEXT NOT NULL,
    PRIMARY KEY (cliente, atributo)
);
CREATE TABLE IF NOT EXISTS contabilidad (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    recibido    REAL NOT NULL,
    servidor    TEXT,
    nas         TEXT NOT NULL,
    tipo        TEXT NOT NULL,               -- Start, Interim-Update, Stop, Accounting-On, Accounting-Off
    sesion_id   TEXT,
    usuario     TEXT,
    ip          TEXT,
    entrada_oct INTEGER, entrada_gw INTEGER, -- Acct-Input-Octets y -Gigawords (desde la casa)
    salida_oct  INTEGER, salida_gw INTEGER,  -- Acct-Output-Octets y -Gigawords (hacia la casa)
    duracion    INTEGER,
    causa       TEXT,
    clase       TEXT
);
CREATE INDEX IF NOT EXISTS contabilidad_sesion ON contabilidad (nas, sesion_id);
CREATE TABLE IF NOT EXISTS sesiones (
    nas          TEXT NOT NULL,
    sesion_id    TEXT NOT NULL,
    cliente      INTEGER,
    usuario      TEXT,
    ip           TEXT,
    inicio       REAL,
    ultimo_aviso REAL,
    entrada      INTEGER DEFAULT 0,          -- bytes ya sumados con gigawords
    salida       INTEGER DEFAULT 0,
    estado       TEXT NOT NULL DEFAULT 'viva',  -- viva, cerrada, fantasma
    fin          REAL,
    causa        TEXT,
    PRIMARY KEY (nas, sesion_id)
);
CREATE INDEX IF NOT EXISTS sesiones_cliente ON sesiones (cliente, estado);
CREATE TABLE IF NOT EXISTS ordenes (
    clave        TEXT PRIMARY KEY,           -- el Idempotency-Key
    orden        TEXT NOT NULL,              -- OS-80455
    tipo         TEXT NOT NULL,
    cliente      INTEGER NOT NULL,
    cuerpo       TEXT NOT NULL,              -- el pedido tal como llegó (JSON)
    respuesta    TEXT,                       -- lo que se respondió (se repite igual)
    estado       TEXT NOT NULL,              -- recibida, encolada, aplicada, sin-sesion, fallida
    detalle      TEXT,
    creada       REAL NOT NULL,
    actualizada  REAL NOT NULL,
    emitida      REAL                        -- cuándo la emitió el BSS (para descartar órdenes atrasadas)
);
CREATE TABLE IF NOT EXISTS cola (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    clave       TEXT NOT NULL,               -- la orden que lo creó
    cliente     INTEGER NOT NULL,
    accion      TEXT NOT NULL,               -- coa o disconnect
    estado      TEXT NOT NULL DEFAULT 'pendiente',  -- pendiente, en_proceso, hecho, muerto
    intentos    INTEGER NOT NULL DEFAULT 0,
    proximo     REAL NOT NULL,
    resultado   TEXT,
    creado      REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS auditoria (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    cuando    REAL NOT NULL,
    sistema   TEXT NOT NULL,                 -- quién llamó: bss, portal-pagos, soporte, reconciliacion...
    usuario   TEXT,                          -- la persona, si la hay
    orden     TEXT,
    cliente   INTEGER,
    accion    TEXT NOT NULL,
    antes     TEXT,
    despues   TEXT
);
"""

PLANES = [
    # nombre, comercial, bajada, subida (kbps), portal
    ("PLAN-200", "Hogar 200", 200_000, 100_000, None),
    ("PLAN-500", "Hogar 500", 500_000, 250_000, None),
    ("PLAN-1000", "Hogar 1000", 1_000_000, 500_000, None),
    ("SUSPENDIDO", "Suspendido (portal de pago)", 1_000, 1_000, "http://pagos.fibraejemplo.example/portal"),
]

LINEA = re.compile(r"^OLT-[A-Z]+-\d+ xpon \d+/\d+/\d+:\d+$")
USUARIO = re.compile(r"^[a-z0-9._-]+@fibraejemplo$")
RED_IP_FIJAS = ipaddress.ip_network("198.51.100.0/25")


def ruta_por_omision() -> Path:
    return Path(os.environ.get("ABNG_DB", "suscriptores.db"))


def conectar(ruta: str | Path | None = None) -> sqlite3.Connection:
    con = sqlite3.connect(str(ruta or ruta_por_omision()), timeout=10, check_same_thread=False,
                          isolation_level=None)  # autocommit; las transacciones se abren a mano
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")  # lectores y un escritor a la vez (RADIUS y órdenes)
    con.execute("PRAGMA synchronous=NORMAL")  # con WAL es seguro y cada escritura tarda mucho menos
    con.execute("PRAGMA foreign_keys=ON")
    return con


# ------------------------------------------------------------------ el modelo
class DatoInvalido(ValueError):
    pass


@dataclass
class Suscriptor:
    """Un suscriptor como objeto de Python, con sus reglas. Lo que no cumple no entra a la base."""

    cliente: int
    nombre: str
    casa: str
    barrio: str
    acceso: str
    plan: str
    estado: str
    bng: str
    linea: str | None = None
    usuario: str | None = None
    clave: str | None = None
    ont_serie: str | None = None
    ip_fija: str | None = None
    prefijo_v6: str | None = None
    voz: int = 0
    fin_prueba: float | None = None

    def validar(self, planes_validos) -> "Suscriptor":
        if self.acceso not in ("ipoe", "pppoe"):
            raise DatoInvalido(f"acceso {self.acceso!r}: debe ser ipoe o pppoe")
        if self.acceso == "ipoe" and not (self.linea and LINEA.match(self.linea)):
            raise DatoInvalido(f"cliente {self.cliente}: en IPoE la cuenta es la línea («OLT-NORTE-1 xpon 0/5/3:1»)")
        if self.acceso == "pppoe" and not (self.usuario and USUARIO.match(self.usuario) and self.clave):
            raise DatoInvalido(f"cliente {self.cliente}: en PPPoE hacen falta usuario@fibraejemplo y clave")
        if self.linea and not LINEA.match(self.linea):
            raise DatoInvalido(f"línea {self.linea!r}: no tiene la forma «OLT-NORTE-1 xpon 0/5/3:1»")
        if self.plan not in planes_validos or self.plan == "SUSPENDIDO":
            raise DatoInvalido(f"plan {self.plan!r}: debe ser uno de {', '.join(p for p in planes_validos if p != 'SUSPENDIDO')}")
        if self.estado not in ESTADOS:
            raise DatoInvalido(f"estado {self.estado!r}: debe ser uno de {', '.join(ESTADOS)}")
        if self.estado == "en-prueba" and not self.fin_prueba:
            raise DatoInvalido("en-prueba necesita fin_prueba")
        if self.ip_fija and ipaddress.ip_address(self.ip_fija) not in RED_IP_FIJAS:
            raise DatoInvalido(f"ip_fija {self.ip_fija}: las IP fijas salen de {RED_IP_FIJAS}")
        if self.prefijo_v6:
            ipaddress.ip_network(self.prefijo_v6)  # lanza ValueError si no es un prefijo
        return self


def _insertar(con, s: Suscriptor) -> None:
    datos = asdict(s)
    datos["actualizado"] = time.time()
    columnas = ", ".join(datos)
    con.execute(f"INSERT INTO suscriptores ({columnas}) VALUES ({', '.join('?' * len(datos))})", list(datos.values()))


def crear(ruta: str | Path | None = None, borrar: bool = False) -> sqlite3.Connection:
    """Crea la base con los planes y la población de ejemplo (Las Acacias, PPPoE y Los Pinos)."""
    ruta = Path(ruta or ruta_por_omision())
    if borrar:
        try:
            for sufijo in ("", "-wal", "-shm"):
                Path(str(ruta) + sufijo).unlink(missing_ok=True)
        except PermissionError:
            # Windows no deja borrar un archivo abierto (¿sigue levantado el servicio de órdenes?):
            # se vacía por dentro, tabla por tabla.
            con = conectar(ruta)
            con.execute("PRAGMA foreign_keys=OFF")
            tablas = [f[0] for f in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' "
                                                "AND name NOT LIKE 'sqlite_%'")]
            for tabla in tablas:
                con.execute(f'DROP TABLE "{tabla}"')
            if con.execute("SELECT 1 FROM sqlite_master WHERE name = 'sqlite_sequence'").fetchone():
                con.execute("DELETE FROM sqlite_sequence")
            con.close()
    con = conectar(ruta)
    con.executescript(ESQUEMA)
    if con.execute("SELECT COUNT(*) FROM suscriptores").fetchone()[0]:
        return con  # ya estaba cargada
    con.execute("BEGIN")
    con.executemany("INSERT INTO planes VALUES (?, ?, ?, ?, ?)", PLANES)
    # Un atributo común a todo un plan: el grupo de CGNAT de los planes residenciales.
    for plan in ("PLAN-200", "PLAN-500", "PLAN-1000"):
        con.execute("INSERT INTO atributos_plan VALUES (?, 'X-Grupo-NAT', 'CGNAT-RESIDENCIAL')", (plan,))
    validos = [p[0] for p in PLANES]
    for c in acacias.todas():
        _insertar(con, Suscriptor(
            cliente=c.cliente, nombre=c.nombre, casa=c.casa, barrio=c.barrio, acceso=c.acceso, plan=c.plan,
            estado=c.estado, bng=c.bng, linea=c.linea, usuario=c.usuario, clave=c.clave, ont_serie=c.ont_serie,
            ip_fija=c.ip_fija, prefijo_v6=c.prefijo_v6, voz=int(c.voz),
        ).validar(validos))
    # Una excepción de ejemplo: el colegio no tiene CGNAT (tiene otro grupo).
    colegio = con.execute("SELECT cliente FROM suscriptores WHERE nombre LIKE 'Colegio%'").fetchone()
    if colegio:
        con.execute("INSERT INTO atributos_cliente VALUES (?, 'X-Grupo-NAT', 'SIN-CGNAT')", (colegio[0],))
    con.execute("COMMIT")
    return con


# ------------------------------------------------------------------ consultas
def planes(con) -> dict[str, sqlite3.Row]:
    return {r["nombre"]: r for r in con.execute("SELECT * FROM planes")}


def por_linea(con, linea: str):
    return con.execute("SELECT * FROM suscriptores WHERE linea = ?", (linea,)).fetchone()


def por_usuario(con, usuario: str):
    return con.execute("SELECT * FROM suscriptores WHERE usuario = ?", (usuario,)).fetchone()


def por_cliente(con, cliente: int):
    return con.execute("SELECT * FROM suscriptores WHERE cliente = ?", (cliente,)).fetchone()


def buscar(con, texto: str):
    """Busca por número de cliente, línea, usuario PPPoE o número de casa."""
    texto = str(texto).strip()
    if texto.isdigit() and (fila := por_cliente(con, int(texto))):
        return fila
    return (por_linea(con, texto) or por_usuario(con, texto)
            or con.execute("SELECT * FROM suscriptores WHERE casa = ? OR nombre = ?", (texto, texto)).fetchone())


def excepciones(con, cliente: int, plan: str) -> dict[str, str]:
    """Atributos extra: primero los del plan (grupo) y encima los del cliente (excepción)."""
    extra = {r["atributo"]: r["valor"] for r in con.execute("SELECT * FROM atributos_plan WHERE plan = ?", (plan,))}
    extra.update({r["atributo"]: r["valor"] for r in con.execute("SELECT * FROM atributos_cliente WHERE cliente = ?", (cliente,))})
    return extra


def actualizar(con, cliente: int, **campos) -> None:
    campos["actualizado"] = time.time()
    asignaciones = ", ".join(f"{k} = ?" for k in campos)
    con.execute(f"UPDATE suscriptores SET {asignaciones} WHERE cliente = ?", [*campos.values(), cliente])


def auditar(con, sistema: str, accion: str, cliente=None, orden=None, usuario=None, antes=None, despues=None) -> None:
    con.execute("INSERT INTO auditoria (cuando, sistema, usuario, orden, cliente, accion, antes, despues) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (time.time(), sistema, usuario, orden, cliente, accion, antes, despues))
