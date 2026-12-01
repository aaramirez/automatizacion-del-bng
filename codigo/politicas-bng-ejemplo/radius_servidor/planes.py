"""La capa de traducción: un plan abstracto -> los atributos que entiende cada marca de BNG (capítulo 04).

El resto del código habla de planes («PLAN-500», «suspendido con portal»).
Solo este archivo sabe que la marca X quiere el NOMBRE del perfil en un VSA
y que la marca Y quiere las VELOCIDADES en kbps y un filtro para el portal.
Agregar una marca es agregar una función y una entrada en TRADUCTORES
(la solución del capítulo 04 agrega la marca Z).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PlanAbstracto:
    """Lo que el negocio quiere para una sesión, sin ninguna marca."""

    nombre: str  # el nombre de la política: PLAN-200, PLAN-500, SUSPENDIDO
    bajada_kbps: int
    subida_kbps: int
    portal: str | None = None  # si hay portal cautivo, a dónde se redirige
    cuota_octetos: int | None = None  # prepago: tope de consumo (no todas las marcas lo soportan)


class MarcaDesconocida(KeyError):
    pass


def _marca_x(plan: PlanAbstracto) -> list[tuple[str, object]]:
    """Marca X: el perfil por nombre (ya existe en el BNG) y el portal en su propio VSA."""
    atributos = [("X-Perfil-Servicio", plan.nombre)]
    if plan.portal:
        atributos.append(("X-Redireccion-Portal", plan.portal))
    if plan.cuota_octetos:
        atributos.append(("X-Tope-Sesion-Octetos", plan.cuota_octetos))
    return atributos


def _marca_y(plan: PlanAbstracto) -> list[tuple[str, object]]:
    """Marca Y: velocidades escritas en kbps; el portal es un filtro del BNG más una URL."""
    atributos = [
        ("Y-Tasa-Bajada-Kbps", plan.bajada_kbps),
        ("Y-Tasa-Subida-Kbps", plan.subida_kbps),
        ("Y-Nombre-Servicio", plan.nombre),
    ]
    if plan.portal:
        atributos.append(("Y-Filtro-Entrada", "SOLO-PORTAL"))
        atributos.append(("Y-URL-Redireccion", plan.portal))
    # La marca Y no tiene tope por octetos: el prepago se resuelve con Session-Timeout.
    return atributos


TRADUCTORES = {"X": _marca_x, "Y": _marca_y}


def traducir(plan: PlanAbstracto, marca: str) -> list[tuple[str, object]]:
    """Los atributos de fabricante para este plan en esta marca."""
    try:
        return TRADUCTORES[marca.upper()](plan)
    except KeyError:
        raise MarcaDesconocida(f"no hay traducción para la marca {marca!r} (hay: {', '.join(TRADUCTORES)})") from None


def plan_de(nombre: str, filas_planes) -> PlanAbstracto:
    """Arma el plan abstracto desde la tabla `planes` de la base."""
    f = filas_planes[nombre]
    return PlanAbstracto(f["nombre"], f["bajada_kbps"], f["subida_kbps"], f["portal"])


PORTAL_ACTIVACION = "http://activar.fibraejemplo.example/"


def plan_para_suscriptor(s, filas_planes) -> PlanAbstracto:
    """El plan abstracto que le toca a un suscriptor según su ESTADO (capítulo 05).

    suspendido -> SUSPENDIDO con el portal de pago; en-portal -> SUSPENDIDO con el
    portal de activación; activo y en-prueba -> su plan. Lo usan el servidor RADIUS
    (para el Access-Accept) y el servicio de órdenes (para el CoA): los dos dicen lo mismo.
    """
    if s["estado"] == "suspendido":
        return plan_de("SUSPENDIDO", filas_planes)
    if s["estado"] == "en-portal":
        p = plan_de("SUSPENDIDO", filas_planes)
        return PlanAbstracto(p.nombre, p.bajada_kbps, p.subida_kbps, PORTAL_ACTIVACION)
    return plan_de(s["plan"], filas_planes)


if __name__ == "__main__":
    # python -m radius_servidor.planes : la tabla de traducción completa
    ejemplos = [
        PlanAbstracto("PLAN-200", 200_000, 100_000),
        PlanAbstracto("PLAN-500", 500_000, 250_000),
        PlanAbstracto("SUSPENDIDO", 1_000, 1_000, portal="http://pagos.fibraejemplo.example/portal"),
    ]
    for plan in ejemplos:
        print(plan.nombre)
        for marca in TRADUCTORES:
            print(f"  marca {marca}: " + ", ".join(f"{a} = {v}" for a, v in traducir(plan, marca)))
