"""Cómo se comporta cada marca de BNG simulado: qué atributos entiende y cómo identifica una sesión.

Esto es el «equipo», no el servidor: el servidor RADIUS tiene su propia tabla de
traducción (radius_servidor/planes.py). Las pruebas de contrato (tests/) comparan
las dos: todo lo que el servidor manda a una marca tiene que estar aquí.

Las marcas X e Y son inventadas: no imitan a ningún fabricante.
"""
from __future__ import annotations

# Atributos estándar que cualquier marca acepta en un Access-Accept.
ESTANDAR_ACCEPT = {
    "Framed-IP-Address", "Framed-Pool", "Delegated-IPv6-Prefix", "Framed-IPv6-Pool", "Framed-IPv6-Prefix",
    "Session-Timeout", "Idle-Timeout", "Acct-Interim-Interval", "Class", "Reply-Message", "Message-Authenticator",
}

MARCAS = {
    "X": {
        # Lo que entiende en un Access-Accept, además de lo estándar.
        "accept": {"X-Perfil-Servicio", "X-Redireccion-Portal", "X-Grupo-NAT", "X-Tope-Sesion-Octetos"},
        # Con qué se puede identificar la sesión en un CoA o Disconnect.
        "identifica": ["Acct-Session-Id", "User-Name", "Framed-IP-Address"],
        # Qué se puede cambiar en caliente con un CoA.
        "coa_cambia": {"X-Perfil-Servicio", "X-Redireccion-Portal", "Session-Timeout", "Acct-Interim-Interval"},
    },
    "Y": {
        "accept": {"Y-Tasa-Bajada-Kbps", "Y-Tasa-Subida-Kbps", "Y-Filtro-Entrada", "Y-URL-Redireccion", "Y-Nombre-Servicio"},
        # La marca Y solo acepta el identificador de sesión: es más estricta.
        "identifica": ["Acct-Session-Id"],
        "coa_cambia": {"Y-Tasa-Bajada-Kbps", "Y-Tasa-Subida-Kbps", "Y-Filtro-Entrada", "Y-URL-Redireccion",
                       "Y-Nombre-Servicio", "Session-Timeout"},
    },
}

IDENTIFICADORES = {"Acct-Session-Id", "User-Name", "Framed-IP-Address", "NAS-Identifier", "NAS-IP-Address",
                   "Message-Authenticator", "Event-Timestamp", "NAS-Port-Id", "Calling-Station-Id"}


def acepta_en_accept(marca: str) -> set[str]:
    return ESTANDAR_ACCEPT | MARCAS[marca]["accept"]


def politica(marca: str, atributos: dict) -> dict:
    """Lee la política de la sesión desde los atributos (de un Access-Accept o de un CoA)."""
    if marca == "X":
        return {k: v for k, v in {
            "perfil": atributos.get("X-Perfil-Servicio"),
            "portal": atributos.get("X-Redireccion-Portal"),
            "grupo_nat": atributos.get("X-Grupo-NAT"),
        }.items() if v is not None}
    return {k: v for k, v in {
        "perfil": atributos.get("Y-Nombre-Servicio"),
        "bajada_kbps": atributos.get("Y-Tasa-Bajada-Kbps"),
        "subida_kbps": atributos.get("Y-Tasa-Subida-Kbps"),
        "portal": atributos.get("Y-URL-Redireccion") if atributos.get("Y-Filtro-Entrada") else None,
        "filtro": atributos.get("Y-Filtro-Entrada"),
    }.items() if v is not None}
