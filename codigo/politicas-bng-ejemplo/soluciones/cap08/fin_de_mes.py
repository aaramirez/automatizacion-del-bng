"""Capítulo 08. Fin de mes en Las Acacias: cortar a 40 casas con CoA que fallan al azar, y reconciliar.

Necesita levantados: el servidor RADIUS, BNG-NORTE-1 y el servicio de órdenes
(uvicorn servicio_ordenes.api:app --port 8000). Para que termine rápido, levanta
el servicio con una espera base corta:  ABNG_ESPERA_BASE=0.5  (ver README).

1. pone a BNG-NORTE-1 «ocupado»: falla el 60 % de los CoA (NAK 506 o silencio);
2. manda 40 órdenes de corte (cada una con su Idempotency-Key);
3. espera a que la cola termine: unas quedan aplicadas y otras «muertas»;
4. libera al BNG y reconcilia: la reconciliación encuentra las casas que quedaron
   navegando con su plan y encola el CoA que faltaba;
5. vuelve a reconciliar: cero diferencias.
Al final reconecta a las 40 (para dejar todo como estaba).

    python -m soluciones.cap08.fin_de_mes [--casas 40] [--falla 0.6]
"""
from __future__ import annotations

import argparse
import time
import uuid

import httpx

from comun import inventario
from radius_servidor import base

API = "http://127.0.0.1:8000"


def esperar_cola(c: httpx.Client, limite=120):
    for _ in range(limite):
        cola = c.get("/metricas").json()["cola_por_estado"]
        if not cola.get("pendiente") and not cola.get("en_proceso"):
            return cola
        time.sleep(1)
    return cola


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--casas", type=int, default=40)
    p.add_argument("--falla", type=float, default=0.6)
    a = p.parse_args()
    control = f"http://127.0.0.1:{inventario.bng('BNG-NORTE-1')['control']}"
    con = base.conectar()
    morosos = [f["cliente"] for f in con.execute(
        "SELECT cliente FROM suscriptores WHERE barrio = 'Las Acacias' AND estado = 'activo' "
        "AND cliente NOT IN (48211, 48214) ORDER BY cliente LIMIT ?", (a.casas,))]
    lote = uuid.uuid4().hex[:6]
    with httpx.Client(base_url=API, timeout=30) as c:
        httpx.post(f"{control}/ocupado", json={"probabilidad": a.falla})
        print(f"BNG-NORTE-1 ocupado: falla el {a.falla:.0%} de los CoA")
        for cliente in morosos:
            r = c.post("/ordenes", json={"orden": f"CORTE-{lote}-{cliente}", "tipo": "cortar", "cliente": cliente},
                       headers={"Idempotency-Key": f"corte-{lote}-{cliente}", "X-Sistema": "bss-cobranza"})
            r.raise_for_status()
        print(f"{len(morosos)} órdenes de corte encoladas; esperando a la cola...")
        cola = esperar_cola(c)
        estados = {}
        for cliente in morosos:
            o = c.get("/ordenes", params={"cliente": cliente, "limite": 1}).json()[0]
            estados[o["estado"]] = estados.get(o["estado"], 0) + 1
        print(f"resultado de las órdenes: {estados}  (cola: {cola})")

        httpx.post(f"{control}/ocupado", json={"probabilidad": 0})
        informe = c.post("/reconciliar").json()
        mal = [d for d in informe["diferencias"] if d["tipo"] == "politica"]
        print(f"reconciliación: {len(mal)} sesiones con la política equivocada, por ejemplo:")
        for d in mal[:5]:
            print(f"  {d['sesion']} cliente {d['cliente']}: {d['detalle']}")
        c.post("/reconciliar", params={"corregir": True})
        esperar_cola(c)
        informe = c.post("/reconciliar").json()
        print(f"después de corregir: {len([d for d in informe['diferencias'] if d['tipo'] == 'politica'])} diferencias")

        for cliente in morosos:  # dejar todo como estaba
            c.post("/ordenes", json={"orden": f"PAGO-{lote}-{cliente}", "tipo": "reconectar", "cliente": cliente},
                   headers={"Idempotency-Key": f"pago-{lote}-{cliente}", "X-Sistema": "bss-cobranza"})
        esperar_cola(c)
        print("las 40 casas reconectadas otra vez")


if __name__ == "__main__":
    main()
