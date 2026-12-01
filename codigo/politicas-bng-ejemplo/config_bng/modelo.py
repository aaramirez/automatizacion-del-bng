"""El modelo YANG del curso (yang/ejemplo-bng.yang): leerlo, validar datos y pasar de datos a XML y de vuelta.

En un proyecto real esto lo hacen bibliotecas como pyang, libyang o pydantify;
aquí hay un lector pequeño del subconjunto de YANG que usa el modelo
(container, list, leaf, leaf-list, typedef, type con range/length/pattern/enum,
mandatory y default), para ver que no hay magia: el modelo es un archivo de
texto y validar es recorrerlo junto con los datos.

Los datos son diccionarios de Python con las mismas claves que el modelo:

    {"nombre": "BNG-NORTE-1", "marca": "X", "pool": [{"nombre": "ACACIAS-CGN", ...}], ...}

Además del modelo hay reglas que este YANG simplificado no expresa (en YANG
completo serían `must` y `leafref`): están en `reglas_extra`.
"""
from __future__ import annotations

import ipaddress
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent / "yang" / "ejemplo-bng.yang"
NS = "urn:ejemplo:automatizacion-del-bng:bng"
PERFILES_OBLIGATORIOS = ("PLAN-200", "PLAN-500", "SUSPENDIDO")  # los que nombra RADIUS
RANGOS_ENTEROS = {"uint8": (0, 255), "uint16": (0, 65535), "uint32": (0, 4294967295)}


# ------------------------------------------------------------------ el lector
def _fichas(texto: str):
    """Parte el texto en fichas: palabras, cadenas entre comillas, '{', '}' y ';'."""
    i, n = 0, len(texto)
    while i < n:
        c = texto[i]
        if c.isspace():
            i += 1
        elif texto.startswith("//", i):
            i = texto.find("\n", i) if "\n" in texto[i:] else n
        elif texto.startswith("/*", i):
            i = texto.find("*/", i) + 2
        elif c in "{};":
            yield c
            i += 1
        elif c in "\"'":
            fin = texto.find(c, i + 1)
            while c == '"' and texto[fin - 1] == "\\":
                fin = texto.find(c, fin + 1)
            valor = texto[i + 1:fin]
            yield ("cadena", valor.replace('\\"', '"') if c == '"' else valor)
            i = fin + 1
        else:
            j = i
            while j < n and not texto[j].isspace() and texto[j] not in "{};":
                j += 1
            yield texto[i:j]
            i = j


@dataclass
class Sentencia:
    palabra: str
    argumento: str | None
    hijos: list = field(default_factory=list)

    def hijo(self, palabra):
        return next((h for h in self.hijos if h.palabra == palabra), None)

    def todos(self, palabra):
        return [h for h in self.hijos if h.palabra == palabra]


def _leer_sentencias(fichas) -> list[Sentencia]:
    salida = []
    for ficha in fichas:
        if ficha == "}":
            return salida
        palabra = ficha
        argumento = None
        siguiente = next(fichas)
        if siguiente not in ("{", ";"):
            argumento = siguiente[1] if isinstance(siguiente, tuple) else siguiente
            siguiente = next(fichas)
            while siguiente == "+" or (isinstance(siguiente, tuple)):  # "a" + "b"
                if isinstance(siguiente, tuple):
                    argumento += siguiente[1]
                siguiente = next(fichas)
        s = Sentencia(palabra, argumento)
        if siguiente == "{":
            s.hijos = _leer_sentencias(fichas)
        salida.append(s)
    return salida


@dataclass
class Nodo:
    """Un nodo del esquema: container, list, leaf o leaf-list."""

    tipo: str
    nombre: str
    hijos: dict = field(default_factory=dict)
    clave: str | None = None
    base: str | None = None  # tipo de dato de una hoja: string, uint32, boolean, enumeration
    rango: tuple | None = None
    largo: tuple | None = None
    patrones: list = field(default_factory=list)
    valores: list = field(default_factory=list)  # enumeration
    obligatorio: bool = False
    defecto: str | None = None


def _rango(texto: str) -> tuple[int, int]:
    a, _, b = texto.partition("..")
    return int(a), int(b or a)


def _tipo(nodo: Nodo, s_tipo: Sentencia, typedefs: dict) -> None:
    nombre = s_tipo.argumento
    if nombre in typedefs:  # un typedef: primero lo suyo, después las restricciones de aquí
        _tipo(nodo, typedefs[nombre].hijo("type"), typedefs)
    else:
        nodo.base = nombre
    for h in s_tipo.hijos:
        if h.palabra == "range":
            nodo.rango = _rango(h.argumento)
        elif h.palabra == "length":
            nodo.largo = _rango(h.argumento)
        elif h.palabra == "pattern":
            nodo.patrones.append(h.argumento)
        elif h.palabra == "enum":
            nodo.valores.append(h.argumento)


def _nodo(s: Sentencia, typedefs: dict) -> Nodo:
    nodo = Nodo(s.palabra, s.argumento)
    if s.palabra in ("leaf", "leaf-list"):
        _tipo(nodo, s.hijo("type"), typedefs)
        m = s.hijo("mandatory")
        nodo.obligatorio = bool(m and m.argumento == "true")
        d = s.hijo("default")
        nodo.defecto = d.argumento if d else None
    else:
        if s.palabra == "list":
            nodo.clave = s.hijo("key").argumento
        for h in s.hijos:
            if h.palabra in ("container", "list", "leaf", "leaf-list"):
                nodo.hijos[h.argumento] = _nodo(h, typedefs)
    return nodo


@lru_cache
def esquema(ruta: str | None = None) -> Nodo:
    """Lee el archivo YANG y devuelve el nodo raíz (el container `bng`)."""
    texto = Path(ruta or ARCHIVO).read_text(encoding="utf-8")
    modulo = _leer_sentencias(iter(_fichas(texto)))[0]
    typedefs = {t.argumento: t for t in modulo.todos("typedef")}
    return _nodo(modulo.hijo("container"), typedefs)


# ------------------------------------------------------------------ validar
class ErrorModelo(ValueError):
    def __init__(self, ruta: str, mensaje: str):
        super().__init__(f"{ruta}: {mensaje}")
        self.ruta, self.mensaje = ruta, mensaje


def _validar_hoja(nodo: Nodo, valor, ruta: str, errores: list) -> None:
    if nodo.base in RANGOS_ENTEROS:
        if isinstance(valor, bool) or not isinstance(valor, int):
            errores.append(ErrorModelo(ruta, f"{valor!r} no es un entero ({nodo.base})"))
            return
        minimo, maximo = nodo.rango or RANGOS_ENTEROS[nodo.base]
        if not minimo <= valor <= maximo:
            errores.append(ErrorModelo(ruta, f"{valor} está fuera de rango (el modelo dice {minimo}..{maximo})"))
    elif nodo.base == "boolean":
        if not isinstance(valor, bool):
            errores.append(ErrorModelo(ruta, f"{valor!r} no es true ni false"))
    elif nodo.base == "enumeration":
        if str(valor) not in nodo.valores:
            errores.append(ErrorModelo(ruta, f"{valor!r} no es uno de: {', '.join(nodo.valores)}"))
    else:  # string
        if not isinstance(valor, str):
            errores.append(ErrorModelo(ruta, f"{valor!r} no es texto"))
            return
        if nodo.largo and not nodo.largo[0] <= len(valor) <= nodo.largo[1]:
            errores.append(ErrorModelo(ruta, f"largo {len(valor)}: el modelo dice {nodo.largo[0]}..{nodo.largo[1]}"))
        for patron in nodo.patrones:
            if not re.fullmatch(patron, valor):  # en YANG los patrones cubren todo el valor
                errores.append(ErrorModelo(ruta, f"{valor!r} no cumple el patrón {patron}"))


def _validar(nodo: Nodo, datos, ruta: str, errores: list) -> None:
    if not isinstance(datos, dict):
        errores.append(ErrorModelo(ruta, "se esperaba un bloque con campos"))
        return
    for clave in datos:
        if clave not in nodo.hijos:
            errores.append(ErrorModelo(f"{ruta}/{clave}", "el modelo no tiene este campo"))
    for nombre, hijo in nodo.hijos.items():
        valor = datos.get(nombre)
        r = f"{ruta}/{nombre}"
        if valor is None:
            if hijo.obligatorio:
                errores.append(ErrorModelo(r, "falta (mandatory true)"))
            continue
        if hijo.tipo == "leaf":
            _validar_hoja(hijo, valor, r, errores)
        elif hijo.tipo == "leaf-list":
            for i, v in enumerate(valor if isinstance(valor, list) else [valor]):
                _validar_hoja(hijo, v, f"{r}[{i}]", errores)
        elif hijo.tipo == "container":
            _validar(hijo, valor, r, errores)
        elif hijo.tipo == "list":
            if not isinstance(valor, list):
                errores.append(ErrorModelo(r, "se esperaba una lista"))
                continue
            vistas = set()
            for elemento in valor:
                k = elemento.get(hijo.clave) if isinstance(elemento, dict) else None
                re_ = f"{r}[{hijo.clave}='{k}']"
                if k is None:
                    errores.append(ErrorModelo(r, f"un elemento sin su clave «{hijo.clave}»"))
                elif k in vistas:
                    errores.append(ErrorModelo(re_, "clave repetida"))
                vistas.add(k)
                _validar(hijo, elemento, re_, errores)


def reglas_extra(datos: dict) -> list[ErrorModelo]:
    """Lo que este modelo simplificado no dice, pero el BNG necesita."""
    errores = []
    perfiles = {p.get("nombre") for p in datos.get("perfil", [])}
    for obligatorio in PERFILES_OBLIGATORIOS:
        if obligatorio not in perfiles:
            errores.append(ErrorModelo(f"/bng/perfil[nombre='{obligatorio}']",
                                       "falta: RADIUS manda este perfil por nombre y el BNG no lo tendría"))
    redes = []
    for pool in datos.get("pool", []):
        ruta = f"/bng/pool[nombre='{pool.get('nombre')}']/prefijo"
        try:
            red = ipaddress.ip_network(str(pool.get("prefijo")), strict=True)
        except ValueError as e:
            errores.append(ErrorModelo(ruta, f"no es un prefijo válido ({e})"))
            continue
        for otro_nombre, otra in redes:
            if red.version == otra.version and red.overlaps(otra):
                errores.append(ErrorModelo(ruta, f"{red} se pisa con el pool {otro_nombre} ({otra})"))
        redes.append((pool.get("nombre"), red))
    if not datos.get("radius", {}).get("servidor"):
        errores.append(ErrorModelo("/bng/radius/servidor", "sin servidores RADIUS nadie puede entrar"))
    return errores


def buscar_secretos(datos, ruta="/bng") -> list[ErrorModelo]:
    """Un secreto en los datos del repositorio es un error, aunque el modelo lo aceptara."""
    errores = []
    if isinstance(datos, dict):
        for k, v in datos.items():
            if re.search(r"secret|clave|password|key$", str(k), re.I):
                errores.append(ErrorModelo(f"{ruta}/{k}", "parece un secreto: los secretos van en la bóveda, no en el repositorio"))
            errores.extend(buscar_secretos(v, f"{ruta}/{k}"))
    elif isinstance(datos, list):
        for i, v in enumerate(datos):
            errores.extend(buscar_secretos(v, f"{ruta}[{i}]"))
    return errores


def validar(datos: dict, extra: bool = True) -> list[ErrorModelo]:
    """Todos los errores (lista vacía = válido): primero el modelo, después las reglas extra."""
    errores: list[ErrorModelo] = []
    _validar(esquema(), datos, "/bng", errores)
    if extra:
        errores.extend(reglas_extra(datos))
    return errores


# ------------------------------------------------------------------ XML
def _texto(nodo: Nodo, valor) -> str:
    if nodo.base == "boolean":
        return "true" if valor else "false"
    return str(valor)


def _a_xml(nodo: Nodo, datos: dict, padre) -> None:
    for nombre, hijo in nodo.hijos.items():
        if nombre not in datos or datos[nombre] is None:
            continue
        valor = datos[nombre]
        if hijo.tipo == "leaf":
            ET.SubElement(padre, nombre).text = _texto(hijo, valor)
        elif hijo.tipo == "leaf-list":
            for v in valor:
                ET.SubElement(padre, nombre).text = _texto(hijo, v)
        elif hijo.tipo == "container":
            _a_xml(hijo, valor, ET.SubElement(padre, nombre))
        else:
            for elemento in valor:
                _a_xml(hijo, elemento, ET.SubElement(padre, nombre))


def a_xml(datos: dict) -> str:
    """Datos -> <bng xmlns="urn:ejemplo:automatizacion-del-bng:bng">...</bng>."""
    raiz = ET.Element("bng", xmlns=NS)
    _a_xml(esquema(), datos, raiz)
    return ET.tostring(raiz, encoding="unicode")


def _valor(nodo: Nodo, texto: str | None):
    texto = (texto or "").strip()
    if nodo.base in RANGOS_ENTEROS:
        try:
            return int(texto)
        except ValueError:
            return texto  # que lo rechace la validación, con su mensaje
    if nodo.base == "boolean":
        return {"true": True, "false": False}.get(texto, texto)
    return texto


def _local(etiqueta: str) -> str:
    return etiqueta.split("}", 1)[-1]


def _de_xml(nodo: Nodo, elemento) -> dict:
    datos: dict = {}
    for hijo_xml in elemento:
        nombre = _local(hijo_xml.tag)
        hijo = nodo.hijos.get(nombre)
        if hijo is None:
            datos[nombre] = (hijo_xml.text or "").strip()  # desconocido: lo deja para que falle al validar
        elif hijo.tipo == "leaf":
            datos[nombre] = _valor(hijo, hijo_xml.text)
        elif hijo.tipo == "leaf-list":
            datos.setdefault(nombre, []).append(_valor(hijo, hijo_xml.text))
        elif hijo.tipo == "container":
            datos[nombre] = _de_xml(hijo, hijo_xml)
        else:
            datos.setdefault(nombre, []).append(_de_xml(hijo, hijo_xml))
    return datos


def de_xml(texto_o_elemento) -> dict:
    """<bng>...</bng> (texto o elemento) -> datos."""
    elemento = ET.fromstring(texto_o_elemento) if isinstance(texto_o_elemento, str) else texto_o_elemento
    if _local(elemento.tag) != "bng":
        elemento = next((e for e in elemento.iter() if _local(e.tag) == "bng"), None)
        if elemento is None:
            return {}
    return _de_xml(esquema(), elemento)


def con_defectos(datos: dict, nodo: Nodo | None = None) -> dict:
    """Completa los valores por omisión del modelo (default), como hace un equipo al guardar."""
    nodo = nodo or esquema()
    salida = dict(datos)
    for nombre, hijo in nodo.hijos.items():
        if hijo.tipo == "leaf" and nombre not in salida and hijo.defecto is not None:
            salida[nombre] = _valor(hijo, hijo.defecto)
        elif hijo.tipo == "container" and isinstance(salida.get(nombre), dict):
            salida[nombre] = con_defectos(salida[nombre], hijo)
        elif hijo.tipo == "list" and isinstance(salida.get(nombre), list):
            salida[nombre] = [con_defectos(e, hijo) for e in salida[nombre]]
    return salida


def arbol(nodo: Nodo | None = None, sangria: str = "") -> str:
    """El esquema dibujado como `pyang -f tree` (más o menos)."""
    nodo = nodo or esquema()
    lineas = [] if sangria else [f"module: ejemplo-bng\n  +--rw {nodo.nombre}"]
    sangria = sangria or "  |  "
    for nombre, h in nodo.hijos.items():
        if h.tipo in ("leaf", "leaf-list"):
            detalle = h.base + (f" {h.rango[0]}..{h.rango[1]}" if h.rango else "")
            detalle += f" {{{'|'.join(h.valores)}}}" if h.valores else ""
            marca = "" if h.obligatorio or h.tipo == "leaf-list" else "?"
            lineas.append(f"{sangria}+--rw {nombre}{'*' if h.tipo == 'leaf-list' else marca}   {detalle}")
        else:
            titulo = f"{nombre}* [{h.clave}]" if h.tipo == "list" else nombre
            lineas.append(f"{sangria}+--rw {titulo}")
            lineas.append(arbol(h, sangria + "|  "))
    return "\n".join(lineas)
