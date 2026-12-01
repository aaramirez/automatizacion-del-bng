"""Mandar un CoA o un Disconnect a la sesión de un cliente y entender la respuesta (capítulo 07).

Un CoA no se da por hecho hasta que llega el ACK. Las respuestas posibles y qué
hace el servicio con cada una:

    CoA-ACK                       hecho
    NAK 503 Session-Context-Not-Found   la sesión ya no existe: no hay nada que cambiar
                                  (el cliente tomará el estado nuevo al volver a conectarse)
    NAK 401 Unsupported-Attribute el BNG no sabe cambiar eso en caliente: plan B, Disconnect
    NAK 407 Invalid-Attribute-Value     el valor no sirve en ese BNG: si el perfil está en la configuración
                                  del BNG (según el repositorio), plan B; si no, un Disconnect no lo
                                  arregla (la sesión nueva pediría lo mismo): alarma para el área de red
    NAK 506 Resources-Unavailable el BNG está ocupado: reintentar más tarde
    sin respuesta                 reintentar más tarde (repetir un CoA no hace daño:
                                  poner PLAN-500 dos veces deja PLAN-500)
"""
from __future__ import annotations

from dataclasses import dataclass

from pyrad import packet

from comun import inventario
from comun.pedidos import coa_request
from comun.radius import SinRespuesta, enviar_async

from config_bng import datos as datos_cfg
from radius_servidor.planes import PlanAbstracto, traducir

REINTENTAR = {"Resources-Unavailable", "sin-respuesta"}
PLAN_B = {"Unsupported-Attribute", "Invalid-Attribute-Value"}


@dataclass
class Resultado:
    ok: bool
    causa: str  # "ACK", "sin-respuesta" o el nombre del Error-Cause
    ms: float = 0.0

    @property
    def reintentar(self) -> bool:
        return self.causa in REINTENTAR

    @property
    def sesion_no_existe(self) -> bool:
        return self.causa == "Session-Context-Not-Found"

    @property
    def plan_b(self) -> bool:
        return self.causa in PLAN_B


def perfil_en_configuracion(nas: str, perfil: str) -> bool:
    """¿Ese perfil está en la configuración del BNG, según el repositorio (config_bng/datos, capítulo 10)?"""
    try:
        datos = datos_cfg.cargar(nas)
    except FileNotFoundError:
        return True  # un BNG que el repositorio no conoce: no se sabe, se prueba el plan B
    return perfil in {p["nombre"] for p in datos.get("perfil", [])}


async def _mandar(pedido, bng: dict, espera: float, intentos: int) -> Resultado:
    try:
        respuesta, ms = await enviar_async(pedido, bng["host"], bng["coa"], espera=espera, intentos=intentos)
    except SinRespuesta:
        return Resultado(False, "sin-respuesta")
    if respuesta.code in (packet.CoAACK, packet.DisconnectACK):
        return Resultado(True, "ACK", ms)
    causa = respuesta.get("Error-Cause", ["sin Error-Cause"])[0]
    return Resultado(False, str(causa), ms)


async def cambiar(nas: str, sesion_id: str, plan: PlanAbstracto, espera: float = 1.5, intentos: int = 2) -> Resultado:
    """CoA-Request: la sesión `sesion_id` de `nas` pasa a `plan` (traducido a la marca de ese BNG)."""
    bng = inventario.bng(nas)
    pedido = coa_request(bng["secreto"], sesion=sesion_id, atributos=traducir(plan, bng["marca"]))
    return await _mandar(pedido, bng, espera, intentos)


async def desconectar(nas: str, sesion_id: str, espera: float = 1.5, intentos: int = 2) -> Resultado:
    """Disconnect-Request: cierra la sesión; el cliente vuelve a entrar y RADIUS le da lo nuevo."""
    bng = inventario.bng(nas)
    pedido = coa_request(bng["secreto"], disconnect=True, sesion=sesion_id)
    return await _mandar(pedido, bng, espera, intentos)
