"""Recibir una orden del negocio: validar, guardar, cambiar la base y encolar el cambio de la sesión (capítulo 08).

El orden de los pasos importa: PRIMERO la base y DESPUÉS la sesión.
- Si la base cambia y el CoA falla, la sesión queda vieja un rato, pero el
  próximo Access-Request (o la reconciliación) la arregla: nada se pierde.
- Si se mandara el CoA primero y la base fallara, el próximo Access-Request
  le devolvería al cliente el estado viejo: el cambio se perdería.

La misma orden dos veces es UNA sola orden: el BSS manda un Idempotency-Key y,
si llega otra vez, se responde exactamente lo mismo que la primera vez sin
volver a hacer nada. Si llega una orden emitida ANTES que otra ya aplicada para
el mismo cliente (una orden atrasada), se rechaza.
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime

from radius_servidor import base, estados

TIPOS = {
    # tipo de orden -> evento de la máquina de estados (None = no cambia el estado)
    "cortar": "mora",
    "reconectar": "pago",
    "cambiar-plan": None,
    "baja": "baja",
}


class OrdenInvalida(ValueError):
    def __init__(self, codigo: int, mensaje: str):
        super().__init__(mensaje)
        self.codigo, self.mensaje = codigo, mensaje


def _huella(cuerpo: dict) -> str:
    return hashlib.sha256(json.dumps(cuerpo, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _emitida(texto) -> float | None:
    if not texto:
        return None
    if isinstance(texto, (int, float)):
        return float(texto)
    return datetime.fromisoformat(str(texto)).timestamp()


def recibir(con, clave: str, cuerpo: dict, sistema: str = "bss", usuario: str | None = None) -> tuple[int, dict, bool]:
    """Procesa POST /ordenes. Devuelve (código HTTP, respuesta, repetida)."""
    if not clave:
        raise OrdenInvalida(400, "falta el encabezado Idempotency-Key")
    con.execute("BEGIN IMMEDIATE")  # una orden a la vez: dos iguales al mismo tiempo no pasan las dos
    try:
        previa = con.execute("SELECT * FROM ordenes WHERE clave = ?", (clave,)).fetchone()
        if previa:
            con.execute("ROLLBACK")
            if json.loads(previa["cuerpo"]) != cuerpo:
                raise OrdenInvalida(422, f"la clave {clave} ya se usó con otro pedido (orden {previa['orden']})")
            return 200, json.loads(previa["respuesta"]), True

        tipo = cuerpo.get("tipo")
        if tipo not in TIPOS:
            raise OrdenInvalida(422, f"tipo {tipo!r}: debe ser uno de {', '.join(TIPOS)}")
        if not cuerpo.get("orden"):
            raise OrdenInvalida(422, "falta el número de orden (por ejemplo OS-80455)")
        s = base.buscar(con, str(cuerpo.get("cliente", "")))
        if s is None:
            raise OrdenInvalida(404, f"no existe el cliente {cuerpo.get('cliente')!r}")
        emitida = _emitida(cuerpo.get("emitida"))
        if emitida:
            ultima = con.execute("SELECT MAX(emitida) FROM ordenes WHERE cliente = ? AND estado != 'rechazada'",
                                 (s["cliente"],)).fetchone()[0]
            if ultima and emitida < ultima:
                raise OrdenInvalida(409, f"orden atrasada: ya se aplicó una orden de este cliente emitida "
                                         f"el {datetime.fromtimestamp(ultima):%Y-%m-%d %H:%M:%S}")

        antes = {"estado": s["estado"], "plan": s["plan"]}
        despues = dict(antes)
        evento = TIPOS[tipo]
        if evento:
            try:
                despues["estado"] = estados.siguiente(s["estado"], evento)
            except estados.TransicionInvalida as e:
                raise OrdenInvalida(409, str(e)) from None
        if tipo == "cambiar-plan":
            plan = cuerpo.get("plan")
            if plan not in base.planes(con) or plan == "SUSPENDIDO":
                raise OrdenInvalida(422, f"plan {plan!r} no existe")
            if s["estado"] == "baja":
                raise OrdenInvalida(409, "el cliente está dado de baja")
            despues["plan"] = plan

        # 1. La base (la copia operativa) y la auditoría, en la misma transacción.
        base.actualizar(con, s["cliente"], estado=despues["estado"], plan=despues["plan"])
        base.auditar(con, sistema, tipo, cliente=s["cliente"], orden=cuerpo["orden"], usuario=usuario,
                     antes=json.dumps(antes), despues=json.dumps(despues))
        # 2. El trabajo para la sesión: un CoA (o un Disconnect si es una baja).
        accion = "disconnect" if tipo == "baja" else "coa"
        ahora = time.time()
        respuesta = {"orden": cuerpo["orden"], "clave": clave, "cliente": s["cliente"], "nombre": s["nombre"],
                     "tipo": tipo, "antes": antes, "despues": despues, "estado": "encolada",
                     "seguimiento": f"/ordenes/{clave}"}
        con.execute("INSERT INTO ordenes (clave, orden, tipo, cliente, cuerpo, respuesta, estado, creada, actualizada, emitida) "
                    "VALUES (?, ?, ?, ?, ?, ?, 'encolada', ?, ?, ?)",
                    (clave, cuerpo["orden"], tipo, s["cliente"], json.dumps(cuerpo, ensure_ascii=False),
                     json.dumps(respuesta, ensure_ascii=False), ahora, ahora, emitida or ahora))
        con.execute("INSERT INTO cola (clave, cliente, accion, proximo, creado) VALUES (?, ?, ?, ?, ?)",
                    (clave, s["cliente"], accion, ahora, ahora))
        con.execute("COMMIT")
        return 202, respuesta, False
    except OrdenInvalida:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise


def consultar(con, clave: str) -> dict | None:
    o = con.execute("SELECT * FROM ordenes WHERE clave = ?", (clave,)).fetchone()
    if not o:
        return None
    trabajos = [dict(t) for t in con.execute("SELECT id, accion, estado, intentos, resultado FROM cola WHERE clave = ?", (clave,))]
    return {"orden": o["orden"], "clave": o["clave"], "tipo": o["tipo"], "cliente": o["cliente"], "estado": o["estado"],
            "detalle": o["detalle"], "creada": o["creada"], "actualizada": o["actualizada"], "trabajos": trabajos}
