"""Capítulo 11. Transacción con red de seguridad: commit confirmado, cortar la conexión y ver la vuelta atrás.

Con ncclient, paso por paso y con el XML a la vista:
1. lee del BNG cuántos pools tiene (get-config de running);
2. bloquea el candidato y le agrega un pool (edit-config con operación merge);
3. le pide al BNG que valide el candidato (validate) y aplica con
   <commit><confirmed/><confirm-timeout>60</confirm-timeout></commit>;
4. comprueba con OTRA sesión que el pool ya está en running;
5. corta la primera conexión de golpe, sin confirmar;
6. vuelve a leer: el BNG volvió solo a la configuración anterior.
Con --confirmar, en el paso 5 confirma con <commit/> y el pool queda.

Necesita BNG-NORTE-1 levantado (NETCONF en 8302).

    python -m soluciones.cap11.commit_confirmado
    python -m soluciones.cap11.commit_confirmado --confirmar
"""
from __future__ import annotations

import argparse
import time

from config_bng import modelo, netconf_cliente

POOL_XML = f"""<config xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <bng xmlns="{modelo.NS}">
    <pool>
      <nombre>ACACIAS-2-CGN</nombre>
      <tipo>cgnat</tipo>
      <prefijo>100.64.16.0/22</prefijo>
      <descripcion>Las Acacias, segunda etapa</descripcion>
    </pool>
  </bng>
</config>"""


def pools(m) -> list[str]:
    return [p["nombre"] for p in netconf_cliente.leer(m).get("pool", [])]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bng", default="BNG-NORTE-1")
    p.add_argument("--confirmar", action="store_true")
    a = p.parse_args()
    m = netconf_cliente.conectar(a.bng)
    print(f"1. pools en running: {pools(m)}")
    m.lock(target="candidate")
    m.edit_config(target="candidate", config=POOL_XML, default_operation="merge")
    print("2. edit-config (merge) en candidate:\n" + POOL_XML)
    m.validate(source="candidate")
    m.commit(confirmed=True, timeout="60")
    print("3. validate: ok; commit confirmado con 60 s de plazo")
    with netconf_cliente.conectar(a.bng) as otra:
        print(f"4. otra sesión ve en running: {pools(otra)}")
    if a.confirmar:
        m.commit()
        m.unlock(target="candidate")
        m.close_session()
        print("5. <commit/> de confirmación: el cambio queda")
    else:
        m._session.close()  # cortar el transporte: como un cable que se cae o una VPN que se corta
        print("5. corto la conexión SIN confirmar...")
        time.sleep(1.5)
    with netconf_cliente.conectar(a.bng) as otra:
        print(f"6. pools en running ahora: {pools(otra)}")


if __name__ == "__main__":
    main()
