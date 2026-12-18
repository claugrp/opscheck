from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from opscheck.api import create_app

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


def test_salud_y_resumen_vacio(cliente):
    assert cliente.get("/salud").json() == {"estado": "ok"}
    resumen = cliente.get("/resumen").json()
    assert resumen["lote_id"] is None
    assert resumen["expediciones"] == 0
    assert cliente.get("/problemas").json() == []


def test_importacion_persiste_y_resume(cliente):
    respuesta = importar_ejemplo(cliente)
    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["expediciones"] == 7
    assert datos["errores_validacion"] == 7
    assert datos["incidencias"] == 4
    assert datos["incidencias_altas"] == 2

    # Persiste: una consulta posterior ve el mismo lote sin reimportar.
    resumen = cliente.get("/resumen").json()
    assert resumen["lote_id"] == datos["lote_id"]
    assert len(cliente.get("/expediciones").json()) == 7


def test_filtros_de_problemas(cliente):
    importar_ejemplo(cliente)
    incidencias = cliente.get("/problemas", params={"tipo": "incidencia"}).json()
    assert len(incidencias) == 4
    assert all(p["es_incidencia"] for p in incidencias)

    altas = cliente.get(
        "/problemas", params={"tipo": "incidencia", "severidad": "alta"}
    ).json()
    assert {p["codigo"] for p in altas} == {"expedicion_vencida", "sin_transportista"}

    duplicados = cliente.get("/problemas", params={"codigo": "id_duplicado"}).json()
    assert len(duplicados) == 1
    assert duplicados[0]["expedicion_id"] == "EXP-004"


def test_importacion_rechaza_no_csv_y_vacio(cliente):
    respuesta = cliente.post(
        "/importaciones", files={"fichero": ("notas.txt", b"hola", "text/plain")}
    )
    assert respuesta.status_code == 400

    cabecera = b"id,cliente,fecha_pedido,fecha_prevista,transportista,unidades_pedidas,unidades_preparadas,ventana_entrega\n"
    respuesta = cliente.post(
        "/importaciones", files={"fichero": ("vacio.csv", cabecera, "text/csv")}
    )
    assert respuesta.status_code == 400


def test_alta_individual_pydantic_rechaza_mal_formado(cliente):
    respuesta = cliente.post(
        "/expediciones",
        json={
            "id": "EXP-200",
            "cliente": "Cliente Sintético",
            "fecha_pedido": "no-es-fecha",
            "fecha_prevista": "2026-12-20",
            "unidades_pedidas": 0,
            "unidades_preparadas": -1,
        },
    )
    assert respuesta.status_code == 422


def test_alta_individual_detecta_incidencia_y_duplicado(cliente):
    importar_ejemplo(cliente)
    respuesta = cliente.post(
        f"/expediciones?hoy={HOY}",
        json={
            "id": "EXP-001",  # ya existe en el último lote
            "cliente": "Cliente Sintético A",
            "fecha_pedido": "2026-12-15",
            "fecha_prevista": "2026-12-17",
            "transportista": "",
            "unidades_pedidas": 10,
            "unidades_preparadas": 4,
            "ventana_entrega": "",
        },
    )
    assert respuesta.status_code == 201
    codigos = {p["codigo"] for p in respuesta.json()["problemas"]}
    assert {"id_duplicado", "expedicion_vencida", "sin_transportista",
            "sin_ventana_entrega"} <= codigos
