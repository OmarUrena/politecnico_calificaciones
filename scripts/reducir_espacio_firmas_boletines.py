#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quita el espacio forzado entre tablas y firmas de boletines carta horizontal.

No utiliza Flask ni SQLite: solo modifica CSS en report_print.html.
Ejecuta sin argumentos para revisar; --aplicar para guardar la corrección.
"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import shutil
import sys

MARCA_INICIO = "/* === INICIO AJUSTE ESPACIO BOLETINES CARTA V4 ==="
MARCA_FIN = "/* === FIN AJUSTE ESPACIO BOLETINES CARTA V4 === */"
MARCA_V3 = "/* === INICIO AJUSTE IMPRESION BOLETINES CARTA V3 ==="

def preparar(template: str, css: str) -> tuple[str, str]:
    if template.count("</style>") != 1:
        raise ValueError("La plantilla no tiene un único bloque <style>; no se harán cambios.")
    if MARCA_V3 not in template:
        raise ValueError("No encuentro el ajuste CARTA V3 anterior. No se harán cambios.")
    if "report-sign" not in template or "report-tech" not in template:
        raise ValueError("Faltan secciones esperadas de firmas o módulos; no se harán cambios.")
    if MARCA_INICIO not in css or MARCA_FIN not in css:
        raise ValueError("El CSS de actualización es incorrecto.")
    if MARCA_INICIO in template:
        inicio = template.index(MARCA_INICIO)
        fin = template.find(MARCA_FIN, inicio)
        if fin == -1:
            raise ValueError("Existe un bloque V4 incompleto; no se harán cambios.")
        anterior = template[inicio:fin + len(MARCA_FIN)]
        if anterior.strip() == css.strip():
            return template, "ya instalado"
        raise ValueError("Ya existe otro ajuste V4 distinto; no se reemplazará automáticamente.")
    return template.replace("</style>", "\n" + css.strip() + "\n</style>", 1), "pendiente"

def main() -> int:
    parser = argparse.ArgumentParser(description="Reducir espacio en blanco entre tablas y firmas de boletines carta.")
    parser.add_argument("--aplicar", action="store_true", help="Crear respaldo y guardar los estilos.")
    args = parser.parse_args()
    raiz = Path(__file__).resolve().parents[1]
    archivo = raiz / "app" / "templates" / "grading" / "report_print.html"
    css_path = Path(__file__).with_name("estilos_espacio_boletines_v4.css")
    try:
        original = archivo.read_text(encoding="utf-8")
        css = css_path.read_text(encoding="utf-8")
        actualizado, estado = preparar(original, css)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}")
        print("No se modificó ningún archivo.")
        return 1
    if estado == "ya instalado":
        print("AJUSTE V4 YA INSTALADO. No se modificó ningún archivo.")
        return 0
    print("VERIFICACIÓN CORRECTA: se reducirá el espacio entre las tablas y las firmas.")
    print("Papel: carta horizontal. No cambia calificaciones, materias ni base de datos.")
    if not args.aplicar:
        print("NO SE MODIFICÓ NADA. Para instalarlo, ejecuta con --aplicar.")
        return 0
    respaldo = archivo.with_name(archivo.name + ".bak_espacio_v4_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    try:
        shutil.copy2(archivo, respaldo)
        archivo.write_text(actualizado, encoding="utf-8")
    except OSError as exc:
        print(f"ERROR al guardar: {exc}")
        return 1
    print("LISTO: AJUSTE DE ESPACIO V4 APLICADO.")
    print(f"Respaldo: {respaldo}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
