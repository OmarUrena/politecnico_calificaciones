# -*- coding: utf-8 -*-
"""Ajustar SOLO la distribucion visual de la segunda pagina del boletin final de 3ro.

No abre ni modifica la base de datos; modifica una plantilla HTML con respaldo.
Ejecute sin argumentos para verificar, o use --aplicar para guardar el cambio.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "app" / "templates" / "grading" / "final_print.html"

ORIGINAL_SECTION = (
    '<section class="final-page final-results'
    '{% if sheet.modules|length > 5 %} compact{% endif %}'
    '{% if sheet.modules|length > 9 %} extra-compact{% endif %}">'
)
NEW_SECTION = (
    '<section class="final-page final-results'
    "{% if section.grade.name.startswith('3') and not sheet.modules %} final-third-grade{% endif %}"
    '{% if sheet.modules|length > 5 %} compact{% endif %}'
    '{% if sheet.modules|length > 9 %} extra-compact{% endif %}"'
    "{% if section.grade.name.startswith('3') and not sheet.modules %}"
    ' style="--third-row-mm: {{ [22, [9.2, (135 / ([sheet.courses|length, 1]|max))]|max]|min|round(2) }}mm"'
    '{% endif %}>'
)
MARKER_START = "/* INICIO DISTRIBUCION BOLETIN FINAL 3RO v1 */"
CSS = """/* INICIO DISTRIBUCION BOLETIN FINAL 3RO v1 */
/* Reparte el espacio libre entre las filas de 3ro sin modulos tecnicos. */
/* La portada y los boletines de 4to-6to quedan intactos. */
.final-results.final-third-grade .academic tbody td {
  height:50px!important;
}
@media print {
  .final-results.final-third-grade .academic {
    font-size:9.7px!important;
  }
  .final-results.final-third-grade .academic tbody td {
    height:var(--third-row-mm,15mm)!important;
    padding:1.2mm .5mm!important;
  }
  .final-results.final-third-grade .academic thead th {
    font-size:8.4px!important;
    line-height:1.15!important;
  }
  .final-results.final-third-grade .footnotes {
    margin-top:3.5mm!important;
    line-height:1.35!important;
  }
}
/* FIN DISTRIBUCION BOLETIN FINAL 3RO v1 */
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true", help="Guardar cambio tras verificar")
    args = parser.parse_args()

    if not TEMPLATE.is_file():
        sys.exit(f"VERIFICACION FALLIDA: no existe {TEMPLATE}")
    raw = TEMPLATE.read_bytes()
    try:
        original = raw.decode("utf-8")
    except UnicodeDecodeError:
        sys.exit("VERIFICACION FALLIDA: la plantilla no esta en UTF-8")

    linebreak = "\r\n" if "\r\n" in original else "\n"
    has_section = original.count(NEW_SECTION) == 1
    has_css = original.count(MARKER_START) == 1
    if has_section and has_css:
        print("YA INSTALADO: la distribucion de 3ro esta aplicada; no se requiere cambio.")
        return
    if has_section or has_css:
        sys.exit("VERIFICACION FALLIDA: actualizacion parcial detectada. No se modifico nada.")
    if original.count(ORIGINAL_SECTION) != 1:
        sys.exit(
            "VERIFICACION FALLIDA: la plantilla de boletines es distinta de la esperada. "
            "No se modifico nada; comparte tu ZIP mas reciente."
        )
    if original.count("</style>") != 1:
        sys.exit("VERIFICACION FALLIDA: estructura CSS inesperada. No se modifico nada.")

    updated = original.replace(ORIGINAL_SECTION, NEW_SECTION, 1)
    updated = updated.replace("</style>", CSS.replace("\n", linebreak) + "</style>", 1)

    # Verificacion del Jinja de la plantilla antes de tocar el archivo.
    try:
        from jinja2 import Environment
        Environment().parse(updated)
    except Exception as e:
        sys.exit(f"VERIFICACION FALLIDA: la plantilla no compila: {e}")

    print("VERIFICACION CORRECTA.")
    print("Cambio: ampliar filas solo en la segunda pagina del boletin final de 3ro.")
    print("Protegidos: notas, base de datos, portada y boletines de 4to a 6to.")
    if not args.aplicar:
        print("Para instalar: .\\.venv\\Scripts\\python.exe scripts\\instalar_distribucion_boletin_3ro.py --aplicar")
        return

    backup_dir = ROOT / "respaldos_distribucion_boletin_3ro" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_path = backup_dir / "app" / "templates" / "grading" / "final_print.html"
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    backup_path.write_bytes(raw)

    fd, tempname = tempfile.mkstemp(prefix="final_print_", suffix=".tmp", dir=TEMPLATE.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(updated.encode("utf-8"))
        os.replace(tempname, TEMPLATE)
    finally:
        if os.path.exists(tempname):
            os.unlink(tempname)

    print("INSTALACION CORRECTA.")
    print("Respaldo:", backup_path)
    print("Ejecuta: .\\.venv\\Scripts\\python.exe -m pytest -q tests")


if __name__ == "__main__":
    main()
