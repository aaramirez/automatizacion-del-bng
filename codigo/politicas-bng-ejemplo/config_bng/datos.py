"""Leer los datos de un BNG: datos/comun.yaml más datos/<BNG>.yaml, combinados.

Regla de la combinación: los bloques (diccionarios) se mezclan campo por campo
y una lista del archivo del BNG reemplaza a la de comun.yaml entera.
Después se completan los valores por omisión del modelo YANG.

La carpeta de datos es config_bng/datos, u otra con la variable ABNG_CONFIG_DATOS
o con --datos (así las soluciones trabajan sobre una copia).
"""
from __future__ import annotations

import copy
import os
from pathlib import Path

import yaml

from . import modelo

CARPETA = Path(__file__).resolve().parent / "datos"


def carpeta(otra: str | Path | None = None) -> Path:
    return Path(otra or os.environ.get("ABNG_CONFIG_DATOS") or CARPETA)


def mezclar(base: dict, encima: dict) -> dict:
    salida = copy.deepcopy(base)
    for clave, valor in encima.items():
        if isinstance(valor, dict) and isinstance(salida.get(clave), dict):
            salida[clave] = mezclar(salida[clave], valor)
        else:
            salida[clave] = copy.deepcopy(valor)
    return salida


def nombres(otra=None) -> list[str]:
    return sorted(p.stem for p in carpeta(otra).glob("BNG-*.yaml"))


def cargar(nombre_bng: str, otra=None, defectos: bool = True) -> dict:
    c = carpeta(otra)
    archivo = c / f"{nombre_bng}.yaml"
    if not archivo.exists():
        raise FileNotFoundError(f"no hay {archivo} (hay: {', '.join(nombres(otra)) or 'ninguno'})")
    comun = yaml.safe_load((c / "comun.yaml").read_text(encoding="utf-8")) if (c / "comun.yaml").exists() else {}
    propio = yaml.safe_load(archivo.read_text(encoding="utf-8")) or {}
    datos = mezclar(comun or {}, propio)
    return modelo.con_defectos(datos) if defectos else datos
