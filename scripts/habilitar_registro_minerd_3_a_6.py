#!/usr/bin/env python3
'''Habilita registro MINERD para asignaturas académicas de 3.º a 6.º.
No modifica SQLite. Ejecútalo desde la raíz del proyecto.
'''
from __future__ import annotations
import argparse
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
GRADING = ROOT / "app" / "grading.py"
INDEX = ROOT / "app" / "templates" / "grading" / "index.html"
OFFICIAL = ROOT / "app" / "templates" / "grading" / "official.html"

# Las asignaturas de 1.º/2.º (si existieran) conservan su hoja actual.
INDEX_CONDITION = (
    "{% elif a.course.kind == 'academic' and "
    "(grade_name[:1] in '3456' or "
    "grade_name.startswith(('tercero', 'tercer', 'cuarto', 'quinto', 'sexto'))) %}"
)
OLD_GUARD = (
    '    # Evitar aplicar accidentalmente el formato de 3.º a otros grados.\n'
    '    grade_name = assignment.section.grade.name.lower().strip()\n'
    '    if not any(word in grade_name for word in ("3ro", "3er", "tercer", "tercero", "3.º", "3°", "3ro.")):\n'
    '        abort(404)\n'
)
NEW_GUARD = (
    '    # Formato por cuatro grupos de competencias para 3.º a 6.º.\n'
    '    grade_name = assignment.section.grade.name.lower().strip()\n'
    '    if not (grade_name[:1] in "3456" or grade_name.startswith(\n'
    '            ("tercero", "tercer", "cuarto", "quinto", "sexto"))):\n'
    '        abort(404)\n'
)
OLD_RENDER = '    return render_template("grading/official.html", assignment=assignment, rows=rows)'
NEW_RENDER = (
    '    # Avisar si existe información en la hoja genérica anterior, sin convertirla ni borrarla.\n'
    '    legacy_sheet_exists = bool(db.session.query(GradeEntry.id).filter_by(\n'
    '        assignment_id=assignment.id).first())\n'
    '    return render_template("grading/official.html", assignment=assignment, rows=rows,\n'
    '                           legacy_sheet_exists=legacy_sheet_exists)'
)
OLD_TITLE = '{% block title %}Registro MINERD de 3.º{% endblock %}'
NEW_TITLE = '{% block title %}Registro MINERD · {{ assignment.section.grade.name }}{% endblock %}'
OLD_HEADING = '<h1 class="h4">REGISTRO DE CALIFICACIONES — 3.º DE SECUNDARIA</h1>'
NEW_HEADING = '<h1 class="h4">REGISTRO DE CALIFICACIONES — {{ assignment.section.grade.name|upper }}</h1>'
WARNING_MARKER = 'REGISTRO_MINERD_ADVERTENCIA_HOJA_ANTERIOR'
WARNING = '''
{% if legacy_sheet_exists %}
<div class="alert alert-warning no-print">
  <strong>Notas anteriores detectadas.</strong> Esta asignatura tiene calificaciones
  en la hoja genérica anterior. No se han convertido ni borrado: el registro MINERD
  utiliza cuatro grupos de competencias y no existe una equivalencia automática.
  <a href="{{ url_for('grading.sheet', assignment_id=assignment.id) }}">Consultar hoja anterior</a>.
</div>
{% endif %}
<!-- REGISTRO_MINERD_ADVERTENCIA_HOJA_ANTERIOR -->
'''

def replace_once(src, old, new, label):
    if new in src:
        return src, False
    if src.count(old) != 1:
        raise RuntimeError(f"{label}: estructura inesperada; no se aplicó ningún cambio.")
    return src.replace(old, new, 1), True

def patch_index(src):
    # No se cambia el acceso a módulos técnicos: permanecen por RA.
    if INDEX_CONDITION not in src:
        pattern = r"(?m)^\{% elif a\.course\.kind == 'academic' and [^\n]* %\}$"
        src, count = re.subn(pattern, lambda _: INDEX_CONDITION, src)
        if count != 1:
            raise RuntimeError("index.html: no se encontró exactamente una condición académica.")
    src = src.replace(
        '">Registro MINERD 3.º</a>',
        '">Registro MINERD · {{ a.section.grade.name }}</a>'
    )
    if '">Registro MINERD · {{ a.section.grade.name }}</a>' not in src:
        raise RuntimeError("index.html: no se encontró el botón del registro MINERD.")
    if 'grading.technical_sheet' not in src:
        raise RuntimeError("index.html: falta el enlace de módulos técnicos.")
    return src

def patch_grading(src):
    if NEW_GUARD not in src:
        src, _ = replace_once(src, OLD_GUARD, NEW_GUARD, "grading.py, restricción por grado")
    if NEW_RENDER not in src:
        src, _ = replace_once(src, OLD_RENDER, NEW_RENDER, "grading.py, aviso de notas previas")
    return src

def patch_official(src):
    if NEW_TITLE not in src:
        src, _ = replace_once(src, OLD_TITLE, NEW_TITLE, "official.html, título")
    if NEW_HEADING not in src:
        src, _ = replace_once(src, OLD_HEADING, NEW_HEADING, "official.html, encabezado")
    if WARNING_MARKER not in src:
        target = '<form method="post">'
        if src.count(target) != 1:
            raise RuntimeError("official.html: no se encontró el formulario único.")
        src = src.replace(target, WARNING + '\n' + target, 1)
    return src

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--aplicar', action='store_true', help='Guardar cambios tras verificación')
    args = parser.parse_args()
    paths = {GRADING: patch_grading, INDEX: patch_index, OFFICIAL: patch_official}
    output = {}
    try:
        for path, fn in paths.items():
            if not path.is_file():
                raise RuntimeError(f"No se encontró {path}")
            original = path.read_text(encoding="utf-8")
            modified = fn(original)
            output[path] = (original, modified)
        compile(output[GRADING][1], str(GRADING), 'exec')
        from jinja2 import Environment
        env = Environment()
        env.parse(output[INDEX][1])
        env.parse(output[OFFICIAL][1])
    except Exception as exc:
        print(f"ERROR: {exc}")
        print("No se modificó ningún archivo.")
        return 1
    changes = [p for p,(old,new) in output.items() if old != new]
    if not changes:
        print("El registro MINERD ya está habilitado para 3.º a 6.º. Sin cambios.")
        return 0
    print("Cambios previstos:")
    for p in changes:
        print(f" - {p.relative_to(ROOT)}")
    print("No se modifican tablas, alumnos, matrículas ni calificaciones.")
    if not args.aplicar:
        print("MODO REVISIÓN: nada modificado. Para aplicar, agrega --aplicar.")
        return 0
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    backups = []
    try:
        for p in changes:
            backup = p.with_name(p.name + f".bak_minerd_3a6_{now}")
            shutil.copy2(p, backup)
            backups.append((p, backup))
        for p in changes:
            p.write_text(output[p][1], encoding="utf-8")
    except Exception as exc:
        for p, backup in backups:
            if backup.exists():
                shutil.copy2(backup, p)
        print(f"ERROR al escribir: {exc}. Se recuperaron los originales.")
        return 1
    print("LISTO: Registro MINERD habilitado para asignaturas académicas de 3.º, 4.º, 5.º y 6.º.")
    print("Los módulos técnicos continúan con su registro de RA.")
    print("Copias de seguridad:")
    for _,backup in backups:
        print(f" - {backup.relative_to(ROOT)}")
    return 0

if __name__ == '__main__':
    sys.exit(main())
