"""De los datos al texto de cada equipo: una plantilla Jinja2 por marca (capítulo 10).

La plantilla no decide nada: recibe los datos ya validados y los escribe en la
sintaxis de su marca. Si cambian los datos, cambia el texto; si cambia la
marca, cambia la plantilla y los datos quedan iguales.
"""
from __future__ import annotations

import difflib
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

CARPETA = Path(__file__).resolve().parent / "plantillas"


def _megas(kbps) -> str:
    kbps = int(kbps)
    return f"{kbps // 1000}m" if kbps % 1000 == 0 else f"{kbps}k"


def entorno(carpeta: str | Path | None = None) -> Environment:
    e = Environment(loader=FileSystemLoader(str(carpeta or CARPETA)), undefined=StrictUndefined,
                    keep_trailing_newline=True)
    e.filters["megas"] = _megas
    return e


def render(datos: dict, carpeta=None) -> str:
    """El texto de configuración del BNG, en la sintaxis de su marca."""
    plantilla = entorno(carpeta).get_template(f"marca_{datos['marca'].lower()}.j2")
    texto = plantilla.render(bng=datos)
    return "\n".join(linea.rstrip() for linea in texto.strip().splitlines()) + "\n"


def diff(antes: str, despues: str, nombre_antes: str = "en el equipo", nombre_despues: str = "en el repositorio") -> str:
    """Las líneas que cambian, como `git diff` (vacío si son iguales)."""
    return "".join(difflib.unified_diff(antes.splitlines(keepends=True), despues.splitlines(keepends=True),
                                        fromfile=nombre_antes, tofile=nombre_despues))
