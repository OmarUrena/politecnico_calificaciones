"""Instala el catálogo de orden visual en boletines sin tocar SQLite.

Uso:
  python scripts/aplicar_orden_boletines.py
  python scripts/aplicar_orden_boletines.py --aplicar
"""
import argparse
import ast
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys

RAIZ = Path(__file__).resolve().parents[1]
GRADING = RAIZ / "app" / "grading.py"
ORDER_MODULE = RAIZ / "app" / "report_order.py"
ORDER_JSON = RAIZ / "app" / "data" / "orden_boletines_2026_2027.json"
IMPORT_LINE = "from app.report_order import ordenar_filas_boletin"
CALL_LINE = "ordenar_filas_boletin(section, courses, modules)  # ORDEN_BOLETINES_4_6_2026_2027"
ANCHOR = re.compile(
    r'(?m)^(?P<indent>[ \t]*)sheets\.append\(\{"enrollment": enrollment,'
    r' "courses": courses, "modules": modules\}\)'
)


def preparar(texto):
    if "def report_section(" not in texto:
        raise ValueError("No aparece la función report_section en app/grading.py.")
    if texto.count('sheets.append({"enrollment": enrollment, "courses": courses, "modules": modules})') != 1:
        raise ValueError(
            "No se encontró exactamente una construcción de boletín. "
            "No se aplicó nada; revisa la versión actual de grading.py."
        )
    nuevo = texto
    if IMPORT_LINE not in nuevo:
        marcador = re.search(r"(?m)^grading_bp\s*=\s*Blueprint\(", nuevo)
        if not marcador:
            raise ValueError("No aparece el punto de importación seguro de grading.py.")
        nuevo = nuevo[:marcador.start()] + IMPORT_LINE + "\n\n" + nuevo[marcador.start():]
    if CALL_LINE not in nuevo:
        nuevo, cambios = ANCHOR.subn(
            lambda match: match.group("indent") + CALL_LINE
            + "\n" + match.group(0), nuevo
        )
        if cambios != 1:
            raise ValueError("No se encontró el lugar seguro de inserción del orden.")
    ast.parse(nuevo, filename=str(GRADING))
    return nuevo


def main():
    parser = argparse.ArgumentParser(description="Ordenar filas de boletines 4.º, 5.º y 6.º.")
    parser.add_argument("--aplicar", action="store_true", help="Aplicar el cambio con respaldo.")
    args = parser.parse_args()

    if not (GRADING.exists() and ORDER_MODULE.exists() and ORDER_JSON.exists()):
        sys.exit("Faltan archivos. Extrae el ZIP en la carpeta del proyecto junto a run.py.")
    original = GRADING.read_text(encoding="utf-8")
    try:
        nuevo = preparar(original)
        ast.parse(ORDER_MODULE.read_text(encoding="utf-8"))
    except (ValueError, SyntaxError) as exc:
        sys.exit(f"ERROR: {exc}")
    if nuevo == original:
        print("El orden de boletines 4.º–6.º ya está integrado. Sin cambios.")
        return
    if not args.aplicar:
        print("VERIFICACIÓN CORRECTA. Se puede integrar la ordenación en app/grading.py.")
        print("No se han cambiado archivos ni datos.")
        print("Ejecuta nuevamente con --aplicar para instalarla.")
        return

    respaldo = GRADING.with_name(
        GRADING.name + ".respaldo_orden_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    shutil.copy2(GRADING, respaldo)
    temporal = GRADING.with_suffix(".py.temporal")
    temporal.write_text(nuevo, encoding="utf-8")
    temporal.replace(GRADING)
    print("ORDEN DE BOLETINES 4.º–6.º APLICADO.")
    print(f"Respaldo: {respaldo}")
    print("No se modificó la base de datos ni ninguna calificación.")


if __name__ == "__main__":
    main()
