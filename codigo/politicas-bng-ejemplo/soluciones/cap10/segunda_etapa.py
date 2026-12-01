"""Capítulo 10. Las dos prácticas de plantillas, sin tocar tus archivos (trabaja sobre una copia de los datos).

1. Renderiza y mira el diff: un pool nuevo para la segunda etapa de Las Acacias,
   100.64.16.0/22, en BNG-NORTE-1 Y en BNG-NORTE-2 (el espejo tiene que tener los mismos pools).
2. Una plantilla, dos marcas: el perfil de 500 Mbps pasa a 600 Mbps en comun.yaml
   y se mira la configuración resultante en BNG-NORTE-1 (marca X) y BNG-SUR-1 (marca Y).
Y, de yapa, el error típico: un pool que se pisa con otro, que la validación frena.

    python -m soluciones.cap10.segunda_etapa

Para hacerlo a mano: edita config_bng/datos/BNG-NORTE-1.yaml y corre
    python -m config_bng diff --bng BNG-NORTE-1                                        (contra el BNG simulado)
    python -m config_bng diff --bng BNG-NORTE-1 --contra config_bng/salida/BNG-NORTE-1.cfg   (contra el último render)
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

import yaml

from config_bng import datos as datos_cfg
from config_bng import modelo, render


def editar(carpeta: Path, archivo: str, cambio) -> None:
    ruta = carpeta / archivo
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    cambio(datos)
    ruta.write_text(yaml.safe_dump(datos, allow_unicode=True, sort_keys=False), encoding="utf-8")


def mostrar_diff(nombre: str, antes_carpeta: Path, despues_carpeta: Path) -> None:
    antes = render.render(datos_cfg.cargar(nombre, antes_carpeta))
    nuevo = datos_cfg.cargar(nombre, despues_carpeta)
    errores = modelo.validar(nuevo)
    if errores:
        print(f"{nombre}: NO pasa la validación:\n  " + "\n  ".join(str(e) for e in errores))
        return
    print(render.diff(antes, render.render(nuevo), f"{nombre} (antes)", f"{nombre} (después)") or f"{nombre}: sin cambios")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        original = Path(tmp) / "original"
        copia = Path(tmp) / "copia"
        shutil.copytree(datos_cfg.carpeta(), original)
        # Si ya agregaste el pool a mano (la práctica lo pide), la solución parte de los datos sin él.
        for bng in ("BNG-NORTE-1", "BNG-NORTE-2"):
            datos = yaml.safe_load((original / f"{bng}.yaml").read_text(encoding="utf-8"))
            if any(p["nombre"] == "ACACIAS-2-CGN" for p in datos.get("pool", [])):
                print(f"(ACACIAS-2-CGN ya está en tu {bng}.yaml: la solución parte de los datos sin ese pool)")
                editar(original, f"{bng}.yaml",
                       lambda d: d.__setitem__("pool", [p for p in d["pool"] if p["nombre"] != "ACACIAS-2-CGN"]))
        shutil.copytree(original, copia)

        print("=== 1. Pool de la segunda etapa en los dos BNG del espejo ===")
        pool = {"nombre": "ACACIAS-2-CGN", "tipo": "cgnat", "prefijo": "100.64.16.0/22",
                "descripcion": "Las Acacias, segunda etapa"}
        for bng in ("BNG-NORTE-1", "BNG-NORTE-2"):
            editar(copia, f"{bng}.yaml", lambda d: d["pool"].insert(1, dict(pool)))
            mostrar_diff(bng, original, copia)

        print("=== 2. PLAN-500 pasa a 600 Mbps: un dato, dos marcas ===")
        shutil.rmtree(copia)
        shutil.copytree(original, copia)

        def a_600(d):
            for p in d["perfil"]:
                if p["nombre"] == "PLAN-500":
                    p["bajada-kbps"] = 600_000
        editar(copia, "comun.yaml", a_600)
        for bng in ("BNG-NORTE-1", "BNG-SUR-1"):
            mostrar_diff(bng, original, copia)

        print("=== 3. El error típico: un pool que se pisa con el de Las Acacias ===")
        shutil.rmtree(copia)
        shutil.copytree(original, copia)
        editar(copia, "BNG-NORTE-1.yaml",
               lambda d: d["pool"].append({"nombre": "ACACIAS-MAL", "tipo": "cgnat", "prefijo": "100.64.14.0/23"}))
        mostrar_diff("BNG-NORTE-1", original, copia)


if __name__ == "__main__":
    main()
