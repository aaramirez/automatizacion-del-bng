"""La población de ejemplo: las casas de Las Acacias (y unas pocas de otros barrios).

Las Acacias tiene 512 casas en 32 manzanas; el primer año unas 200 tienen servicio.
Las casas, sus posiciones en la OLT y sus números de serie salen con la MISMA
semilla y el MISMO algoritmo que la OLT simulada del curso «Gestores de OLT»
(olt_simulada/acacias.py): la casa que allá está en 0/5/2/7 está aquí en la
línea «OLT-NORTE-1 xpon 0/5/2:7». No cambies el orden de las llamadas a `rng`.

En IPoE (todo Las Acacias) la cuenta RADIUS es la línea: el identificador de
circuito que agrega la OLT, «OLT-NORTE-1 xpon <marco>/<ranura>/<puerto>:<ont>».

Además hay:
- unas cuentas PPPoE de los barrios antiguos de la central Norte (usuario y clave);
- unas casas de Los Pinos (central Sur), que entran por BNG-SUR-1, de la marca Y.

Este módulo no toca ninguna base: lo usan `python -m radius_servidor init`
(para cargar la base) y el BNG simulado (para saber qué casas «existen»).
"""
from __future__ import annotations

import ipaddress
import random
from dataclasses import dataclass, field

CASAS_LAS_ACACIAS = 512
POOL_ACACIAS = ipaddress.ip_network("100.64.12.0/22")  # pool ACACIAS-CGN de BNG-NORTE-1
POOL_PINOS = ipaddress.ip_network("100.66.8.0/22")  # pool PINOS-CGN de BNG-SUR-1 (bloque 100.66.0.0/16)
IP_FIJAS = ipaddress.ip_network("198.51.100.0/25")  # IP fijas (pool FIJAS-NORTE)
S_VLAN_ACACIAS = 2010  # «todo Las Acacias»; la C-VLAN es 1300 + número de ONT

# Plan de la OLT (curso Gestores de OLT) -> política del BNG y si lleva voz.
PLAN_DE_PERFIL = {
    "hogar-200": ("PLAN-200", False),
    "hogar-500": ("PLAN-500", False),
    "hogar-500-voz": ("PLAN-500", True),
    "hogar-1000": ("PLAN-1000", False),
}


@dataclass
class Casa:
    """Una casa con servicio, tal como la ve la red."""

    cliente: int  # número de cliente (en el BSS)
    nombre: str  # titular (solo los personajes tienen nombre propio)
    casa: str  # «14 Los Sauces», «214», «52»...
    barrio: str
    acceso: str  # "ipoe" o "pppoe"
    plan: str  # PLAN-200, PLAN-500, PLAN-1000
    estado: str = "activo"
    voz: bool = False
    linea: str | None = None  # circuito (Agent-Circuit-Id): la cuenta en IPoE
    usuario: str | None = None  # solo PPPoE
    clave: str | None = None  # solo PPPoE
    ont_serie: str = ""
    mac: str = ""
    ip: str = ""  # la que le da el BNG (del pool, o la fija)
    ip_fija: str | None = None
    prefijo_v6: str = ""
    bng: str = "BNG-NORTE-1"
    s_vlan: int = S_VLAN_ACACIAS
    c_vlan: int = 0
    extra: dict = field(default_factory=dict)


# --- Los personajes de la ficha de ejemplos (no cambiar: los capítulos los citan) ---
ELENA = dict(posicion=(0, 5, 3, 1), serie="EJMP0001A2B3", perfil="hogar-200", descripcion="Los Sauces 14", rx=-20.95)
CARMEN = dict(posicion=(0, 5, 3, 5), serie="EJMP0002D214", perfil="hogar-500-voz", descripcion="Casa 214", rx=-21.40)
CASA_231 = dict(posicion=(0, 5, 3, 6), serie="EJMP0002E531", perfil="hogar-500", descripcion="Casa 231", rx=-20.80)
ONT_POR_PUERTO = [25, 24, 25, 26, 25, 25, 25, 25]  # suman 200

CLIENTE_ELENA = 48211
CLIENTE_CARMEN = 48214
IP_ELENA = "100.64.12.37"
IP_CARMEN = "100.64.12.142"

# Personas con nombre propio por número de casa (Ana Torres y Marcos Ibáñez son de la ficha).
NOMBRES = {"Los Sauces 14": "Elena Paredes", "214": "Carmen Díaz", "52": "Ana Torres", "37": "Marcos Ibáñez"}

# Cuentas PPPoE de un barrio antiguo de la central Norte (entran por la S-VLAN 2001).
PPPOE = [
    dict(usuario="jgomez@fibraejemplo", clave="gomez-2024", plan="PLAN-200", casa="Centro 1102",
         linea="OLT-NORTE-2 xpon 0/1/2:7", nombre="J. Gómez"),
    dict(usuario="lparedes@fibraejemplo", clave="sauces-14", plan="PLAN-200", casa="Centro 1108",
         linea=None, nombre="L. Paredes"),  # sin línea atada: cualquier casa podría usarla
    dict(usuario="mrivas@fibraejemplo", clave="rivas-777", plan="PLAN-500", casa="Centro 1120",
         linea="OLT-NORTE-2 xpon 0/1/4:3", nombre="M. Rivas", ip_fija="198.51.100.25"),
]


def _consumir_ont(rng, rx=None):
    """Consume del generador lo mismo que olt_simulada._ont (rx, tx y rx en la OLT)."""
    if rx is None:
        rng.uniform(-23.2, -19.5)
    rng.uniform(1.8, 2.4)
    rng.uniform(1.2, 2.0)


def _serie_nueva(rng, prefijo, usadas):
    while True:
        serie = f"{prefijo}{rng.randrange(0x10000):04X}"
        if serie not in usadas and serie not in ("EJMP0001A2B3",):
            usadas.add(serie)
            return serie


def _ont_de_las_acacias():
    """Repite el algoritmo de la OLT simulada y devuelve [(posicion, serie, perfil, descripcion)]."""
    rng = random.Random("Las Acacias")
    fijas = {f["posicion"]: f for f in (ELENA, CARMEN, CASA_231)}
    usadas = {f["serie"] for f in fijas.values()}
    onts = []
    for p, cantidad in enumerate(ONT_POR_PUERTO):
        casas = rng.sample(range(64 * p + 1, 64 * p + 65), 64)
        casas = [c for c in casas if c not in (214, 231)]
        numeros = [n for n in range(1, 29) if n not in (9, 17)] if p == 3 else list(range(1, cantidad + 1))
        for numero in numeros:
            pos = (0, 5, p, numero)
            if pos in fijas:
                f = fijas[pos]
                _consumir_ont(rng, rx=f["rx"])
                onts.append((pos, f["serie"], f["perfil"], f["descripcion"]))
                continue
            serie = _serie_nueva(rng, "EJMP0001", usadas)
            perfil = "hogar-1000" if p == 7 and numero == 1 else rng.choice(
                ["hogar-200", "hogar-200", "hogar-500", "hogar-500", "hogar-500-voz"])
            descripcion = "Colegio Los Alamos" if p == 7 and numero == 1 else f"Casa {casas.pop()}"
            _consumir_ont(rng)
            onts.append((pos, serie, perfil, descripcion))
    return onts


def linea_de(posicion) -> str:
    marco, ranura, puerto, ont = posicion
    return f"OLT-NORTE-1 xpon {marco}/{ranura}/{puerto}:{ont}"


def _mac(n: int) -> str:
    # 00:00:5e:00:53:xx es el bloque de MAC reservado para documentación (RFC 7042).
    return f"00:00:5e:00:{0x53 + n // 256:02x}:{n % 256:02x}"


def las_acacias() -> list[Casa]:
    """Las 202 casas con servicio de Las Acacias (las 200 de la OLT simulada, Ana y Marcos), siempre las mismas."""
    casas = []
    reservadas = {IP_ELENA, IP_CARMEN}
    libres = (str(ip) for ip in POOL_ACACIAS.hosts() if str(ip) not in reservadas)
    for i, (pos, serie, perfil, descripcion) in enumerate(_ont_de_las_acacias()):
        plan, voz = PLAN_DE_PERFIL[perfil]
        numero_casa = descripcion.removeprefix("Casa ")
        if descripcion == "Los Sauces 14":
            cliente, ip = CLIENTE_ELENA, IP_ELENA
        elif numero_casa == "214":
            cliente, ip = CLIENTE_CARMEN, IP_CARMEN
        else:
            cliente, ip = 48300 + i, next(libres)
        nombre = NOMBRES.get(numero_casa, "Colegio Los Álamos" if "Colegio" in descripcion else f"Titular casa {numero_casa}")
        casas.append(Casa(
            cliente=cliente, nombre=nombre, casa=numero_casa, barrio="Las Acacias", acceso="ipoe",
            plan=plan, voz=voz, linea=linea_de(pos), ont_serie=serie, mac=_mac(i + 1),
            ip=ip, prefijo_v6=f"2001:db8:1200:{0x3200 + i * 0x100:x}::/56",
            c_vlan=1300 + pos[3], extra={"posicion": "/".join(map(str, pos))},
        ))
    # Elena: el prefijo IPv6 de la ficha del curso BNG.
    casas[[c.cliente for c in casas].index(CLIENTE_ELENA)].prefijo_v6 = "2001:db8:1200:3100::/56"
    # Ana Torres (casa 52) y Marcos Ibáñez (casa 37) se conectaron después de los datos de
    # la OLT simulada del otro curso: ocupan las ONT 26 y 27 del puerto 0/5/0, que allá están libres.
    for numero_casa, ont, plan, estado, cliente in (("52", 26, "PLAN-200", "activo", 48052),
                                                    ("37", 27, "PLAN-500", "suspendido", 48037)):
        i = len(casas)
        pos = (0, 5, 0, ont)
        casas.append(Casa(
            cliente=cliente, nombre=NOMBRES[numero_casa], casa=numero_casa, barrio="Las Acacias", acceso="ipoe",
            plan=plan, estado=estado, linea=linea_de(pos), ont_serie=f"EJMP0001F{ont:03X}", mac=_mac(i + 1),
            ip=next(libres), prefijo_v6=f"2001:db8:1200:{0x3200 + i * 0x100:x}::/56",
            c_vlan=1300 + ont, extra={"posicion": "/".join(map(str, pos))},
        ))
    return casas


def barrio_antiguo() -> list[Casa]:
    """Las cuentas PPPoE de la central Norte (usuario y clave)."""
    casas = []
    for i, d in enumerate(PPPOE):
        casas.append(Casa(
            cliente=47100 + i, nombre=d["nombre"], casa=d["casa"], barrio="Centro (PPPoE)", acceso="pppoe",
            plan=d["plan"], usuario=d["usuario"], clave=d["clave"], linea=d["linea"],
            ont_serie=f"EJMP0005{0x0100 + i:04X}", mac=_mac(900 + i),
            ip=d.get("ip_fija") or f"100.64.20.{10 + i}", ip_fija=d.get("ip_fija"),
            prefijo_v6=f"2001:db8:1210:{0x100 * (i + 1):x}::/56", s_vlan=2001, c_vlan=1100 + i,
        ))
    return casas


def los_pinos() -> list[Casa]:
    """Veinte casas de Los Pinos (central Sur), detrás de BNG-SUR-1, de la marca Y (ONT 1 a 21, sin la 9)."""
    rng = random.Random("Los Pinos")
    hosts = list(POOL_PINOS.hosts())
    casas = []
    # La ONT 9 de 0/2/4 queda libre: es la de Carmen cuando se mude a Los Pinos (ficha de ejemplos).
    for n in [x for x in range(1, 22) if x != 9]:
        plan = rng.choice(["PLAN-200", "PLAN-500"])
        casas.append(Casa(
            cliente=49500 + n, nombre=f"Titular Pinos {n}", casa=f"P{n:02d}", barrio="Los Pinos", acceso="ipoe",
            plan=plan, linea=f"OLT-SUR-1 xpon 0/2/4:{n}", ont_serie=f"EJMP0006{n:04X}", mac=_mac(1200 + n),
            ip=str(hosts[20 + n]), prefijo_v6=f"2001:db8:1400:{0x100 * n:x}::/56", bng="BNG-SUR-1",
            s_vlan=3020, c_vlan=1300 + n,
        ))
    return casas


def todas() -> list[Casa]:
    return las_acacias() + barrio_antiguo() + los_pinos()


# Al arrancar, el BNG conecta las casas en este orden y numera sus sesiones en el mismo orden.
# Ana Torres se conecta en el lugar 143: en una corrida limpia su sesión es N1-000143 (ficha de ejemplos),
# como la de Elena es N1-000075 y la de Carmen N1-000079.
LUGAR_DE_ANA = 143


def para_bng(nombre_bng: str) -> list[Casa]:
    """Las casas que se conectan por un BNG, en el orden en que se conectan al arrancar.

    BNG-NORTE-2 es el respaldo: atiende lo mismo que el 1.
    """
    principal = "BNG-NORTE-1" if nombre_bng == "BNG-NORTE-2" else nombre_bng
    casas = [c for c in todas() if c.bng == principal]
    ana = next((c for c in casas if c.nombre == "Ana Torres"), None)
    if ana is not None:
        casas.remove(ana)
        casas.insert(LUGAR_DE_ANA - 1, ana)
    return casas


if __name__ == "__main__":
    casas = las_acacias()
    print(f"Las Acacias: {CASAS_LAS_ACACIAS} casas, {len(casas)} con servicio")
    for c in casas:
        if c.nombre in NOMBRES.values():
            print(f"  {c.nombre:15} casa {c.casa:14} {c.linea}  {c.ip}  {c.plan}  {c.estado}")
