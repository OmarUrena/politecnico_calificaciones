#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Agrega el logo MINERD a la derecha de los boletines.
No modifica SQLite ni los datos. Sin argumentos: vista previa.
Con --aplicar: hace respaldo de report_print.html y actualiza solo la plantilla.
"""
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys

MARCADOR = "/* LOGO_MINERD_DERECHA_V1 */"

CSS = """/* LOGO_MINERD_DERECHA_V1 */
/* Ambos espacios laterales tienen el mismo ancho: titulo centrado. */
.report-logo-izquierda, .report-logo-derecha {
  flex: 0 0 106px;
  width: 106px;
  display: flex;
  align-items: center;
  min-width: 0;
}
.report-logo-izquierda { justify-content: flex-start; }
.report-logo-derecha { justify-content: flex-end; }
.report-logo-derecha img {
  width: 106px;
  height: 56px;
  max-width: 100%;
  object-fit: contain;
  display: block;
}
.report-page > .d-flex.align-items-center.justify-content-between.mb-2 > .text-center {
  flex: 1 1 auto;
  min-width: 0;
}
@media print {
  /* Respetar papel carta horizontal definido por la plantilla existente. */
  .report-logo-izquierda, .report-logo-derecha {
    flex: 0 0 29mm !important;
    width: 29mm !important;
  }
  /* Sobrescribe la regla general que da 14 mm a todas las imagenes. */
  .report-page > .d-flex.align-items-center .report-logo-derecha img {
    width: 28mm !important;
    height: 15mm !important;
    object-fit: contain !important;
    max-width: 100% !important;
  }
  .report-page > .d-flex.align-items-center .report-logo-izquierda img {
    width: 14mm !important;
    height: 14mm !important;
    object-fit: contain !important;
  }
}
"""

LOGO_IZQ = re.compile(
    r'(<img\b[^>]*\blogo_institucional\.png[^>]*>)',
    flags=re.IGNORECASE,
)
HUECO = re.compile(
    r'<div\s+style\s*=\s*["\']\s*width\s*:\s*55px\s*;?\s*["\']\s*>\s*</div>',
    flags=re.IGNORECASE,
)

def preparar(texto: str) -> tuple[str, str]:
    if "logo_minerd_boletin.png" in texto and MARCADOR in texto:
        return texto, "ya instalado"
    if "logo_minerd_boletin.png" in texto or MARCADOR in texto:
        raise ValueError("Hay una instalación parcial o distinta del logo; no se modificará nada.")
    if texto.count("</style>") != 1:
        raise ValueError("No se encontró un único bloque <style> en la plantilla.")
    marca_abrir = '<div class="d-flex align-items-center justify-content-between mb-2">'
    marca_fin = '<div class="report-band">'
    if texto.count(marca_abrir) != 1 or texto.count(marca_fin) != 1:
        raise ValueError("La cabecera del boletín difiere de la esperada; no se modificará nada.")
    pos_abrir = texto.index(marca_abrir)
    pos_fin = texto.index(marca_fin, pos_abrir)
    cabecera = texto[pos_abrir:pos_fin]
    if len(LOGO_IZQ.findall(cabecera)) != 1 or len(HUECO.findall(cabecera)) != 1:
        raise ValueError("No encuentro el logotipo izquierdo y el espacio derecho esperados.")
    cabecera = LOGO_IZQ.sub(r'<div class="report-logo-izquierda">\1</div>', cabecera, count=1)
    nuevo_logo = (
        '<div class="report-logo-derecha">'
        '<img src="{{ url_for(\'static\', filename=\'img/logo_minerd_boletin.png\') }}" '
        'alt="Logo del Ministerio de Educación de la República Dominicana">'
        '</div>'
    )
    cabecera = HUECO.sub(lambda _: nuevo_logo, cabecera, count=1)
    actualizado = texto[:pos_abrir] + cabecera + texto[pos_fin:]
    actualizado = actualizado.replace("</style>", CSS + "\n</style>", 1)
    return actualizado, "pendiente"

def main() -> int:
    parser = argparse.ArgumentParser(description="Poner el logo MINERD a la derecha del boletín.")
    parser.add_argument("--aplicar", action="store_true", help="Guardar el cambio tras crear un respaldo.")
    args = parser.parse_args()
    proyecto = Path(__file__).resolve().parents[1]
    plantilla = proyecto / "app" / "templates" / "grading" / "report_print.html"
    logo = proyecto / "app" / "static" / "img" / "logo_minerd_boletin.png"
    try:
        if not logo.is_file():
            raise ValueError("Falta app/static/img/logo_minerd_boletin.png. Extrae todo el ZIP.")
        actual = plantilla.read_text(encoding="utf-8")
        nuevo, estado = preparar(actual)
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}")
        print("No se modificó la plantilla.")
        return 1

    if estado == "ya instalado":
        print("YA INSTALADO: el logo MINERD figura en el encabezado.")
        return 0
    print("VERIFICACIÓN CORRECTA: se agregará el logo MINERD a la derecha.")
    print("Se conserva el logo institucional a la izquierda y el papel carta horizontal.")
    if not args.aplicar:
        print("NO SE MODIFICÓ LA PLANTILLA. Ejecuta con --aplicar para instalar.")
        return 0
    respaldo = plantilla.with_name(
        plantilla.name + ".bak_logo_minerd_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    try:
        shutil.copy2(plantilla, respaldo)
        plantilla.write_text(nuevo, encoding="utf-8")
    except OSError as exc:
        print(f"ERROR al escribir la plantilla: {exc}")
        if respaldo.is_file():
            shutil.copy2(respaldo, plantilla)
        return 1
    print("LISTO: logo MINERD agregado a la derecha del boletín.")
    print(f"Copia de seguridad: {respaldo}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
