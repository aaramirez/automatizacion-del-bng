"""Capítulo 12. La tubería de despliegue: de los datos a los BNG, por etapas, y dónde se detiene cada error.

Etapas (cada una puede frenar el despliegue):
  1. validar   los datos de TODOS los BNG contra el modelo YANG y las reglas extra (pools, perfiles, secretos)
  2. probar    las plantillas: cada render tiene los perfiles que RADIUS nombra y ningún secreto
  3. deriva    ¿alguien cambió algo a mano en los BNG? si sí, se frena: primero hay que decidir qué hacer
  4. respaldo  aplicar en BNG-NORTE-2 con commit confirmado, verificar y confirmar
  5. principal aplicar en BNG-NORTE-1 igual, verificando sesiones antes y después

Trabaja sobre una copia de los datos. Con --error se mete un error a propósito:
    python -m soluciones.cap12.tuberia                  (sin errores: llega hasta el final)
    python -m soluciones.cap12.tuberia --error pool     (un pool que se pisa con otro: frena en «validar»)
    python -m soluciones.cap12.tuberia --error perfil   (falta SUSPENDIDO: frena en «validar»)
    python -m soluciones.cap12.tuberia --error secreto  (un secreto en el YAML: frena en «validar»)
    python -m soluciones.cap12.tuberia --error rango    (velocidad fuera de rango: frena en «validar»)
    python -m bng_simulado.control a-mano perfil/PLAN-500/bajada-kbps 450000
    python -m soluciones.cap12.tuberia                  (deriva en BNG-NORTE-1: frena en «deriva»)
    python -m soluciones.cap12.tuberia --forzar         (pisa la deriva con lo del repositorio)

Necesita BNG-NORTE-1 y BNG-NORTE-2 levantados para las etapas 3 a 5 (--hasta probar para no tocarlos).
"""
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import httpx
import yaml

from comun import inventario
from config_bng import datos as datos_cfg
from config_bng import modelo, netconf_cliente, render
from config_bng.__main__ import _diferencias

ORDEN = ["BNG-NORTE-2", "BNG-NORTE-1"]  # primero el respaldo, después el principal


def frenar(etapa: str, motivos: list[str]) -> None:
    print(f"\nALTO: la tubería se detiene en «{etapa}»:")
    for m in motivos:
        print(f"   {m}")
    sys.exit(1)


def meter_error(carpeta: Path, cual: str) -> None:
    ruta = carpeta / "BNG-NORTE-1.yaml"
    d = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    comun_ruta = carpeta / "comun.yaml"
    comun = yaml.safe_load(comun_ruta.read_text(encoding="utf-8"))
    if cual == "pool":
        d["pool"].append({"nombre": "ACACIAS-MAL", "tipo": "cgnat", "prefijo": "100.64.14.0/23"})
    elif cual == "perfil":
        comun["perfil"] = [p for p in comun["perfil"] if p["nombre"] != "SUSPENDIDO"]
    elif cual == "secreto":
        d.setdefault("radius", {})["secreto"] = "secreto-norte-1"
    elif cual == "rango":
        comun["perfil"][1]["bajada-kbps"] = 50_000_000
    ruta.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False), encoding="utf-8")
    comun_ruta.write_text(yaml.safe_dump(comun, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"(error metido a propósito: {cual})")


def sesiones(nombre: str) -> int:
    bng = inventario.bng(nombre)
    return httpx.get(f"http://{bng['host']}:{bng['control']}/estado", timeout=10).json()["sesiones"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--error", choices=["pool", "perfil", "secreto", "rango"])
    p.add_argument("--hasta", choices=["validar", "probar", "deriva", "respaldo", "principal"], default="principal")
    p.add_argument("--forzar", action="store_true", help="aplica aunque haya deriva")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp) / "datos"
        shutil.copytree(datos_cfg.carpeta(), carpeta)
        if a.error:
            meter_error(carpeta, a.error)

        print("1. validar")
        datos = {n: datos_cfg.cargar(n, carpeta) for n in datos_cfg.nombres(carpeta)}
        errores = [f"{n}: {e}" for n, d in datos.items() for e in modelo.validar(d) + modelo.buscar_secretos(d)]
        if errores:
            frenar("validar", errores)
        print(f"   {len(datos)} BNG válidos")
        if a.hasta == "validar":
            return

        print("2. probar las plantillas")
        problemas = []
        for n, d in datos.items():
            texto = render.render(d)
            for perfil in modelo.PERFILES_OBLIGATORIOS:
                if perfil not in texto:
                    problemas.append(f"{n}: el texto generado no tiene {perfil}")
            if inventario.secreto_radius(n) in texto:
                problemas.append(f"{n}: ¡el secreto RADIUS aparece en el texto generado!")
        if problemas:
            frenar("probar", problemas)
        print("   plantillas bien")
        if a.hasta == "probar":
            return

        print("3. deriva")
        derivas = []
        for n in ORDEN:
            with netconf_cliente.conectar(n) as m:
                vivo = modelo.con_defectos(netconf_cliente.leer(m))
            derivas += [f"{n}: {x}" for x in _diferencias(datos_cfg.cargar(n), vivo)]  # repositorio actual vs BNG
        if derivas and not a.forzar:
            frenar("deriva", derivas + ["decide: ¿se incorpora al repositorio o se pisa? (--forzar para pisarla)"])
        print(f"   {'sin deriva' if not derivas else f'{len(derivas)} diferencias, se pisan (--forzar)'}")
        if a.hasta == "deriva":
            return

        for etapa, n in zip(("respaldo", "principal"), ORDEN):
            print(f"{4 if etapa == 'respaldo' else 5}. {etapa}: {n}")
            antes = sesiones(n)
            with netconf_cliente.conectar(n) as m:
                cambios = render.diff(render.render(netconf_cliente.leer(m)), render.render(datos[n]))
                if not cambios:
                    print("   nada que cambiar")
                    continue
                netconf_cliente.aplicar(m, datos[n], confirmar_en=60, confirmar=False, avisar=lambda t: print(f" {t}"))
                despues = sesiones(n)
                print(f"   sesiones antes {antes}, después {despues}")
                if despues < antes * 0.95:
                    print("   ALTO: se cayeron sesiones: NO confirmo; el BNG vuelve atrás solo en 60 s")
                    sys.exit(1)
                m.commit()
                print("   confirmado")
            if etapa == a.hasta:
                return
        print("\nLISTO: desplegado en los dos BNG")


if __name__ == "__main__":
    main()
