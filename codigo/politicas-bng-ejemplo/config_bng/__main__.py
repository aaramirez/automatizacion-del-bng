"""La configuración de los BNG como código, desde la terminal (capítulos 10, 11 y 12).

    python -m config_bng render   --bng BNG-NORTE-1        el texto de configuración (y lo guarda en config_bng/salida/)
    python -m config_bng diff     --bng BNG-NORTE-1        qué líneas cambiarían en el BNG (contra su running, por NETCONF)
    python -m config_bng diff     --bng BNG-NORTE-1 --contra config_bng/salida/BNG-NORTE-1.cfg   (sin BNG: contra un archivo)
    python -m config_bng validar  [--bng BNG-NORTE-1]      contra el modelo YANG y las reglas extra (todos si no se da --bng)
    python -m config_bng aplicar  --bng BNG-NORTE-2 [--confirmar-en 60] [--sin-confirmar] [--cortar]
    python -m config_bng confirmar --bng BNG-NORTE-2       confirma un commit pendiente (con --persist)
    python -m config_bng deriva   [--bng BNG-NORTE-1]      lo que alguien cambió a mano en el BNG
    python -m config_bng arbol                             el modelo YANG dibujado como árbol

--datos CARPETA usa otra carpeta de datos (por omisión config_bng/datos).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from ncclient.operations import RPCError
from ncclient.transport.errors import SSHError

from . import datos as datos_cfg
from . import modelo, render

SALIDA = Path(__file__).resolve().parent / "salida"


def _cargar_validado(nombre: str, carpeta) -> dict:
    d = datos_cfg.cargar(nombre, carpeta)
    errores = modelo.validar(d) + modelo.buscar_secretos(d)
    if errores:
        print(f"{nombre}: los datos no pasan la validación; no sigo:")
        for e in errores:
            print(f"  {e}")
        sys.exit(1)
    return d


def cmd_render(a):
    d = _cargar_validado(a.bng, a.datos)
    texto = render.render(d)
    SALIDA.mkdir(exist_ok=True)
    (SALIDA / f"{a.bng}.cfg").write_text(texto, encoding="utf-8")
    print(texto, end="")
    print(f"# (guardado en {SALIDA / (a.bng + '.cfg')})", file=sys.stderr)


def _vivo(nombre: str) -> dict:
    from .netconf_cliente import conectar, leer
    try:
        with conectar(nombre) as m:
            return leer(m)
    except (SSHError, OSError) as e:
        sys.exit(f"no pude conectarme por NETCONF a {nombre} ({e}). ¿Está levantado? "
                 f"Sin BNG, compara contra un archivo: --contra config_bng/salida/{nombre}.cfg")


def cmd_diff(a):
    deseado = render.render(_cargar_validado(a.bng, a.datos))
    if a.contra:
        if not Path(a.contra).exists():
            sys.exit(f"no existe {a.contra}: genéralo antes con python -m config_bng render --bng {a.bng}")
        actual, nombre = Path(a.contra).read_text(encoding="utf-8"), a.contra
    else:
        actual, nombre = render.render(_vivo(a.bng)), f"{a.bng} (running, por NETCONF)"
    cambios = render.diff(actual, deseado, nombre, f"{a.bng} (repositorio)")
    if not cambios:
        print(f"{a.bng}: sin diferencias")
        return
    print(cambios, end="")
    mas = sum(1 for linea in cambios.splitlines() if linea.startswith("+") and not linea.startswith("+++"))
    menos = sum(1 for linea in cambios.splitlines() if linea.startswith("-") and not linea.startswith("---"))
    print(f"# {mas} líneas nuevas, {menos} líneas que se van", file=sys.stderr)


def cmd_validar(a):
    nombres = [a.bng] if a.bng else datos_cfg.nombres(a.datos)
    malos = 0
    for nombre in nombres:
        try:
            d = datos_cfg.cargar(nombre, a.datos)
        except FileNotFoundError as e:
            sys.exit(str(e))
        errores = modelo.validar(d) + modelo.buscar_secretos(d)
        print(f"{nombre}: {'válido' if not errores else f'{len(errores)} errores'}")
        for e in errores:
            print(f"  {e}")
        malos += bool(errores)
    sys.exit(1 if malos else 0)


def cmd_aplicar(a):
    from .netconf_cliente import aplicar, conectar, explicar_error
    d = _cargar_validado(a.bng, a.datos)
    print(f"{a.bng}: aplicando la configuración del repositorio por NETCONF")
    try:
        m = conectar(a.bng)
    except (SSHError, OSError) as e:
        sys.exit(f"no pude conectarme por NETCONF a {a.bng}: {e}")
    try:
        aplicar(m, d, confirmar_en=a.confirmar_en, confirmar=not (a.sin_confirmar or a.cortar), persist=a.persist)
    except RPCError as e:
        print(f"el BNG rechazó el cambio: {explicar_error(e)}")
        m.close_session()
        sys.exit(1)
    if a.cortar:
        print("  corto la conexión de golpe, SIN confirmar (mira el BNG: tiene que volver solo a lo anterior)")
        m._session.close()  # corta el transporte sin close-session, como un cable que se cae
        return
    if a.sin_confirmar:
        if a.persist:
            print(f"  me desconecto sin confirmar; con persist el cambio sigue pendiente {a.confirmar_en} s "
                  f"(confirma con: python -m config_bng confirmar --bng {a.bng} --persist {a.persist})")
        else:
            print(f"  espero {a.esperar} s sin confirmar y cierro la sesión: el BNG tiene que volver atrás")
            time.sleep(a.esperar)
    m.close_session()
    print("listo")


def cmd_confirmar(a):
    from .netconf_cliente import conectar, explicar_error
    try:
        with conectar(a.bng) as m:
            if a.cancelar:
                m.cancel_commit(persist_id=a.persist)
                print("cancel-commit: el BNG vuelve atrás")
            else:
                m.commit(persist_id=a.persist)
                print("confirmado: el cambio queda")
    except RPCError as e:
        sys.exit(f"el BNG dijo que no: {explicar_error(e)}")


def _diferencias(repo, vivo, ruta="", nodo=None) -> list[str]:
    """Compara dos configuraciones campo por campo (las listas, por su clave)."""
    nodo = nodo or modelo.esquema()
    salida = []
    for nombre in sorted(set(repo) | set(vivo)):
        r, v = repo.get(nombre), vivo.get(nombre)
        hijo = nodo.hijos.get(nombre)
        lugar = f"{ruta}/{nombre}"
        if hijo is not None and hijo.tipo == "list":
            r_k = {e[hijo.clave]: e for e in r or []}
            v_k = {e[hijo.clave]: e for e in v or []}
            for k in sorted(set(r_k) | set(v_k), key=str):
                if k not in v_k:
                    salida.append(f"- {lugar}[{k}]: está en el repositorio y no en el BNG")
                elif k not in r_k:
                    salida.append(f"+ {lugar}[{k}]: está en el BNG y no en el repositorio ({v_k[k]})")
                else:
                    salida.extend(_diferencias(r_k[k], v_k[k], f"{lugar}[{k}]", hijo))
        elif hijo is not None and hijo.tipo == "container":
            salida.extend(_diferencias(r or {}, v or {}, lugar, hijo))
        elif r != v:
            salida.append(f"~ {lugar}: repositorio {r!r}, BNG {v!r}")
    return salida


def cmd_deriva(a):
    nombres = [a.bng] if a.bng else datos_cfg.nombres(a.datos)
    con_deriva = 0
    for nombre in nombres:
        repo = datos_cfg.cargar(nombre, a.datos)
        try:
            from .netconf_cliente import conectar, leer
            with conectar(nombre) as m:
                vivo = leer(m)
        except (SSHError, OSError):
            print(f"{nombre}: no responde por NETCONF (¿está levantado?)")
            continue
        diferencias = _diferencias(repo, modelo.con_defectos(vivo))
        print(f"{nombre}: {'sin deriva' if not diferencias else f'{len(diferencias)} diferencias'}")
        for d in diferencias:
            print(f"  {d}")
        con_deriva += bool(diferencias)
    if con_deriva:
        print("Para cada una: ¿se corrige el BNG (python -m config_bng aplicar) o se incorpora al repositorio (editar el YAML)?")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m config_bng", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--datos", help="otra carpeta de datos")
    sub = p.add_subparsers(dest="comando", required=True)
    s = sub.add_parser("render")
    s.add_argument("--bng", required=True)
    s = sub.add_parser("diff")
    s.add_argument("--bng", required=True)
    s.add_argument("--contra", help="comparar contra este archivo en lugar del BNG")
    s = sub.add_parser("validar")
    s.add_argument("--bng")
    s = sub.add_parser("aplicar")
    s.add_argument("--bng", required=True)
    s.add_argument("--confirmar-en", type=int, default=60, help="segundos del commit confirmado (0 = commit directo)")
    s.add_argument("--sin-confirmar", action="store_true", help="no confirma: el BNG vuelve atrás solo")
    s.add_argument("--cortar", action="store_true", help="corta la conexión de golpe antes de confirmar")
    s.add_argument("--persist", help="identificador: el commit confirmado sobrevive a que se corte la sesión")
    s.add_argument("--esperar", type=float, default=3, help="con --sin-confirmar: segundos antes de cerrar")
    s = sub.add_parser("confirmar")
    s.add_argument("--bng", required=True)
    s.add_argument("--persist")
    s.add_argument("--cancelar", action="store_true", help="cancel-commit en lugar de confirmar")
    s = sub.add_parser("deriva")
    s.add_argument("--bng")
    sub.add_parser("arbol")
    a = p.parse_args(argv)
    funciones = {"render": cmd_render, "diff": cmd_diff, "validar": cmd_validar, "aplicar": cmd_aplicar,
                 "confirmar": cmd_confirmar, "deriva": cmd_deriva, "arbol": lambda a: print(modelo.arbol())}
    funciones[a.comando](a)


if __name__ == "__main__":
    main()
