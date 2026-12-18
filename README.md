# OpsCheck

Herramienta interna de control de expediciones e incidencias. Proyecto personal en desarrollo, con datos sintéticos; no se ha usado en ninguna empresa y no contiene datos reales.

La idea viene de un problema operativo concreto: antes de expedir, alguien tiene que detectar qué pedidos están vencidos, cuáles no tienen transportista, dónde falta mercancía por preparar y qué clientes no tienen ventana de entrega. OpsCheck separa dos cosas que suelen mezclarse:

- **Errores de validación**: el dato está mal (duplicados, campos vacíos, fechas imposibles o incoherentes, cantidades negativas). No se puede confiar en la fila.
- **Incidencias operativas**: el dato es válido, pero hay un problema que atender (expedición vencida e incompleta, sin transportista, diferencia pedido/preparado, sin ventana de entrega).

![Panel de OpsCheck con el resumen del lote de ejemplo](docs/capturas/panel-resumen.png)

## Estado

Hecho:

- Importación CSV tolerante a filas defectuosas: una fila mala no tumba el lote.
- Reglas de validación e incidencias con severidad (alta/media).
- CSV de ejemplo sintético con casos de cada regla.
- CLI mínima de informe.
- API FastAPI con Pydantic en la frontera y persistencia SQLite por lotes
  (`src/opscheck/api.py`, `schemas.py`, `db.py`).
- Tests de reglas, importación, API, panel y exportación (`tests/`, 17 tests).
- Panel web mínimo servido por la propia API en `GET /` (HTML+JS sin
  framework): resumen, importación CSV, filtros por tipo/severidad y
  tablas de problemas y expediciones.
- Exportación del lote: `GET /exportaciones/problemas.csv` (con los
  mismos filtros) y `GET /exportaciones/informe.md`.
- Docker: `Dockerfile` + `compose.yaml` (SQLite en volumen `/data`).
- Captura de resumen en `docs/capturas/panel-resumen.png`, generada
  desde los datos reales del CSV de ejemplo (`scripts/generar_captura.py`).

El núcleo de reglas sigue sin dependencias externas; FastAPI/Pydantic
solo viven en la capa de API.

## Uso

```bash
cd opscheck
PYTHONPATH=src python -m opscheck data/expediciones_ejemplo.csv --hoy 2026-12-18
```

El código de salida es `1` si hay errores de validación y `0` si solo hay incidencias o ninguna.

Tests:

```bash
python -m pytest
```

## API (sesión 2)

```bash
pip install -e ".[dev]"
PYTHONPATH=src uvicorn opscheck.api:app --reload
# documentación interactiva en http://127.0.0.1:8000/docs
```

La base SQLite se crea en `opscheck.db` (o en la ruta de `OPSCHECK_DB`).

| Endpoint | Qué hace |
|---|---|
| `GET /salud` | Estado del servicio |
| `POST /importaciones?hoy=AAAA-MM-DD` | Sube un CSV, lo persiste como lote y devuelve resumen + problemas |
| `POST /expediciones?hoy=AAAA-MM-DD` | Alta individual JSON validada por Pydantic (422 si está mal formada) |
| `GET /resumen` | Conteos del último lote (o `?lote=N`) |
| `GET /expediciones` | Expediciones del lote |
| `GET /problemas?tipo=incidencia&severidad=alta&codigo=...` | Problemas con filtros |
| `GET /` | Panel web mínimo |
| `GET /exportaciones/problemas.csv` | Descarga CSV de problemas (filtros tipo/severidad) |
| `GET /exportaciones/informe.md` | Descarga informe Markdown del lote |

Con Docker:

```bash
docker compose up --build
# panel en http://127.0.0.1:8000/
```

Dos niveles de exigencia a propósito: el alta individual rechaza lo
mal formado en la frontera; la importación CSV es tolerante y reporta
las filas malas como errores de validación, porque el fichero de
origen en operaciones casi nunca viene limpio.

## Formato del CSV

`id, cliente, fecha_pedido, fecha_prevista, transportista, unidades_pedidas, unidades_preparadas, ventana_entrega`

Fechas en formato `AAAA-MM-DD`. Ver `data/expediciones_ejemplo.csv`.

## Siguientes sesiones (plan, no hecho)

Solo si aporta: importación Excel, resolución de incidencias con
registro de quién y cuándo, y avisos.

## Limitaciones honestas

- No hay autenticación: es una herramienta personal local, no un servicio expuesto. El panel no añade login fingido.
- Solo importa CSV; Excel queda para una sesión posterior.
- SQLite local; en producción harían falta autenticación, PostgreSQL, registro de quién resuelve cada incidencia y avisos. Nada de eso está fingido aquí.
