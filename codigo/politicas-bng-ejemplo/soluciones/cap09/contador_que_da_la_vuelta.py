"""Capítulo 09. El contador que da la vuelta: el consumo de un cliente de 500 Mbps con y sin gigawords.

Sin red: simula una sesión de 500 Mbps usada al 40 % durante un día, con un
aviso cada 15 minutos. El BNG solo tiene 32 bits para los octetos
(Acct-Output-Octets); cada vez que pasa de 4 GiB suma una vuelta en
Acct-Output-Gigawords. Quien guarda solo los octetos ve un contador que
«baja» y pierde casi todo.

    python -m soluciones.cap09.contador_que_da_la_vuelta
"""
from __future__ import annotations

from comun.pedidos import separar
from radius_servidor.contabilidad import total


def main():
    velocidad = 500_000_000 / 8 * 0.40  # bytes por segundo
    intervalo = 900
    print(f"{'hora':>5} {'octetos (32 bits)':>18} {'gigawords':>9} {'total bien sumado':>20} {'solo octetos':>16}")
    for aviso in range(0, 97, 8):  # cada 2 horas, para no llenar la pantalla
        segundos = aviso * intervalo
        bytes_reales = int(velocidad * segundos)
        gw, octetos = separar(bytes_reales)
        print(f"{segundos // 3600:4}h {octetos:18,} {gw:9} {total(octetos, gw):20,} {octetos:16,}")
    gw, octetos = separar(int(velocidad * 86400))
    print(f"\nAl final del día: {total(octetos, gw) / 1e9:.1f} GB de verdad; "
          f"quien ignora los gigawords anota {octetos / 1e9:.2f} GB.")


if __name__ == "__main__":
    main()
