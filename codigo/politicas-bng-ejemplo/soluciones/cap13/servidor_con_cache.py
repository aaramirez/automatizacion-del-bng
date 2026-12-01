"""Capítulo 13. Proteger la base cuando vuelve la luz: caché de suscriptores y límite de tasa.

Es el mismo servidor del proyecto con dos cambios:
1. CACHÉ: la búsqueda de un suscriptor se guarda 60 s. En una tormenta, la misma casa
   reintenta varias veces y la base contesta una sola.
2. LÍMITE DE TASA (cubeta de fichas): más de --limite pedidos por segundo se descartan
   sin contestar. El BNG reintentará; mejor eso que tumbar la base y que no entre nadie.

Para comparar, levanta el servidor normal con una base lenta y mide; después este:
    python -m radius_servidor --demora-base 0.005                       (5 ms por consulta)
    python -m herramientas.cargar --rps 100,200,400 --duracion 5
    (Ctrl+C en el servidor y)
    python -m soluciones.cap13.servidor_con_cache --demora-base 0.005 --limite 300
    python -m herramientas.cargar --rps 100,200,400 --duracion 5
"""
from __future__ import annotations

import argparse
import time

from comun.radius import correr
from radius_servidor import base
from radius_servidor.servidor import ServidorRadius


class ServidorConCache(ServidorRadius):
    def __init__(self, *args, limite: float = 0, ttl: float = 60, **kw):
        super().__init__(*args, **kw)
        self.cache: dict[str, tuple[float, object]] = {}
        self.ttl = ttl
        self.limite = limite
        self.fichas = limite
        self.ultima = time.monotonic()
        self.aciertos = self.fallos = self.limitados = 0

    def buscar_suscriptor(self, usuario, circuito):
        guardado = self.cache.get(usuario)
        if guardado and time.monotonic() - guardado[0] < self.ttl:
            self.aciertos += 1
            return guardado[1]
        self.fallos += 1
        fila = super().buscar_suscriptor(usuario, circuito)  # aquí está la demora de la base
        self.cache[usuario] = (time.monotonic(), fila)
        return fila

    async def atender_auth(self, datos, origen):
        if self.limite:
            ahora = time.monotonic()
            self.fichas = min(self.limite, self.fichas + (ahora - self.ultima) * self.limite)
            self.ultima = ahora
            if self.fichas < 1:
                self.limitados += 1
                return None  # sin ficha: no se contesta (el BNG reintentará más tarde)
            self.fichas -= 1
        return await super().atender_auth(datos, origen)


async def principal(a):
    s = ServidorConCache(nombre="radius-cache", demora_base=a.demora_base, limite=a.limite, silencio=True)
    await s.levantar("127.0.0.1", a.auth, a.acct)
    print(f"radius-cache con caché (60 s) y límite de {a.limite or 'sin límite'} pedidos/s; base con {a.demora_base * 1000:g} ms "
          "por consulta. Cada 5 s, las cuentas:", flush=True)
    import asyncio
    while True:
        await asyncio.sleep(5)
        print(f"  accept {s.contadores['accept']}  reject {s.contadores['reject']}  caché: {s.aciertos} aciertos, "
              f"{s.fallos} consultas a la base  limitados (sin respuesta): {s.limitados}", flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--auth", type=int, default=1812)
    p.add_argument("--acct", type=int, default=1813)
    p.add_argument("--demora-base", type=float, default=0.005)
    p.add_argument("--limite", type=float, default=0, help="pedidos por segundo (0 = sin límite)")
    a = p.parse_args()
    if not base.ruta_por_omision().exists():
        raise SystemExit("no hay suscriptores.db: corre primero  python -m radius_servidor init")
    try:
        correr(principal(a))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
