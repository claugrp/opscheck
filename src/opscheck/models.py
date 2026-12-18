"""Modelos de dominio de OpsCheck (sesión 1, sin dependencias externas)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


class Severidad(str, Enum):
    ALTA = "alta"
    MEDIA = "media"
    BAJA = "baja"


@dataclass(frozen=True)
class Expedicion:
    id: str
    cliente: str
    fecha_pedido: date | None
    fecha_prevista: date | None
    transportista: str
    unidades_pedidas: int | None
    unidades_preparadas: int | None
    ventana_entrega: str


@dataclass(frozen=True)
class Problema:
    """Error de validación o incidencia operativa detectada en una fila."""

    expedicion_id: str
    codigo: str
    severidad: Severidad
    mensaje: str
    es_incidencia: bool = False


@dataclass
class ResultadoImportacion:
    expediciones: list[Expedicion] = field(default_factory=list)
    problemas: list[Problema] = field(default_factory=list)

    @property
    def errores_validacion(self) -> list[Problema]:
        return [p for p in self.problemas if not p.es_incidencia]

    @property
    def incidencias(self) -> list[Problema]:
        return [p for p in self.problemas if p.es_incidencia]
