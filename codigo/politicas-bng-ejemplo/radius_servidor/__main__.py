"""Línea de comandos del servidor RADIUS.

    python -m radius_servidor init [--borrar]           crea suscriptores.db con Las Acacias
    python -m radius_servidor --auth 1812 --acct 1813   levanta el servidor (radius-1)
    python -m radius_servidor --nombre radius-2 --auth 1822 --acct 1823
    python -m radius_servidor cliente 48211             la ficha de un cliente (número, línea, usuario o casa)
    python -m radius_servidor estado --cliente 48037 --evento pago
    python -m radius_servidor sesiones [--cliente 48211] [--todas]
    python -m radius_servidor fantasmas [--intervalo 900] [--cerrar]
    python -m radius_servidor quien-tenia --ip 100.64.12.37 [--hora "2026-11-30 21:15"]
    python -m radius_servidor bss --salida bss_acacias.csv
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime

from . import base, bss, contabilidad, estados
from comun.radius import correr as correr_asyncio

from .servidor import INTERVALO_INTERIM, correr


def _hora(t):
    return datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S") if t else "-"


def cmd_init(a):
    con = base.crear(a.db, borrar=a.borrar)
    n = con.execute("SELECT COUNT(*) FROM suscriptores").fetchone()[0]
    acacias = con.execute("SELECT COUNT(*) FROM suscriptores WHERE barrio = 'Las Acacias'").fetchone()[0]
    print(f"{base.ruta_por_omision() if not a.db else a.db}: Las Acacias (512 casas, {acacias} con servicio), "
          f"{n} suscriptores en total, planes: {', '.join(base.planes(con))}")


def cmd_cliente(a):
    con = base.conectar(a.db)
    s = base.buscar(con, a.quien)
    if not s:
        sys.exit(f"no encuentro «{a.quien}»")
    for k in s.keys():
        if k == "clave" and s[k]:
            print(f"  {k:12} (guardada)")
        elif s[k] is not None:
            print(f"  {k:12} {_hora(s[k]) if k in ('actualizado', 'fin_prueba') else s[k]}")
    extra = base.excepciones(con, s["cliente"], s["plan"])
    if extra:
        print("  atributos extra (plan y cliente):", extra)
    print(f"  RADIUS responde: {estados.RESPUESTA[s['estado']]}")


def cmd_estado(a):
    con = base.conectar(a.db)
    s = base.buscar(con, str(a.cliente))
    if not s:
        sys.exit(f"no encuentro al cliente {a.cliente}")
    try:
        nuevo = estados.siguiente(s["estado"], a.evento)
    except estados.TransicionInvalida as e:
        sys.exit(f"no: {e}")
    campos = {"estado": nuevo}
    if nuevo == "en-prueba":
        campos["fin_prueba"] = time.time() + a.dias * 86400
    base.actualizar(con, s["cliente"], **campos)
    base.auditar(con, "consola", f"evento {a.evento}", cliente=s["cliente"], antes=s["estado"], despues=nuevo)
    print(f"{s['nombre']} ({s['cliente']}): {s['estado']} --{a.evento}--> {nuevo}")
    print(f"  RADIUS responderá: {estados.RESPUESTA[nuevo]}")
    print("  (la sesión abierta no cambia hasta su próximo Access-Request o un CoA: eso lo hace el servicio de órdenes)")


def cmd_sesiones(a):
    con = base.conectar(a.db)
    sql, args = "SELECT * FROM sesiones", []
    condiciones = []
    if not a.todas:
        condiciones.append("estado = 'viva'")
    if a.cliente:
        condiciones.append("cliente = ?")
        args.append(a.cliente)
    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)
    filas = con.execute(sql + " ORDER BY inicio", args).fetchall()
    print(f"{'BNG':12} {'sesión':14} {'cliente':>7} {'usuario':28} {'IP':15} {'bajada GB':>9} {'estado':8} último aviso")
    for f in filas[-a.limite:]:
        print(f"{f['nas']:12} {f['sesion_id']:14} {f['cliente'] or '-':>7} {str(f['usuario'])[:28]:28} {f['ip'] or '-':15} "
              f"{f['salida'] / 1e9:9.2f} {f['estado']:8} {_hora(f['ultimo_aviso'])}")
    print(f"{len(filas)} sesiones{'' if a.todas else ' vivas'}")


def cmd_fantasmas(a):
    con = base.conectar(a.db)
    filas = contabilidad.fantasmas(con, a.intervalo, a.factor)
    for f in filas:
        print(f"  {f['nas']} {f['sesion_id']} {f['usuario']}: último aviso {_hora(f['ultimo_aviso'])}")
    print(f"{len(filas)} sesiones sin avisos desde hace más de {a.factor} x {a.intervalo} s")
    if a.cerrar and filas:
        print(f"cerradas como fantasma: {contabilidad.cerrar_fantasmas(con, a.intervalo, a.factor)}")


def cmd_quien(a):
    con = base.conectar(a.db)
    cuando = datetime.strptime(a.hora, "%Y-%m-%d %H:%M").timestamp() if a.hora else time.time()
    filas = contabilidad.quien_tenia(con, a.ip, cuando)
    if not filas:
        print(f"nadie tenía {a.ip} el {_hora(cuando)} (según la contabilidad guardada)")
    for f in filas:
        s = base.por_cliente(con, f["cliente"]) if f["cliente"] else None
        print(f"{a.ip} el {_hora(cuando)}: sesión {f['sesion_id']} en {f['nas']}, {f['usuario']}"
              f"{' = ' + s['nombre'] + ' (cliente ' + str(s['cliente']) + ')' if s else ''}, "
              f"de {_hora(f['inicio'])} a {_hora(f['fin']) if f['fin'] else 'ahora'}")


def cmd_bss(a):
    print(f"{a.salida}: {bss.escribir(a.salida)} cuentas exportadas por el BSS")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    comandos = {"init": cmd_init, "cliente": cmd_cliente, "estado": cmd_estado, "sesiones": cmd_sesiones,
                "fantasmas": cmd_fantasmas, "quien-tenia": cmd_quien, "bss": cmd_bss}
    p = argparse.ArgumentParser(prog="python -m radius_servidor", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--db", help="ruta de la base (por omisión suscriptores.db o la variable ABNG_DB)")
    if argv and argv[0] in comandos:
        sub = p.add_subparsers(dest="comando")
        s = sub.add_parser("init")
        s.add_argument("--borrar", action="store_true", help="empieza de cero")
        s = sub.add_parser("cliente")
        s.add_argument("quien")
        s = sub.add_parser("estado")
        s.add_argument("--cliente", required=True)
        s.add_argument("--evento", required=True, choices=estados.EVENTOS)
        s.add_argument("--dias", type=float, default=7, help="duración de la prueba (evento prueba)")
        s = sub.add_parser("sesiones")
        s.add_argument("--cliente", type=int)
        s.add_argument("--todas", action="store_true", help="también las cerradas y fantasmas")
        s.add_argument("--limite", type=int, default=40)
        s = sub.add_parser("fantasmas")
        s.add_argument("--intervalo", type=int, default=INTERVALO_INTERIM)
        s.add_argument("--factor", type=float, default=2.5)
        s.add_argument("--cerrar", action="store_true")
        s = sub.add_parser("quien-tenia")
        s.add_argument("--ip", required=True)
        s.add_argument("--hora", help='"AAAA-MM-DD HH:MM" (por omisión, ahora)')
        s = sub.add_parser("bss")
        s.add_argument("--salida", default="bss_acacias.csv")
        a = p.parse_args(argv)
        comandos[a.comando](a)
        return
    p.add_argument("--nombre", default="radius-1")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--auth", type=int, default=1812)
    p.add_argument("--acct", type=int, default=1813)
    p.add_argument("--sin-exigir-ma", action="store_true", help="acepta Access-Request sin Message-Authenticator")
    p.add_argument("-v", "--detalle", action="store_true", help="muestra cada paquete y cada etapa")
    p.add_argument("--demora-base", type=float, default=0.0, help="segundos por consulta (simula una base lenta)")
    p.add_argument("--interim", type=int, default=INTERVALO_INTERIM, help="Acct-Interim-Interval que se manda")
    a = p.parse_args(argv)
    if not base.ruta_por_omision().exists() and not a.db:
        sys.exit("no hay suscriptores.db: corre primero  python -m radius_servidor init")
    try:
        correr_asyncio(correr(ruta_db=a.db, nombre=a.nombre, host=a.host, auth=a.auth, acct=a.acct,
                           exigir_ma=not a.sin_exigir_ma, detalle=a.detalle, demora_base=a.demora_base,
                           interim=a.interim))
    except KeyboardInterrupt:
        print("\napagado")


if __name__ == "__main__":
    main()
