from datetime import date

from opscheck.importer import importar_csv
from opscheck.models import Expedicion
from opscheck.rules import detectar_incidencias, validar

HOY = date(2026, 12, 18)


def exp(**kwargs) -> Expedicion:
    base = dict(
        id="EXP-100",
        cliente="Cliente Sintético",
        fecha_pedido=date(2026, 12, 15),
        fecha_prevista=date(2026, 12, 20),
        transportista="Transportes Ejemplo",
        unidades_pedidas=10,
        unidades_preparadas=10,
        ventana_entrega="09:00-13:00",
    )
    base.update(kwargs)
    return Expedicion(**base)


def codigos(problemas):
    return {p.codigo for p in problemas}


def test_expedicion_correcta_sin_problemas():
    e = exp()
    assert validar(e, set()) == []
    assert detectar_incidencias(e, HOY) == []


def test_duplicado_y_campos_vacios():
    vistos = set()
    validar(exp(), vistos)
    assert "id_duplicado" in codigos(validar(exp(), vistos))
    assert "cliente_vacio" in codigos(validar(exp(cliente=""), set()))


def test_fechas_y_cantidades_invalidas():
    e = exp(
        fecha_pedido=date(2026, 12, 20),
        fecha_prevista=date(2026, 12, 19),
        unidades_pedidas=0,
        unidades_preparadas=-1,
    )
    assert {
        "fecha_prevista_anterior",
        "unidades_pedidas_invalidas",
        "unidades_preparadas_invalidas",
    } <= codigos(validar(e, set()))


def test_preparado_mayor_que_pedido():
    assert "preparado_mayor_que_pedido" in codigos(validar(exp(unidades_preparadas=11), set()))


def test_incidencias_operativas():
    vencida = exp(fecha_prevista=date(2026, 12, 17), unidades_preparadas=4)
    assert "expedicion_vencida" in codigos(detectar_incidencias(vencida, HOY))

    incompleta = exp(unidades_preparadas=4)
    assert "diferencia_pedido_preparado" in codigos(detectar_incidencias(incompleta, HOY))

    sin_asignar = exp(transportista="", ventana_entrega="")
    assert {"sin_transportista", "sin_ventana_entrega"} <= codigos(
        detectar_incidencias(sin_asignar, HOY)
    )


def test_importacion_csv_ejemplo(tmp_path):
    ruta = tmp_path / "expediciones.csv"
    ruta.write_text(
        "id,cliente,fecha_pedido,fecha_prevista,transportista,unidades_pedidas,unidades_preparadas,ventana_entrega\n"
        "EXP-1,Cliente A,2026-12-15,2026-12-17,Transporte,10,5,09:00-13:00\n"
        "EXP-1,Cliente A,fecha-mala,2026-12-20,,10,10,\n",
        encoding="utf-8",
    )
    resultado = importar_csv(ruta, hoy=HOY)
    assert len(resultado.expediciones) == 2
    assert {"id_duplicado", "fecha_pedido_invalida"} <= codigos(resultado.errores_validacion)
    assert {"expedicion_vencida", "sin_transportista", "sin_ventana_entrega"} <= codigos(
        resultado.incidencias
    )
