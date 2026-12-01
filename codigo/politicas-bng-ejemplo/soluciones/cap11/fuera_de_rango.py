"""Capítulo 11. Validar contra el modelo: un perfil de velocidad con un valor fuera de rango.

Dos lugares donde se puede detectar, y conviene hacerlo en los dos:
1. ANTES de tocar el equipo, con el modelo YANG del repositorio (config_bng/modelo.py);
2. en el equipo, que valida con su propio modelo y responde rpc-error sin aplicar nada.
Aquí se salta a propósito el paso 1 para ver el 2.

Necesita BNG-NORTE-1 levantado (NETCONF en 8302).

    python -m soluciones.cap11.fuera_de_rango [--kbps 50000000]
"""
from __future__ import annotations

import argparse

from ncclient.operations import RPCError

from config_bng import datos as datos_cfg
from config_bng import modelo, netconf_cliente


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--bng", default="BNG-NORTE-1")
    p.add_argument("--kbps", type=int, default=50_000_000, help="la bajada de PLAN-500 (el modelo admite 64..10000000)")
    a = p.parse_args()
    d = datos_cfg.cargar(a.bng)
    for perfil in d["perfil"]:
        if perfil["nombre"] == "PLAN-500":
            perfil["bajada-kbps"] = a.kbps
    print("1. el modelo del repositorio, antes de tocar nada:")
    errores = modelo.validar(d)
    for e in errores:
        print(f"   {e}")
    if not errores:
        print("   válido")
    print("2. lo mando igual al BNG, para ver qué dice él:")
    with netconf_cliente.conectar(a.bng) as m:
        try:
            m.edit_config(target="candidate", config=netconf_cliente.config_xml(d), default_operation="replace")
            m.validate(source="candidate")
            print("   el BNG lo aceptó en el candidato (no se confirmó: discard-changes)")
            m.discard_changes()
        except RPCError as e:
            print(f"   rpc-error: {netconf_cliente.explicar_error(e)}")
        actual = next(p for p in netconf_cliente.leer(m)["perfil"] if p["nombre"] == "PLAN-500")
        print(f"3. running sigue con PLAN-500 a {actual['bajada-kbps']} kbps: no se aplicó nada")


if __name__ == "__main__":
    main()
