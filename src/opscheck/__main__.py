"""Uso: python -m opscheck data/expediciones_ejemplo.csv [--hoy 2026-12-18]"""

from __future__ import annotations

import argparse
from datetime import date

from .importer import importar_csv


def main() -> int:
    parser = argparse.ArgumentParser(description="Informe de validación e incidencias de expediciones.")
    parser.add_argument("csv", help="Ruta del CSV de expediciones")
    parser.add_argument("--hoy", type=date.fromisoformat, default=None, help="Fecha de referencia AAAA-MM-DD")
    args = parser.parse_args()

    resultado = importar_csv(args.csv, hoy=args.hoy)
    print(f"Expediciones leídas: {len(resultado.expediciones)}")
    print(f"Errores de validación: {len(resultado.errores_validacion)}")
    print(f"Incidencias operativas: {len(resultado.incidencias)}")
    for p in resultado.problemas:
        tipo = "INCIDENCIA" if p.es_incidencia else "VALIDACIÓN"
        print(f"[{tipo}][{p.severidad.value}] {p.expedicion_id} {p.codigo}: {p.mensaje}")
    return 1 if resultado.errores_validacion else 0


if __name__ == "__main__":
    raise SystemExit(main())
