"""El control de laboratorio del BNG simulado, desde la terminal.

    python -m bng_simulado.control estado
    python -m bng_simulado.control sesiones [--buscar "OLT-NORTE-1 xpon 0/5/3:1"]
    python -m bng_simulado.control sesion 48211                 (por id, línea, usuario, IP o cliente)
    python -m bng_simulado.control trafico N1-000001 --gb 5
    python -m bng_simulado.control interim
    python -m bng_simulado.control conectar "OLT-NORTE-1 xpon 0/5/3:1"
    python -m bng_simulado.control cerrar N1-000001 [--causa User-Request]
    python -m bng_simulado.control cortar-luz [--casas 40] [--sin-stop]
    python -m bng_simulado.control volver-luz [--dispersion 10]
    python -m bng_simulado.control reiniciar [--sin-accounting-on]
    python -m bng_simulado.control ocupado 0.3
    python -m bng_simulado.control config [--texto]
    python -m bng_simulado.control a-mano perfil/PLAN-500/bajada-kbps 450000
    python -m bng_simulado.control cortar-netconf

--bng elige el BNG (por omisión BNG-NORTE-1; su puerto de control sale de inventario.yaml).
"""
from __future__ import annotations

import argparse
import json
import sys

import httpx

from comun import inventario


def _tabla(sesiones):
    print(f"{'sesión':10} {'cliente':>7} {'nombre':22} {'usuario':28} {'IP':15} {'política':22} {'bajada GB':>9}")
    for s in sesiones:
        politica = s["politica"].get("perfil", "")
        if s["politica"].get("portal"):
            politica += " +portal"
        print(f"{s['sesion']:10} {s['cliente']:>7} {s['nombre'][:22]:22} {s['usuario'][:28]:28} {s['ip']:15} "
              f"{politica[:22]:22} {s['bajada_bytes'] / 1e9:9.2f}")
    print(f"{len(sesiones)} sesiones")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m bng_simulado.control", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bng", default="BNG-NORTE-1", help="nombre del BNG o puerto de control")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("estado")
    s = sub.add_parser("sesiones")
    s.add_argument("--buscar")
    s = sub.add_parser("sesion")
    s.add_argument("quien")
    s = sub.add_parser("trafico")
    s.add_argument("sesion")
    s.add_argument("--gb", type=float, default=5)
    sub.add_parser("interim")
    s = sub.add_parser("conectar")
    s.add_argument("cuenta")
    s = sub.add_parser("cerrar")
    s.add_argument("sesion")
    s.add_argument("--causa", default="User-Request")
    s = sub.add_parser("cortar-luz")
    s.add_argument("--casas", type=int)
    s.add_argument("--sin-stop", action="store_true", help="las sesiones desaparecen sin Accounting Stop")
    s = sub.add_parser("volver-luz")
    s.add_argument("--dispersion", type=float, default=0.0, help="reparte las reconexiones en N segundos")
    s = sub.add_parser("reiniciar")
    s.add_argument("--sin-accounting-on", action="store_true")
    s = sub.add_parser("ocupado")
    s.add_argument("probabilidad", type=float)
    s = sub.add_parser("config")
    s.add_argument("--texto", action="store_true")
    s = sub.add_parser("a-mano")
    s.add_argument("ruta")
    s.add_argument("valor", help="un número, un texto, o 'borrar'")
    sub.add_parser("cortar-netconf")
    a = p.parse_args(argv)

    puerto = int(a.bng) if a.bng.isdigit() else inventario.bng(a.bng)["control"]
    url = f"http://127.0.0.1:{puerto}"
    rutas = {
        "estado": ("get", "/estado", None), "interim": ("post", "/interim", None),
        "cortar-netconf": ("post", "/netconf/cortar", None),
    }
    try:
        with httpx.Client(base_url=url, timeout=60) as c:
            if a.comando in rutas:
                metodo, ruta, cuerpo = rutas[a.comando]
                r = c.request(metodo, ruta, json=cuerpo)
            elif a.comando in ("sesiones", "sesion"):
                buscar = a.buscar if a.comando == "sesiones" else a.quien
                r = c.get("/sesiones", params={"buscar": buscar} if buscar else None)
                if r.status_code == 200:
                    if a.comando == "sesion":
                        print(json.dumps(r.json()[0], indent=2, ensure_ascii=False))
                    else:
                        _tabla(r.json())
                    return
            elif a.comando == "trafico":
                r = c.post(f"/sesiones/{a.sesion}/trafico", json={"gb": a.gb})
            elif a.comando == "conectar":
                r = c.post("/conectar", json={"cuenta": a.cuenta})
            elif a.comando == "cerrar":
                r = c.post(f"/sesiones/{a.sesion}/cerrar", json={"causa": a.causa})
            elif a.comando == "cortar-luz":
                r = c.post("/cortar-luz", json={"casas": a.casas, "sin_stop": a.sin_stop})
            elif a.comando == "volver-luz":
                r = c.post("/volver-luz", json={"dispersion": a.dispersion})
            elif a.comando == "reiniciar":
                r = c.post("/reiniciar", json={"accounting_on": not a.sin_accounting_on})
            elif a.comando == "ocupado":
                r = c.post("/ocupado", json={"probabilidad": a.probabilidad})
            elif a.comando == "config":
                r = c.get("/config/texto" if a.texto else "/config")
                if a.texto and r.status_code == 200:
                    print(r.json()["texto"], end="")
                    return
            else:  # a-mano
                valor = None if a.valor == "borrar" else (int(a.valor) if a.valor.lstrip("-").isdigit() else a.valor)
                r = c.post("/config/a-mano", json={"ruta": a.ruta, "valor": valor})
    except httpx.ConnectError:
        sys.exit(f"no hay nadie en {url}: ¿está levantado el BNG simulado ({a.bng})?")
    if r.status_code >= 400:
        try:
            detalle = r.json().get("detail", r.text)
        except ValueError:
            detalle = r.text
        sys.exit(f"error {r.status_code}: {detalle}")
    print(json.dumps(r.json(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
