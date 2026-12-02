#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Corrige exclusivamente la impresión de los boletines: CARTA horizontal.

- Compatible con plantillas que tengan (o no) el ajuste A4 V2.
- No se conecta a SQLite ni importa Flask.
- Verificación sin cambios por defecto; --aplicar guarda copia previa.
"""
from __future__ import annotations
import argparse
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys

MARCA_V3 = "/* === INICIO AJUSTE IMPRESION BOLETINES CARTA V3 ==="
MARCA_V2 = "/* === INICIO AJUSTE IMPRESION BOLETINES TECNICOS V2 ==="
FIN_V2 = "/* === FIN AJUSTE IMPRESION BOLETINES TECNICOS V2 === */"
FIN_V3 = "/* === FIN AJUSTE IMPRESION BOLETINES CARTA V3 === */"
BASE = '<section class="report-page">'
DENSIDAD = (
    '<section class="report-page'
    '{% if (sheet.modules|length) >= 9 %} report-density-high'
    '{% elif (sheet.modules|length) >= 5 %} report-density-medium'
    '{% endif %}">'
)

def quitar_bloque(texto: str, inicio: str, fin: str) -> str:
    if inicio not in texto:
        return texto
    ini = texto.index(inicio)
    fin_pos = texto.find(fin, ini)
    if fin_pos < 0:
        raise ValueError(f"Hay un bloque de estilos incompleto ({inicio}).")
    return texto[:ini] + texto[fin_pos + len(fin):]

def transformar(plantilla: str, css: str) -> tuple[str, list[str]]:
    if plantilla.count("</style>") != 1 or "{% for sheet in sheets %}" not in plantilla:
        raise ValueError("No se reconoce una única plantilla de impresión de boletines.")
    if "report-sign" not in plantilla or "report-table" not in plantilla:
        raise ValueError("La plantilla no contiene los bloques de tablas y firmas esperados.")
    if "size: letter landscape" not in css or MARCA_V3 not in css or FIN_V3 not in css:
        raise ValueError("El CSS descargado no corresponde a la versión CARTA V3.")

    if MARCA_V3 in plantilla and css.strip() in plantilla and MARCA_V2 not in plantilla:
        return plantilla, []

    nuevo = plantilla
    pasos = []
    if MARCA_V2 in nuevo:
        nuevo = quitar_bloque(nuevo, MARCA_V2, FIN_V2)
        pasos.append("Sustituir el ajuste A4 V2 (si estaba instalado)")
    if MARCA_V3 in nuevo:
        nuevo = quitar_bloque(nuevo, MARCA_V3, FIN_V3)
    # Quita las declaraciones antiguas de tamaño A4 para evitar confusiones:
    patron_a4 = r"@page\s*\{\s*size\s*:\s*A4\s+landscape\s*;\s*margin\s*:\s*[\d.]+mm\s*;?\s*\}"
    nuevo, antiguos_a4 = re.subn(
        patron_a4, "@page { size: letter landscape; margin: 4mm 5mm; }",
        nuevo, flags=re.IGNORECASE
    )
    if antiguos_a4:
        pasos.append(f"Actualizar {antiguos_a4} regla(s) de papel A4 a carta")

    if BASE in nuevo:
        if nuevo.count(BASE) != 1:
            raise ValueError("Se detectaron varias secciones de boletines. Revisión manual necesaria.")
        nuevo = nuevo.replace(BASE, DENSIDAD, 1)
        pasos.append("Adaptar densidad a cantidad de módulos por estudiante")
    elif "report-density-high" not in nuevo or "sheet.modules|length" not in nuevo:
        raise ValueError("No se encuentra la estructura prevista para ajustar la densidad.")

    nuevo = nuevo.replace("</style>", "\n" + css.strip() + "\n</style>", 1)
    if nuevo != plantilla:
        pasos.append("Aplicar impresión carta horizontal (todos los boletines técnicos)")
    return nuevo, pasos

def main() -> int:
    ap = argparse.ArgumentParser(description="Ajustar todos los boletines técnicos a una página carta horizontal.")
    ap.add_argument("--aplicar", action="store_true", help="Guardar copia de seguridad y escribir el ajuste.")
    args = ap.parse_args()
    base = Path(__file__).resolve().parents[1]
    target = base / "app" / "templates" / "grading" / "report_print.html"
    css_file = Path(__file__).with_name("estilos_impresion_carta_v3.css")
    if not target.is_file() or not css_file.is_file():
        print(f"ERROR: falta {target} o {css_file}")
        return 1
    try:
        original = target.read_text(encoding="utf-8")
        modificado, pasos = transformar(original, css_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        print(f"ERROR: {ex}")
        print("No se ha modificado ningún archivo.")
        return 1
    if not pasos:
        print("AJUSTE CARTA YA INSTALADO. No se ha modificado nada.")
        return 0
    print("VERIFICACIÓN CORRECTA. Se ajustará solo:", target)
    for paso in pasos:
        print(" -", paso)
    print("Papel: CARTA (11 x 8.5 pulgadas) horizontal. Alcance: todas las secciones con módulos.")
    if not args.aplicar:
        print("NO SE MODIFICÓ NADA. Para aplicar, ejecuta de nuevo con --aplicar.")
        return 0
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    respaldo = target.with_name(target.name + ".bak_carta_" + marca)
    cuenta = 1
    while respaldo.exists():
        respaldo = target.with_name(target.name + ".bak_carta_" + marca + f"_{cuenta}")
        cuenta += 1
    try:
        shutil.copy2(target, respaldo)
        target.write_text(modificado, encoding="utf-8")
    except OSError as ex:
        print(f"ERROR al guardar: {ex}. Comprueba el respaldo: {respaldo}")
        return 1
    print("LISTO: AJUSTE CARTA V3 APLICADO.")
    print("Respaldo:", respaldo)
    print("No se ha modificado SQLite ni ningún dato académico.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
