#!/usr/bin/env python3
"""Amplia el boletín SOLO al imprimir, sin modificar calificaciones ni SQLite."""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import sys

MARKER = "/* === AJUSTE_IMPRESION_BOLETIN_A4_V1 === */"
CSS_PATH = Path(__file__).with_name("boletin_impresion_a4.css")
TEMPLATE = Path(__file__).resolve().parent.parent / "app" / "templates" / "grading" / "report_print.html"


def main() -> int:
    parser = argparse.ArgumentParser(description="Ajustar diseño de impresión de los boletines.")
    parser.add_argument("--aplicar", action="store_true", help="Insertar estilos de impresión (crea una copia .bak).")
    args = parser.parse_args()

    if not TEMPLATE.exists():
        print("ERROR: no encuentro app/templates/grading/report_print.html.")
        print(f"Busqué: {TEMPLATE}")
        return 1
    source = TEMPLATE.read_text(encoding="utf-8")
    if MARKER in source:
        print("El ajuste de impresión ya está instalado; no se necesita repetir.")
        return 0
    if source.count("</style>") != 1:
        print("ERROR: la plantilla no tiene exactamente un cierre </style>; no se modifica nada.")
        return 1
    if not CSS_PATH.exists():
        print("ERROR: falta scripts/boletin_impresion_a4.css.")
        return 1

    print(f"Plantilla encontrada: {TEMPLATE}")
    print("Se añadirán únicamente estilos CSS para la impresión en A4 horizontal.")
    print("No se modificarán nombres, notas, matrículas, rutas ni tablas.")
    if not args.aplicar:
        print("VISTA PREVIA: no se ha modificado nada.")
        print("Para instalar: python scripts/ampliar_boletin_impresion.py --aplicar")
        return 0

    backup = TEMPLATE.with_name(
        f"report_print.html.bak.{datetime.now():%Y%m%d_%H%M%S}"
    )
    backup.write_text(source, encoding="utf-8")
    patched = source.replace("</style>", CSS_PATH.read_text(encoding="utf-8").strip() + "\n</style>", 1)
    try:
        TEMPLATE.write_text(patched, encoding="utf-8")
    except OSError as exc:
        print(f"ERROR al escribir la plantilla: {exc}")
        print(f"Respaldo disponible: {backup}")
        return 1
    print("AJUSTE DE IMPRESIÓN APLICADO.")
    print(f"Copia de seguridad: {backup}")
    print("Reinicia Flask, abre un boletín y usa Imprimir (A4 horizontal, escala 100 %).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
