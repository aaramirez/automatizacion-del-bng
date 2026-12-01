"""Capítulo 16. El tablero de un día: los números del propio software, minuto a minuto.

Lee los registros estructurados del servidor RADIUS (registros/radius-1.jsonl,
una línea JSON por pedido) y, si está levantado, las métricas del servicio de
órdenes. Muestra por minuto: autenticaciones, rechazos por motivo, latencia p95,
contabilidad y descartes; y marca el minuto en que algo empezó a fallar.

    python -m soluciones.cap16.tablero [--registro registros/radius-1.jsonl] [--minutos 30]
    python -m soluciones.cap16.tablero --cliente 48211      (seguir a un cliente: cada pedido suyo)

Para que haya algo que ver, provoca problemas mientras corre el BNG simulado:
    python -m bng_simulado.control reiniciar --sin-accounting-on
    python -m herramientas.cargar --rps 100,400 --desconocidas 0.2
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import httpx


def leer(ruta: Path) -> list[dict]:
    if not ruta.exists():
        raise SystemExit(f"no existe {ruta}: el servidor RADIUS lo escribe en la carpeta donde se levantó")
    eventos, rotas = [], 0
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        try:
            eventos.append(json.loads(linea))
        except json.JSONDecodeError:
            rotas += 1  # una línea a medio escribir (o dos procesos escribiendo el mismo archivo)
    if rotas:
        print(f"(se saltaron {rotas} líneas que no son JSON válido)")
    return eventos


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--registro", default="registros/radius-1.jsonl")
    p.add_argument("--minutos", type=int, default=30)
    p.add_argument("--cliente", type=int)
    a = p.parse_args()
    eventos = leer(Path(a.registro))
    if a.cliente:
        for e in eventos:
            if e.get("cliente") == a.cliente:
                print(f"{datetime.fromtimestamp(e['ts']):%H:%M:%S} {e['nas']} {e['tipo']} {e.get('resultado', '')} "
                      f"{e.get('plan', '')} {e.get('estado', '')} {e.get('motivo', '')} {e.get('ms', '')} ms")
        return
    por_minuto: dict[str, dict] = defaultdict(lambda: {"auth": 0, "reject": Counter(), "ms": [], "acct": 0, "descartes": 0})
    for e in eventos:
        m = datetime.fromtimestamp(e["ts"]).strftime("%H:%M")
        fila = por_minuto[m]
        if e["tipo"] == "auth":
            fila["auth"] += 1
            fila["ms"].append(e.get("ms", 0))
            if e.get("resultado") == "reject":
                fila["reject"][e.get("motivo", "?")] += 1
        elif e["tipo"] == "acct":
            fila["acct"] += 1
        elif e["tipo"] == "descartado":
            fila["descartes"] += 1
    print(f"{'minuto':6} {'auth':>6} {'rechazos':>8} {'p95 ms':>7} {'acct':>6} {'desc.':>5}  motivos de rechazo")
    base_p95 = None
    for minuto in sorted(por_minuto)[-a.minutos:]:
        f = por_minuto[minuto]
        orden = sorted(f["ms"])
        p95 = orden[int(0.95 * len(orden))] if orden else 0
        rechazos = sum(f["reject"].values())
        alerta = ""
        if base_p95 is None and orden:
            base_p95 = max(p95, 1)
        elif orden and (p95 > 10 * base_p95 or (f["auth"] and rechazos / f["auth"] > 0.1) or f["descartes"]):
            alerta = "  <-- algo cambió aquí"
        motivos = ", ".join(f"{k} ({v})" for k, v in f["reject"].most_common(3))
        print(f"{minuto:6} {f['auth']:6} {rechazos:8} {p95:7.1f} {f['acct']:6} {f['descartes']:5}  {motivos}{alerta}")
    try:
        m = httpx.get("http://127.0.0.1:8000/metricas", timeout=3).json()
        print(f"\nservicio de órdenes: órdenes {m['ordenes_por_estado']}, cola {m['cola_por_estado']}, "
              f"sesiones vivas por BNG {m['sesiones_vivas_por_bng']}")
    except httpx.HTTPError:
        print("\n(el servicio de órdenes no está levantado: sin sus métricas)")


if __name__ == "__main__":
    main()
