# -*- coding: utf-8 -*-
'''Corrige el orden REAL de las filas enviadas al boletín acumulativo de 3.º.
No abre ni escribe la base de datos. Por defecto: solo comprobación.
'''
from __future__ import annotations

import argparse
from pathlib import Path
import re
import shutil
import sys

MARK = "# ORDEN_FILAS_BOLETIN_TERCERO_V2"
FUNC = '''
def _clave_materia_tercero(nombre):
    # Orden de asignaturas del registro MINERD de 3.º.
    import unicodedata
    s = str(nombre or "").casefold()
    s = "".join(
        c for c in unicodedata.normalize("NFKD", s)
        if not unicodedata.combining(c)
    )
    if "lengua espanola" in s or "espanol" in s:
        return 0
    if "ingles" in s:
        return 1
    if "frances" in s:
        return 2
    if "matemat" in s:
        return 3
    if "social" in s:
        return 4
    if "natur" in s or ("cienc" in s and "fisic" in s):
        return 5
    if "artist" in s:
        return 6
    if "fisic" in s and "educacion" in s:
        return 7
    if "religio" in s or "formacion integral" in s:
        return 8
    return 99

'''
INSERT = '''        ''' + MARK + '''
        # Ordenar las filas ya construidas, justo antes de enviarlas al boletín.
        # No cambia matrículas, calificaciones ni la tabla de registros docentes.
        if str(section.grade.name).strip().startswith("3"):
            courses.sort(key=lambda curso: (
                _clave_materia_tercero(curso["name"]),
                curso["name"].casefold(),
            ))
'''

def actualizar(source):
    if MARK in source:
        return source, "ya_aplicado"

    start = source.find("def report_section(")
    if start == -1:
        raise ValueError("No encontré report_section() en app/grading.py.")
    end = source.find("\n@grading_bp.route", start)
    if end == -1:
        end = len(source)
    route = source[start:end]

    # Capturar la línea completa que envía la lista al boletín.
    matches = list(re.finditer(
        r'(?m)^        sheets\.append\(\{"enrollment": enrollment, "courses": courses(?:, "modules": modules)?\}\)\s*$',
        route
    ))
    if len(matches) != 1:
        raise ValueError("No identifiqué de forma única la línea que crea sheets. No se modificó nada.")
    anchor = matches[0].group(0).rstrip()
    route_fixed = route.replace(anchor, INSERT + anchor, 1)
    result = source[:start] + route_fixed + source[end:]
    helper_anchor = '\ngrading_bp = Blueprint("grading", __name__, url_prefix="/grading")\n'
    if helper_anchor not in result:
        raise ValueError("No encontré el lugar seguro donde añadir el ordenador de materias.")
    result = result.replace(helper_anchor, helper_anchor + FUNC, 1)
    compile(result, "app/grading.py", "exec")
    return result, "por_aplicar"

def main():
    parser = argparse.ArgumentParser(description="Orden real de asignaturas de 3.º en los boletines.")
    parser.add_argument("--aplicar", action="store_true",
                        help="Aplicar corrección con copia de seguridad.")
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    target = project/"app"/"grading.py"
    if not target.exists():
        print(f"ERROR: no existe {target}", file=sys.stderr)
        return 2
    original = target.read_text(encoding="utf-8")
    try:
        fixed, estado = actualizar(original)
    except (ValueError, SyntaxError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print("Archivo revisado:", target)
    if estado == "ya_aplicado":
        print("La CORRECCIÓN V2 ya está presente en este archivo.")
        print("Si en el navegador no se refleja, detén y reinicia Flask.")
        return 0
    if not args.aplicar:
        print("COMPROBACIÓN OK: se encontró el lugar preciso para ordenar las filas del boletín.")
        print("NO SE MODIFICÓ NADA. Para aplicar ejecuta este script con --aplicar.")
        return 0
    backup = target.with_name("grading.py.bak_orden_boletin_v2")
    if backup.exists():
        print(f"ERROR: la copia de seguridad ya existe: {backup}. No se sobrescribirá.", file=sys.stderr)
        return 2
    shutil.copy2(target, backup)
    target.write_text(fixed, encoding="utf-8")
    if MARK not in target.read_text(encoding="utf-8"):
        raise RuntimeError("No se confirmó la escritura del parche.")
    print("CORRECCIÓN V2 APLICADA. Copia:", backup)
    print("Reinicia Flask. No hace falta init-db. La base de datos no se tocó.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
