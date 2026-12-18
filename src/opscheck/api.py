"""API FastAPI de OpsCheck (sesión 2).

Arranque local:
    PYTHONPATH=src uvicorn opscheck.api:app --reload
La base SQLite se crea en OPSCHECK_DB o, por defecto, opscheck.db.
Sin autenticación: es una herramienta personal local, no un servicio
expuesto (ver limitaciones en el README).
"""

from __future__ import annotations

import os
from datetime import date
from enum import Enum
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

from . import db
from .export import informe_markdown, problemas_a_csv
from .importer import importar_csv_bytes
from .models import ResultadoImportacion, Severidad
from .rules import detectar_incidencias, validar
from .schemas import ExpedicionIn, ExpedicionOut, ImportacionOut, ProblemaOut, ResumenOut


class TipoProblema(str, Enum):
    VALIDACION = "validacion"
    INCIDENCIA = "incidencia"


def _resumen(conn, lote_id: int | None) -> ResumenOut:
    if lote_id is None:
        return ResumenOut(lote_id=None, expediciones=0, errores_validacion=0,
                          incidencias=0, incidencias_altas=0)
    problemas = db.listar_problemas(conn, lote_id)
    incidencias = [p for p in problemas if p.es_incidencia]
    return ResumenOut(
        lote_id=lote_id,
        expediciones=len(db.listar_expediciones(conn, lote_id)),
        errores_validacion=len(problemas) - len(incidencias),
        incidencias=len(incidencias),
        incidencias_altas=sum(1 for p in incidencias if p.severidad is Severidad.ALTA),
    )


def create_app(ruta_db: str | Path | None = None) -> FastAPI:
    ruta = ruta_db or os.environ.get("OPSCHECK_DB", "opscheck.db")
    app = FastAPI(title="OpsCheck", version="0.3.0",
                  description="Control de expediciones e incidencias (datos sintéticos).")

    def conexion():
        return db.conectar(ruta)

    @app.get("/salud")
    def salud() -> dict[str, str]:
        return {"estado": "ok"}

    @app.post("/importaciones", response_model=ImportacionOut, status_code=201)
    async def importar(
        fichero: UploadFile = File(...),
        hoy: date | None = Query(default=None, description="Fecha de referencia AAAA-MM-DD"),
    ) -> ImportacionOut:
        if not (fichero.filename or "").lower().endswith(".csv"):
            raise HTTPException(status_code=400, detail="Se espera un fichero .csv")
        referencia = hoy or date.today()
        resultado = importar_csv_bytes(await fichero.read(), hoy=referencia)
        if not resultado.expediciones:
            raise HTTPException(status_code=400, detail="El CSV no contiene filas de datos")
        conn = conexion()
        try:
            lote_id = db.guardar_lote(conn, resultado, origen=fichero.filename or "csv",
                                      fecha_referencia=referencia)
            resumen = _resumen(conn, lote_id)
        finally:
            conn.close()
        return ImportacionOut(
            **resumen.model_dump(),
            problemas=[ProblemaOut.desde_dominio(p) for p in resultado.problemas],
        )

    @app.post("/expediciones", response_model=ImportacionOut, status_code=201)
    def crear_expedicion(
        entrada: ExpedicionIn,
        hoy: date | None = Query(default=None, description="Fecha de referencia AAAA-MM-DD"),
    ) -> ImportacionOut:
        """Alta individual estricta: Pydantic valida la forma (422 si no);
        las reglas de dominio detectan incidencias y duplicados contra
        el último lote guardado."""
        referencia = hoy or date.today()
        exp = entrada.a_dominio()
        conn = conexion()
        try:
            ultimo = db.ultimo_lote(conn)
            ids_vistos = (
                {e.id for e in db.listar_expediciones(conn, ultimo)} if ultimo else set()
            )
            resultado = ResultadoImportacion(expediciones=[exp])
            resultado.problemas.extend(validar(exp, ids_vistos))
            resultado.problemas.extend(detectar_incidencias(exp, referencia))
            lote_id = db.guardar_lote(conn, resultado, origen="alta-individual",
                                      fecha_referencia=referencia)
            resumen = _resumen(conn, lote_id)
        finally:
            conn.close()
        return ImportacionOut(
            **resumen.model_dump(),
            problemas=[ProblemaOut.desde_dominio(p) for p in resultado.problemas],
        )

    @app.get("/resumen", response_model=ResumenOut)
    def resumen(lote: int | None = Query(default=None)) -> ResumenOut:
        conn = conexion()
        try:
            return _resumen(conn, lote if lote is not None else db.ultimo_lote(conn))
        finally:
            conn.close()

    @app.get("/expediciones", response_model=list[ExpedicionOut])
    def expediciones(lote: int | None = Query(default=None)) -> list[ExpedicionOut]:
        conn = conexion()
        try:
            lote_id = lote if lote is not None else db.ultimo_lote(conn)
            if lote_id is None:
                return []
            return [ExpedicionOut.desde_dominio(e)
                    for e in db.listar_expediciones(conn, lote_id)]
        finally:
            conn.close()

    @app.get("/problemas", response_model=list[ProblemaOut])
    def problemas(
        lote: int | None = Query(default=None),
        tipo: TipoProblema | None = Query(default=None),
        severidad: Severidad | None = Query(default=None),
        codigo: str | None = Query(default=None),
    ) -> list[ProblemaOut]:
        conn = conexion()
        try:
            lote_id = lote if lote is not None else db.ultimo_lote(conn)
            if lote_id is None:
                return []
            es_incidencia = None
            if tipo is TipoProblema.INCIDENCIA:
                es_incidencia = True
            elif tipo is TipoProblema.VALIDACION:
                es_incidencia = False
            return [
                ProblemaOut.desde_dominio(p)
                for p in db.listar_problemas(
                    conn, lote_id, es_incidencia=es_incidencia,
                    severidad=severidad, codigo=codigo,
                )
            ]
        finally:
            conn.close()


    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def panel() -> HTMLResponse:
        """Panel mínimo (sesión 3): HTML+JS sin framework, servido por la API."""
        ruta_panel = Path(__file__).with_name("panel.html")
        return HTMLResponse(ruta_panel.read_text(encoding="utf-8"))

    def _lote_y_datos(lote: int | None):
        conn = conexion()
        try:
            lote_id = lote if lote is not None else db.ultimo_lote(conn)
            if lote_id is None:
                return None, [], []
            return (lote_id, db.listar_expediciones(conn, lote_id),
                    db.listar_problemas(conn, lote_id))
        finally:
            conn.close()

    @app.get("/exportaciones/problemas.csv")
    def exportar_problemas_csv(
        lote: int | None = Query(default=None),
        tipo: TipoProblema | None = Query(default=None),
        severidad: Severidad | None = Query(default=None),
    ) -> Response:
        lote_id, _exp, problemas_lote = _lote_y_datos(lote)
        if tipo is not None:
            quiere = tipo is TipoProblema.INCIDENCIA
            problemas_lote = [p for p in problemas_lote if p.es_incidencia is quiere]
        if severidad is not None:
            problemas_lote = [p for p in problemas_lote if p.severidad is severidad]
        nombre = f"opscheck-problemas-lote-{lote_id or 'vacio'}.csv"
        return Response(
            problemas_a_csv(problemas_lote), media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
        )

    @app.get("/exportaciones/informe.md")
    def exportar_informe_md(lote: int | None = Query(default=None)) -> Response:
        lote_id, expediciones_lote, problemas_lote = _lote_y_datos(lote)
        nombre = f"opscheck-informe-lote-{lote_id or 'vacio'}.md"
        return PlainTextResponse(
            informe_markdown(lote_id=lote_id, expediciones=expediciones_lote,
                             problemas=problemas_lote),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
        )

    return app


app = create_app()
