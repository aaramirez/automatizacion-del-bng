"""Capítulo 08. «Pagó dos veces»: la misma reconexión llega dos veces y después un corte atrasado.

Necesita el servicio de órdenes levantado (uvicorn servicio_ordenes.api:app --port 8000).
Usa a Marcos Ibáñez (casa 37, cliente 48037), que empieza suspendido.

1. El portal de pagos manda la reconexión de Marcos con su Idempotency-Key.
2. El portal no recibió la respuesta (se cortó la red) y la manda OTRA VEZ, con la misma clave:
   el servicio responde lo mismo, con el encabezado Idempotent-Replayed, y no hace nada nuevo.
3. Llega tarde una orden de corte emitida ANTES del pago (un lote de cobranza atrasado):
   el servicio la rechaza con 409 porque ya se aplicó una orden más nueva de ese cliente.
4. Sin Idempotency-Key, la API ni siquiera acepta la orden (400).

    python -m soluciones.cap08.pago_doble
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import httpx

API = "http://127.0.0.1:8000"


def main():
    sufijo = uuid.uuid4().hex[:6]
    ahora = datetime.now().replace(microsecond=0)
    with httpx.Client(base_url=API, timeout=30) as c:
        estado = c.get("/clientes/48037").json()["ficha"]["estado"]
        if estado != "suspendido":  # para que la práctica se pueda repetir
            c.post("/ordenes", json={"orden": f"PREP-{sufijo}", "tipo": "cortar", "cliente": 48037,
                                     "emitida": (ahora - timedelta(seconds=1)).isoformat()},
                   headers={"Idempotency-Key": f"prep-{sufijo}"})
        pago = {"orden": f"PAGO-{sufijo}", "tipo": "reconectar", "cliente": 48037, "emitida": ahora.isoformat()}
        cabeceras = {"Idempotency-Key": f"pago-marcos-{sufijo}", "X-Sistema": "portal-pagos"}
        for vez in (1, 2):
            r = c.post("/ordenes", json=pago, headers=cabeceras)
            print(f"reconexión, vez {vez}: HTTP {r.status_code}, Idempotent-Replayed={r.headers.get('Idempotent-Replayed', 'no')}, "
                  f"{r.json()['antes']['estado']} -> {r.json()['despues']['estado']}")
        trabajos = [t for t in c.get("/cola").json() if t["clave"] == cabeceras["Idempotency-Key"]]
        print(f"trabajos en la cola para esa clave: {len(trabajos)} (uno solo)")

        atrasada = {"orden": f"CORTE-VIEJO-{sufijo}", "tipo": "cortar", "cliente": 48037,
                    "emitida": (ahora - timedelta(hours=2)).isoformat()}
        r = c.post("/ordenes", json=atrasada, headers={"Idempotency-Key": f"corte-viejo-{sufijo}", "X-Sistema": "bss-cobranza"})
        print(f"corte atrasado: HTTP {r.status_code}: {r.json().get('detail', r.json())}")

        r = c.post("/ordenes", json={"orden": "SIN-CLAVE", "tipo": "cortar", "cliente": 48037})
        print(f"orden sin Idempotency-Key: HTTP {r.status_code}: {r.json()['detail']}")
        print(f"Marcos queda: {c.get('/clientes/48037').json()['ficha']['estado']}")


if __name__ == "__main__":
    main()
