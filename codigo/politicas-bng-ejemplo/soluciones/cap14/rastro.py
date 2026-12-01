"""Capítulo 14. Sigue el rastro: un cliente dice que lo cortaron sin deber nada.

Prepara el caso (si se pide con --preparar): el BSS corta a Marcos Ibáñez, el
portal de pagos lo reconecta y después alguien de soporte lo vuelve
a cortar «a mano» desde otra herramienta. Después busca en la auditoría quién
mandó cada orden, desde qué sistema, cuándo y qué cambió, junto con lo que dice
la contabilidad de sus sesiones.

Necesita el servicio de órdenes levantado para --preparar.

    python -m soluciones.cap14.rastro --preparar
    python -m soluciones.cap14.rastro --cliente 48037
"""
from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime

import httpx

from radius_servidor import base

API = "http://127.0.0.1:8000"


def preparar():
    s = uuid.uuid4().hex[:6]
    pasos = [("bss-cobranza", None, "cortar"), ("portal-pagos", None, "reconectar"),
             ("herramienta-soporte", "usuario.soporte3", "cortar")]
    with httpx.Client(base_url=API, timeout=30) as c:
        for i, (sistema, usuario, tipo) in enumerate(pasos):
            cabeceras = {"Idempotency-Key": f"rastro-{s}-{i}", "X-Sistema": sistema}
            if usuario:
                cabeceras["X-Usuario"] = usuario
            r = c.post("/ordenes", json={"orden": f"OS-RASTRO-{s}-{i}", "tipo": tipo, "cliente": 48037}, headers=cabeceras)
            print(f"  {sistema}: {tipo} -> HTTP {r.status_code} {r.json().get('detail', '')}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cliente", type=int, default=48037)
    p.add_argument("--preparar", action="store_true")
    a = p.parse_args()
    if a.preparar:
        preparar()
    con = base.conectar()
    s = base.por_cliente(con, a.cliente)
    print(f"\n{s['nombre']} (cliente {s['cliente']}), hoy: {s['estado']}, {s['plan']}\n")
    print("Auditoría (lo más reciente primero):")
    for f in con.execute("SELECT * FROM auditoria WHERE cliente = ? ORDER BY cuando DESC LIMIT 15", (a.cliente,)):
        antes = json.loads(f["antes"]) if f["antes"] and f["antes"].startswith("{") else f["antes"]
        despues = json.loads(f["despues"]) if f["despues"] and f["despues"].startswith("{") else f["despues"]
        print(f"  {datetime.fromtimestamp(f['cuando']):%Y-%m-%d %H:%M:%S}  {f['accion']:18} orden {f['orden'] or '-':22} "
              f"sistema {f['sistema']:20} usuario {f['usuario'] or '-':16} {antes} -> {despues}")
    print("\nSus sesiones (contabilidad):")
    for f in con.execute("SELECT * FROM sesiones WHERE cliente = ? ORDER BY inicio DESC LIMIT 5", (a.cliente,)):
        print(f"  {f['sesion_id']} en {f['nas']}: {f['estado']}, desde {datetime.fromtimestamp(f['inicio']):%H:%M:%S}"
              f"{', causa ' + f['causa'] if f['causa'] else ''}")
    print("\nLa pregunta para soporte: ¿por qué «herramienta-soporte» puede cortar? "
          "Las órdenes de corte deberían venir solo del BSS (y quedar con el nombre de quien las pidió).")


if __name__ == "__main__":
    main()
