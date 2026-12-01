"""Capítulo 14. Revisar la flota: qué BNG no exigen firma, cuáles comparten secreto y cuáles aceptan CoA de cualquiera.

Revisa dos cosas:
1. la flota de VERDAD del proyecto: inventario.yaml, secretos.yaml y config_bng/datos;
2. una flota de práctica de diez BNG (con problemas a propósito), como la del laboratorio.

Reglas que se revisan:
- exigir-message-authenticator en true (defensa contra Blast-RADIUS);
- un secreto distinto por BNG, de al menos 16 caracteres y que no sea el de ejemplo;
- CoA solo desde el servicio de órdenes: cliente-permitido no vacío y sin 0.0.0.0/0;
- (en la de verdad) ningún secreto escrito en los datos del repositorio.

    python -m soluciones.cap14.revisar_flota
"""
from __future__ import annotations

from collections import Counter

from comun import inventario
from config_bng import datos as datos_cfg
from config_bng import modelo

ORDENES = {"127.0.0.1", "10.10.20.31", "10.10.20.32"}  # desde dónde sale el servicio de órdenes (127.0.0.1 en el ejemplo)


def revisar(flota: list[dict]) -> list[str]:
    """flota: [{"nombre", "ma": bool, "secreto", "coa_desde": [..]}] -> hallazgos."""
    hallazgos = []
    repetidos = Counter(b["secreto"] for b in flota)
    for b in flota:
        if not b["ma"]:
            hallazgos.append(f"{b['nombre']}: NO exige Message-Authenticator (expuesto a Blast-RADIUS)")
        if repetidos[b["secreto"]] > 1:
            otros = [x["nombre"] for x in flota if x["secreto"] == b["secreto"] and x is not b]
            hallazgos.append(f"{b['nombre']}: comparte el secreto con {', '.join(otros)}")
        if len(b["secreto"]) < 16:
            hallazgos.append(f"{b['nombre']}: secreto de {len(b['secreto'])} caracteres (mínimo 16)")
        if not b["coa_desde"] or any(x in ("0.0.0.0/0", "any", "0.0.0.0") for x in b["coa_desde"]):
            hallazgos.append(f"{b['nombre']}: acepta CoA desde cualquier red ({b['coa_desde'] or 'sin lista'})")
        elif set(b["coa_desde"]) - ORDENES:
            hallazgos.append(f"{b['nombre']}: acepta CoA desde {sorted(set(b['coa_desde']) - ORDENES)}, que no es el servicio de órdenes")
    return hallazgos


def flota_del_proyecto() -> tuple[list[dict], list[str]]:
    flota, extra = [], []
    for nombre in datos_cfg.nombres():
        d = datos_cfg.cargar(nombre)
        flota.append({"nombre": nombre, "ma": d["radius"]["exigir-message-authenticator"],
                      "secreto": inventario.secreto_radius(nombre), "coa_desde": d["radius"]["coa"].get("cliente-permitido", [])})
        extra += [f"{nombre}: {e}" for e in modelo.buscar_secretos(d)]
    return flota, extra


def flota_de_practica() -> list[dict]:
    return [
        {"nombre": "BNG-CENTRO-1", "ma": True, "secreto": "k8#Qw2!vLm9@zR4t", "coa_desde": ["10.10.20.31"]},
        {"nombre": "BNG-CENTRO-2", "ma": True, "secreto": "k8#Qw2!vLm9@zR4t", "coa_desde": ["10.10.20.31"]},
        {"nombre": "BNG-NORTE-1", "ma": True, "secreto": "Hn5$eP0r!Tq7^wXc", "coa_desde": ["10.10.20.31"]},
        {"nombre": "BNG-NORTE-2", "ma": False, "secreto": "Lz3&uY8m@Rb1!sKd", "coa_desde": ["10.10.20.31"]},
        {"nombre": "BNG-SUR-1", "ma": True, "secreto": "fibra123", "coa_desde": ["10.10.20.31"]},
        {"nombre": "BNG-SUR-2", "ma": True, "secreto": "Vq9!aN2#Wc6$eJ0p", "coa_desde": ["0.0.0.0/0"]},
        {"nombre": "BNG-ESTE-1", "ma": False, "secreto": "Gt4@kM7!pZ1&xB8r", "coa_desde": []},
        {"nombre": "BNG-OESTE-1", "ma": True, "secreto": "Ds6^hU3!nF9@qL2w", "coa_desde": ["10.10.20.31", "10.10.9.99"]},
        {"nombre": "BNG-PUERTO-1", "ma": True, "secreto": "Ry2#tE5!jW8$cV1n", "coa_desde": ["10.10.20.31"]},
        {"nombre": "BNG-LAGO-1", "ma": True, "secreto": "Ox7!bI4@mS0^gA3y", "coa_desde": ["10.10.20.31"]},
    ]


def main():
    flota, extra = flota_del_proyecto()
    print("== La flota del proyecto (inventario.yaml, secretos.yaml y config_bng/datos) ==")
    for h in revisar(flota) + extra:
        print(f"  {h}")
    print("  (los secretos de ejemplo son cortos a propósito: en producción salen de una bóveda y son largos)\n")
    print("== La flota de práctica: diez BNG ==")
    hallazgos = revisar(flota_de_practica())
    for h in hallazgos:
        print(f"  {h}")
    sanos = [b["nombre"] for b in flota_de_practica() if not any(h.startswith(b["nombre"] + ":") for h in hallazgos)]
    print(f"  sin hallazgos: {', '.join(sanos)}")


if __name__ == "__main__":
    main()
