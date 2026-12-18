"""Persistencia SQLite (biblioteca estándar) de lotes importados.

Cada importación CSV crea un lote; las expediciones y problemas quedan
guardados con su lote para poder consultarlos y filtrarlos después.
SQLite es suficiente para un proyecto personal local; en producción
esto sería PostgreSQL (ver limitaciones en el README).
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path

from .models import Expedicion, Problema, ResultadoImportacion, Severidad

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS lotes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    origen TEXT NOT NULL,
    fecha_referencia TEXT NOT NULL,
    creado_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS expediciones (
    fila INTEGER PRIMARY KEY AUTOINCREMENT,
    lote_id INTEGER NOT NULL REFERENCES lotes(id),
    id TEXT NOT NULL,
    cliente TEXT NOT NULL,
    fecha_pedido TEXT,
    fecha_prevista TEXT,
    transportista TEXT NOT NULL,
    unidades_pedidas INTEGER,
    unidades_preparadas INTEGER,
    ventana_entrega TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS problemas (
    fila INTEGER PRIMARY KEY AUTOINCREMENT,
    lote_id INTEGER NOT NULL REFERENCES lotes(id),
    expedicion_id TEXT NOT NULL,
    codigo TEXT NOT NULL,
    severidad TEXT NOT NULL,
    mensaje TEXT NOT NULL,
    es_incidencia INTEGER NOT NULL
);
"""


def conectar(ruta: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(ruta))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(_ESQUEMA)
    return conn


def guardar_lote(
    conn: sqlite3.Connection,
    resultado: ResultadoImportacion,
    *,
    origen: str,
    fecha_referencia: date,
) -> int:
    """Guarda un resultado de importación como lote nuevo y devuelve su id."""
    cur = conn.execute(
        "INSERT INTO lotes (origen, fecha_referencia, creado_en) VALUES (?, ?, ?)",
        (origen, fecha_referencia.isoformat(), datetime.now(timezone.utc).isoformat()),
    )
    lote_id = int(cur.lastrowid)
    conn.executemany(
        "INSERT INTO expediciones (lote_id, id, cliente, fecha_pedido, fecha_prevista,"
        " transportista, unidades_pedidas, unidades_preparadas, ventana_entrega)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                lote_id,
                e.id,
                e.cliente,
                e.fecha_pedido.isoformat() if e.fecha_pedido else None,
                e.fecha_prevista.isoformat() if e.fecha_prevista else None,
                e.transportista,
                e.unidades_pedidas,
                e.unidades_preparadas,
                e.ventana_entrega,
            )
            for e in resultado.expediciones
        ],
    )
    conn.executemany(
        "INSERT INTO problemas (lote_id, expedicion_id, codigo, severidad, mensaje, es_incidencia)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [
            (lote_id, p.expedicion_id, p.codigo, p.severidad.value, p.mensaje, int(p.es_incidencia))
            for p in resultado.problemas
        ],
    )
    conn.commit()
    return lote_id


def ultimo_lote(conn: sqlite3.Connection) -> int | None:
    fila = conn.execute("SELECT MAX(id) AS id FROM lotes").fetchone()
    return fila["id"] if fila else None


def listar_expediciones(conn: sqlite3.Connection, lote_id: int) -> list[Expedicion]:
    filas = conn.execute(
        "SELECT * FROM expediciones WHERE lote_id = ? ORDER BY fila", (lote_id,)
    ).fetchall()
    return [
        Expedicion(
            id=f["id"],
            cliente=f["cliente"],
            fecha_pedido=date.fromisoformat(f["fecha_pedido"]) if f["fecha_pedido"] else None,
            fecha_prevista=date.fromisoformat(f["fecha_prevista"]) if f["fecha_prevista"] else None,
            transportista=f["transportista"],
            unidades_pedidas=f["unidades_pedidas"],
            unidades_preparadas=f["unidades_preparadas"],
            ventana_entrega=f["ventana_entrega"],
        )
        for f in filas
    ]


def listar_problemas(
    conn: sqlite3.Connection,
    lote_id: int,
    *,
    es_incidencia: bool | None = None,
    severidad: Severidad | None = None,
    codigo: str | None = None,
) -> list[Problema]:
    sql = "SELECT * FROM problemas WHERE lote_id = ?"
    params: list[object] = [lote_id]
    if es_incidencia is not None:
        sql += " AND es_incidencia = ?"
        params.append(int(es_incidencia))
    if severidad is not None:
        sql += " AND severidad = ?"
        params.append(severidad.value)
    if codigo:
        sql += " AND codigo = ?"
        params.append(codigo)
    sql += " ORDER BY fila"
    filas = conn.execute(sql, params).fetchall()
    return [
        Problema(
            expedicion_id=f["expedicion_id"],
            codigo=f["codigo"],
            severidad=Severidad(f["severidad"]),
            mensaje=f["mensaje"],
            es_incidencia=bool(f["es_incidencia"]),
        )
        for f in filas
    ]
