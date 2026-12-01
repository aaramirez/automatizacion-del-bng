"""La máquina de estados del servicio de un cliente (capítulo 05).

Cinco estados y transiciones explícitas: cualquier otro cambio es un error.
Cada estado tiene UNA sola respuesta de RADIUS:

    activo      Access-Accept con su plan
    suspendido  Access-Accept con la política SUSPENDIDO y el portal de pago (no se rechaza:
                sin sesión no podría llegar a pagar)
    en-portal   Access-Accept con SUSPENDIDO y el portal de activación (instalado, todavía sin activar)
    en-prueba   Access-Accept con su plan y Session-Timeout hasta que vence la prueba
                (es la misma idea del prepago: la sesión vence sola)
    baja        Access-Reject

Pruébala: python -m radius_servidor estado --cliente 48037 --evento pago
"""
from __future__ import annotations

ESTADOS = ("activo", "suspendido", "en-portal", "en-prueba", "baja")
EVENTOS = ("pago", "mora", "activar", "prueba", "fin-prueba", "baja")

# (estado actual, evento) -> estado nuevo
TRANSICIONES = {
    ("activo", "mora"): "suspendido",
    ("activo", "pago"): "activo",  # pagar estando al día no cambia nada
    ("suspendido", "pago"): "activo",
    ("suspendido", "mora"): "suspendido",
    ("en-portal", "activar"): "activo",
    ("en-portal", "prueba"): "en-prueba",
    ("en-prueba", "pago"): "activo",
    ("en-prueba", "activar"): "activo",
    ("en-prueba", "fin-prueba"): "en-portal",
}
for _estado in ("activo", "suspendido", "en-portal", "en-prueba"):
    TRANSICIONES[(_estado, "baja")] = "baja"

RESPUESTA = {
    "activo": "Access-Accept con su plan",
    "suspendido": "Access-Accept con SUSPENDIDO (1 Mbps) y el portal de pago",
    "en-portal": "Access-Accept con SUSPENDIDO (1 Mbps) y el portal de activación",
    "en-prueba": "Access-Accept con su plan y Session-Timeout hasta el fin de la prueba",
    "baja": "Access-Reject",
}


class TransicionInvalida(ValueError):
    pass


def siguiente(estado: str, evento: str) -> str:
    if estado not in ESTADOS:
        raise TransicionInvalida(f"estado desconocido: {estado}")
    if evento not in EVENTOS:
        raise TransicionInvalida(f"evento desconocido: {evento} (los válidos: {', '.join(EVENTOS)})")
    try:
        return TRANSICIONES[(estado, evento)]
    except KeyError:
        raise TransicionInvalida(f"desde «{estado}» no se puede «{evento}»") from None


def acepta(estado: str) -> bool:
    """¿RADIUS deja entrar a un cliente en este estado?"""
    return estado != "baja"
