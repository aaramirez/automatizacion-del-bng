"""El control de los laboratorios: una API HTTP para mirar el BNG simulado y provocarle cosas.

Un BNG de verdad no tiene esto (para mirar sus sesiones se usa su consola o su
API de gestión). Sirve para ver las sesiones y para provocar lo que en la red
pasa solo. La línea de comandos `python -m bng_simulado.control` la usa.

    GET  /estado                  nombre, marca, sesiones, servidores RADIUS, commit pendiente
    GET  /sesiones?buscar=...     las sesiones vivas (o una: por id, usuario, IP o cliente)
    POST /sesiones/{id}/trafico   {"gb": 5}: le suma tráfico (para ver gigawords)
    POST /sesiones/{id}/cerrar    {"causa": "User-Request"}
    POST /conectar                {"cuenta": "OLT-NORTE-1 xpon 0/5/3:1"}: esa casa pide sesión
    POST /interim                 manda ya un Interim-Update de cada sesión
    POST /cortar-luz              {"casas": 40, "sin_stop": false}
    POST /volver-luz              {"dispersion": 0}: todas a la vez, o repartidas en N segundos
    POST /reiniciar               {"accounting_on": true}
    POST /ocupado                 {"probabilidad": 0.3}: falla esa parte de los CoA (NAK 506 o sin respuesta)
    GET  /config                  la configuración en uso (running), como datos
    GET  /config/texto            la misma, en la sintaxis de la marca («show running-config»)
    POST /config/a-mano           {"ruta": "perfil/PLAN-500/bajada-kbps", "valor": 450000}: un cambio por consola
    POST /netconf/cortar          corta de golpe las sesiones NETCONF abiertas
"""
from __future__ import annotations

import copy
import time

from fastapi import Body, FastAPI, HTTPException

from config_bng import render as render_cfg


def crear_app(bng) -> FastAPI:
    app = FastAPI(title=f"Control de {bng.nombre} (simulado)", description=__doc__)

    @app.get("/estado")
    def estado():
        pendiente = None
        if bng.netconf and bng.netconf.pendiente:
            p = bng.netconf.pendiente
            pendiente = {"sesion": p["sesion"], "persist": p["persist"], "vence_en_s": round(p["vence"] - time.time())}
        return {"nombre": bng.nombre, "marca": bng.marca, "sesiones": len(bng.sesiones),
                "servidores_radius": [{"nombre": s["nombre"], "caido": s["nombre"] in bng.caidos} for s in bng.servidores()],
                "perfiles": list(bng.perfiles()), "commit_confirmado_pendiente": pendiente,
                "ocupado": bng.ocupado, "sin_luz": len(bng.sin_luz), "contadores": bng.contadores}

    @app.get("/sesiones")
    def sesiones(buscar: str | None = None):
        if buscar:
            s = bng.sesion_de(buscar)
            if not s:
                raise HTTPException(404, f"no hay ninguna sesión con «{buscar}»")
            return [s.resumen()]
        for s in bng.sesiones.values():
            bng._contar(s)
        return [s.resumen() for s in bng.sesiones.values()]

    def _sesion(id_):
        s = bng.sesion_de(id_)
        if not s:
            raise HTTPException(404, f"no hay ninguna sesión con «{id_}»")
        return s

    @app.post("/sesiones/{id_}/trafico")
    def trafico(id_: str, gb: float = Body(5.0, embed=True)):
        s = _sesion(id_)
        bng._contar(s)
        s.salida += int(gb * 1e9)
        return s.resumen()

    @app.post("/sesiones/{id_}/cerrar")
    async def cerrar(id_: str, causa: str = Body("User-Request", embed=True)):
        s = _sesion(id_)
        await bng.cerrar(s, causa)
        return {"cerrada": s.id}

    @app.post("/conectar")
    async def conectar(cuenta: str = Body(..., embed=True)):
        casa = bng.casas.get(cuenta)
        if casa is None:
            raise HTTPException(404, f"{cuenta} no es una casa de {bng.nombre}")
        bng.sin_luz.discard(cuenta)
        s = await bng.conectar(casa)
        return s.resumen() if s else {"sesion": None, "nota": "sin sesión (ya tenía una, o RADIUS la rechazó)"}

    @app.post("/interim")
    async def interim():
        for s in list(bng.sesiones.values()):
            await bng.contabilidad(s, "Interim-Update")
        return {"interim_enviados": len(bng.sesiones)}

    @app.post("/cortar-luz")
    async def cortar_luz(casas: int | None = Body(None, embed=True), sin_stop: bool = Body(False, embed=True)):
        return {"sesiones_cortadas": await bng.cortar_luz(casas, sin_stop)}

    @app.post("/volver-luz")
    async def volver_luz(dispersion: float = Body(0.0, embed=True)):
        return {"casas_que_piden_sesion": await bng.volver_luz(dispersion)}

    @app.post("/reiniciar")
    async def reiniciar(accounting_on: bool = Body(True, embed=True)):
        return {"sesiones_perdidas": await bng.reiniciar(accounting_on)}

    @app.post("/ocupado")
    def ocupado(probabilidad: float = Body(..., embed=True)):
        bng.ocupado = max(0.0, min(1.0, probabilidad))
        return {"ocupado": bng.ocupado}

    @app.get("/config")
    def config():
        return bng.config

    @app.get("/config/texto")
    def config_texto():
        return {"texto": render_cfg.render(bng.config)}

    @app.post("/config/a-mano")
    def a_mano(ruta: str = Body(..., embed=True), valor=Body(..., embed=True)):
        """Un cambio hecho por consola, sin pasar por el repositorio: así nace la deriva."""
        nueva = copy.deepcopy(bng.config)
        partes = ruta.strip("/").split("/")
        nodo = nueva
        try:
            while len(partes) > 1:
                p = partes.pop(0)
                if isinstance(nodo.get(p), list):  # lista: el siguiente trozo es la clave del elemento
                    clave = partes.pop(0)
                    elemento = next((e for e in nodo[p] if str(e.get("nombre")) == clave), None)
                    if elemento is None:
                        elemento = {"nombre": clave}
                        nodo[p].append(elemento)
                    nodo = elemento
                else:
                    nodo = nodo.setdefault(p, {})
            if valor is None:
                nodo.pop(partes[0], None)
            else:
                nodo[partes[0]] = valor
        except (AttributeError, IndexError) as e:
            raise HTTPException(400, f"ruta inválida: {ruta} ({e})") from None
        bng.aplicar_config(nueva)
        bng.decir(f"cambio A MANO por consola: {ruta} = {valor!r} (el repositorio no se enteró)")
        return {"ok": True}

    @app.post("/netconf/cortar")
    def netconf_cortar():
        n = len(bng.netconf_conexiones)
        for conexion in list(bng.netconf_conexiones.values()):
            conexion.abort()
        return {"sesiones_netconf_cortadas": n}

    return app
