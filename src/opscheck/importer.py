"""Importación CSV tolerante a filas defectuosas: nunca tumba el lote entero."""

from __future__ import annotations

import csv
import io
from datetime import date
from pathlib import Path
from typing import TextIO

from .models import Expedicion, ResultadoImportacion
from .rules import detectar_incidencias, validar

CAMPOS = [
    "id",
    "cliente",
    "fecha_pedido",
    "fecha_prevista",
    "transportista",
    "unidades_pedidas",
    "unidades_preparadas",
    "ventana_entrega",
]


def _fecha(valor: str) -> date | None:
    try:
        return date.fromisoformat((valor or "").strip())
    except ValueError:
        return None


def _entero(valor: str) -> int | None:
    try:
        return int((valor or "").strip())
    except ValueError:
        return None


def importar_csv(ruta: str | Path, hoy: date | None = None) -> ResultadoImportacion:
    with Path(ruta).open(newline="", encoding="utf-8-sig") as fh:
        return importar_csv_stream(fh, hoy=hoy)


def importar_csv_bytes(datos: bytes, hoy: date | None = None) -> ResultadoImportacion:
    texto = datos.decode("utf-8-sig", errors="replace")
    return importar_csv_stream(io.StringIO(texto), hoy=hoy)


def importar_csv_stream(fh: TextIO, hoy: date | None = None) -> ResultadoImportacion:
    hoy = hoy or date.today()
    resultado = ResultadoImportacion()
    ids_vistos: set[str] = set()

    lector = csv.DictReader(fh)
    for fila in lector:
        exp = Expedicion(
            id=(fila.get("id") or "").strip(),
            cliente=(fila.get("cliente") or "").strip(),
            fecha_pedido=_fecha(fila.get("fecha_pedido") or ""),
            fecha_prevista=_fecha(fila.get("fecha_prevista") or ""),
            transportista=(fila.get("transportista") or "").strip(),
            unidades_pedidas=_entero(fila.get("unidades_pedidas") or ""),
            unidades_preparadas=_entero(fila.get("unidades_preparadas") or ""),
            ventana_entrega=(fila.get("ventana_entrega") or "").strip(),
        )
        resultado.expediciones.append(exp)
        resultado.problemas.extend(validar(exp, ids_vistos))
        resultado.problemas.extend(detectar_incidencias(exp, hoy))
    return resultado
