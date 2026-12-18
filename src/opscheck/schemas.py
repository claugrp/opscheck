"""Esquemas Pydantic de la frontera de la API.

Dos caminos de entrada, dos niveles de exigencia, a propósito:
- Alta individual (POST /expediciones): Pydantic rechaza lo mal formado
  con 422 antes de que llegue a las reglas de dominio.
- Importación CSV (POST /importaciones): tolerante, como en la sesión 1;
  las filas malas se guardan y aparecen como errores de validación,
  porque en operaciones el fichero de origen casi nunca viene limpio.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from .models import Expedicion, Problema, Severidad


class ExpedicionIn(BaseModel):
    id: str = Field(min_length=1)
    cliente: str = Field(min_length=1)
    fecha_pedido: date
    fecha_prevista: date
    transportista: str = ""
    unidades_pedidas: int = Field(gt=0)
    unidades_preparadas: int = Field(ge=0)
    ventana_entrega: str = ""

    def a_dominio(self) -> Expedicion:
        return Expedicion(
            id=self.id.strip(),
            cliente=self.cliente.strip(),
            fecha_pedido=self.fecha_pedido,
            fecha_prevista=self.fecha_prevista,
            transportista=self.transportista.strip(),
            unidades_pedidas=self.unidades_pedidas,
            unidades_preparadas=self.unidades_preparadas,
            ventana_entrega=self.ventana_entrega.strip(),
        )


class ExpedicionOut(BaseModel):
    id: str
    cliente: str
    fecha_pedido: date | None
    fecha_prevista: date | None
    transportista: str
    unidades_pedidas: int | None
    unidades_preparadas: int | None
    ventana_entrega: str

    @classmethod
    def desde_dominio(cls, e: Expedicion) -> "ExpedicionOut":
        return cls(**e.__dict__)


class ProblemaOut(BaseModel):
    expedicion_id: str
    codigo: str
    severidad: Severidad
    mensaje: str
    es_incidencia: bool

    @classmethod
    def desde_dominio(cls, p: Problema) -> "ProblemaOut":
        return cls(
            expedicion_id=p.expedicion_id,
            codigo=p.codigo,
            severidad=p.severidad,
            mensaje=p.mensaje,
            es_incidencia=p.es_incidencia,
        )


class ResumenOut(BaseModel):
    lote_id: int | None
    expediciones: int
    errores_validacion: int
    incidencias: int
    incidencias_altas: int


class ImportacionOut(ResumenOut):
    problemas: list[ProblemaOut]
