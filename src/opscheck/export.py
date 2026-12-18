"""Exportación del informe de un lote (sesión 3).

Funciones puras sobre los modelos de dominio: CSV de problemas para
trabajar en hoja de cálculo y Markdown legible para pegar en un correo
o en un parte de incidencias. Sin dependencias externas.
"""

from __future__ import annotations

import csv
import io

from .models import Expedicion, Problema


def problemas_a_csv(problemas: list[Problema]) -> str:
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(["expedicion_id", "tipo", "severidad", "codigo", "mensaje"])
    for p in problemas:
        escritor.writerow([
            p.expedicion_id,
            "incidencia" if p.es_incidencia else "validacion",
            p.severidad.value,
            p.codigo,
            p.mensaje,
        ])
    return salida.getvalue()


def informe_markdown(
    *,
    lote_id: int | None,
    expediciones: list[Expedicion],
    problemas: list[Problema],
) -> str:
    errores = [p for p in problemas if not p.es_incidencia]
    incidencias = [p for p in problemas if p.es_incidencia]
    altas = [p for p in incidencias if p.severidad.value == "alta"]
    lineas = [
        "# OpsCheck — informe de lote",
        "",
        f"- Lote: {lote_id if lote_id is not None else 'sin lote'}",
        f"- Expediciones: {len(expediciones)}",
        f"- Errores de validación: {len(errores)}",
        f"- Incidencias operativas: {len(incidencias)} ({len(altas)} altas)",
        "",
    ]
    for titulo, grupo in (("Incidencias operativas", incidencias),
                          ("Errores de validación", errores)):
        lineas.append(f"## {titulo}")
        lineas.append("")
        if not grupo:
            lineas.append("Ninguna.")
        else:
            lineas.append("| Expedición | Severidad | Código | Mensaje |")
            lineas.append("|---|---|---|---|")
            for p in grupo:
                mensaje = p.mensaje.replace("|", "\\|")
                lineas.append(
                    f"| {p.expedicion_id} | {p.severidad.value} | {p.codigo} | {mensaje} |"
                )
        lineas.append("")
    lineas.append("_Datos sintéticos de proyecto personal; sin datos reales._")
    return "\n".join(lineas) + "\n"
