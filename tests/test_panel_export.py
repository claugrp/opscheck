"""Sesión 3: panel servido por la API y exportación CSV/Markdown."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from opscheck.api import create_app
from opscheck.export import informe_markdown, problemas_a_csv
from opscheck.models import Problema, Severidad

CSV_EJEMPLO = Path(__file__).parent.parent / "data" / "expediciones_ejemplo.csv"
HOY = "2026-12-18"


@pytest.fixture()
def cliente(tmp_path):
    return TestClient(create_app(tmp_path / "opscheck-test.db"))


def importar_ejemplo(cliente):
    with CSV_EJEMPLO.open("rb") as fh:
        return cliente.post(
            f"/importaciones?hoy={HOY}",
            files={"fichero": ("expediciones_ejemplo.csv", fh, "text/csv")},
        )


def test_panel_se_sirve_en_raiz(cliente):
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "text/html" in respuesta.headers["content-type"]
    assert "OpsCheck" in respuesta.text
    assert 'id="tabla-problemas"' in respuesta.text


def test_exportar_problemas_csv_con_filtro(cliente):
    importar_ejemplo(cliente)
    respuesta = cliente.get(
        "/exportaciones/problemas.csv",
        params={"tipo": "incidencia", "severidad": "alta"},
    )
    assert respuesta.status_code == 200
    assert "attachment" in respuesta.headers["content-disposition"]
    lineas = respuesta.text.strip().splitlines()
    assert lineas[0] == "expedicion_id,tipo,severidad,codigo,mensaje"
    assert len(lineas) == 3  # cabecera + 2 incidencias altas
    assert "expedicion_vencida" in respuesta.text
    assert "sin_transportista" in respuesta.text


def test_exportar_informe_markdown(cliente):
    importar_ejemplo(cliente)
    respuesta = cliente.get("/exportaciones/informe.md")
    assert respuesta.status_code == 200
    assert "# OpsCheck — informe de lote" in respuesta.text
    assert "- Expediciones: 7" in respuesta.text
    assert "- Incidencias operativas: 4 (2 altas)" in respuesta.text


def test_exportaciones_sin_lote_no_explotan(cliente):
    csv_vacio = cliente.get("/exportaciones/problemas.csv")
    assert csv_vacio.status_code == 200
    assert csv_vacio.text.strip() == "expedicion_id,tipo,severidad,codigo,mensaje"
    informe = cliente.get("/exportaciones/informe.md")
    assert informe.status_code == 200
    assert "sin lote" in informe.text


def test_funciones_puras_de_exportacion():
    problema = Problema("EXP-1", "sin_transportista", Severidad.ALTA,
                        "Sin transportista | revisar", es_incidencia=True)
    assert "EXP-1,incidencia,alta,sin_transportista" in problemas_a_csv([problema])
    informe = informe_markdown(lote_id=3, expediciones=[], problemas=[problema])
    assert "Sin transportista \\| revisar" in informe
