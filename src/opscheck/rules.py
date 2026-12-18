"""Reglas de validación e incidencias.

La separación es deliberada:
- Validación: el dato está mal formado o es incoherente (no se puede confiar en él).
- Incidencia: el dato es válido, pero operativamente hay un problema que atender.
"""

from __future__ import annotations

from datetime import date

from .models import Expedicion, Problema, Severidad


def validar(exp: Expedicion, ids_vistos: set[str]) -> list[Problema]:
    problemas: list[Problema] = []
    eid = exp.id or "(sin id)"

    if not exp.id:
        problemas.append(Problema(eid, "id_vacio", Severidad.ALTA, "Falta el id de expedición."))
    elif exp.id in ids_vistos:
        problemas.append(
            Problema(eid, "id_duplicado", Severidad.ALTA, f"Id duplicado: {exp.id}.")
        )
    if exp.id:
        ids_vistos.add(exp.id)

    if not exp.cliente:
        problemas.append(Problema(eid, "cliente_vacio", Severidad.ALTA, "Falta el cliente."))

    if exp.fecha_pedido is None:
        problemas.append(
            Problema(eid, "fecha_pedido_invalida", Severidad.ALTA, "Fecha de pedido ausente o inválida.")
        )
    if exp.fecha_prevista is None:
        problemas.append(
            Problema(eid, "fecha_prevista_invalida", Severidad.ALTA, "Fecha prevista ausente o inválida.")
        )
    if (
        exp.fecha_pedido is not None
        and exp.fecha_prevista is not None
        and exp.fecha_prevista < exp.fecha_pedido
    ):
        problemas.append(
            Problema(
                eid,
                "fecha_prevista_anterior",
                Severidad.ALTA,
                "La fecha prevista es anterior a la fecha de pedido.",
            )
        )

    if exp.unidades_pedidas is None or exp.unidades_pedidas <= 0:
        problemas.append(
            Problema(eid, "unidades_pedidas_invalidas", Severidad.ALTA, "Unidades pedidas debe ser mayor que 0.")
        )
    if exp.unidades_preparadas is None or exp.unidades_preparadas < 0:
        problemas.append(
            Problema(eid, "unidades_preparadas_invalidas", Severidad.ALTA, "Unidades preparadas no puede ser negativo.")
        )
    if (
        exp.unidades_pedidas is not None
        and exp.unidades_preparadas is not None
        and exp.unidades_preparadas > exp.unidades_pedidas
    ):
        problemas.append(
            Problema(
                eid,
                "preparado_mayor_que_pedido",
                Severidad.MEDIA,
                "Se ha preparado más de lo pedido; revisar antes de expedir.",
            )
        )
    return problemas


def detectar_incidencias(exp: Expedicion, hoy: date) -> list[Problema]:
    incidencias: list[Problema] = []
    eid = exp.id or "(sin id)"
    incompleta = (
        exp.unidades_pedidas is not None
        and exp.unidades_preparadas is not None
        and exp.unidades_preparadas < exp.unidades_pedidas
    )

    if exp.fecha_prevista is not None and exp.fecha_prevista < hoy and incompleta:
        incidencias.append(
            Problema(
                eid,
                "expedicion_vencida",
                Severidad.ALTA,
                f"Venció el {exp.fecha_prevista.isoformat()} y sigue incompleta.",
                es_incidencia=True,
            )
        )
    if not exp.transportista:
        incidencias.append(
            Problema(eid, "sin_transportista", Severidad.ALTA, "Sin transportista asignado.", es_incidencia=True)
        )
    if incompleta and exp.fecha_prevista is not None and exp.fecha_prevista >= hoy:
        faltan = (exp.unidades_pedidas or 0) - (exp.unidades_preparadas or 0)
        incidencias.append(
            Problema(
                eid,
                "diferencia_pedido_preparado",
                Severidad.MEDIA,
                f"Faltan {faltan} unidades por preparar.",
                es_incidencia=True,
            )
        )
    if not exp.ventana_entrega:
        incidencias.append(
            Problema(eid, "sin_ventana_entrega", Severidad.MEDIA, "Cliente sin ventana de entrega.", es_incidencia=True)
        )
    return incidencias
