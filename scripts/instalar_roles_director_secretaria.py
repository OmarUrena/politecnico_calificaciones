#!/usr/bin/env python3
"""Añade Director y Secretaría Docente, con permisos de registro y edición.
Por defecto revisa compatibilidad sin escribir. Ejecuta --aplicar para instalar.
No ejecuta SQL ni edita archivos .db/.env.
"""
import argparse
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from shutil import copy2
from jinja2 import Environment, TemplateSyntaxError

# Relativo a la carpeta raíz del proyecto (carpeta superior a scripts/).
ROOT = Path(__file__).resolve().parents[1]

# Cada cambio es (texto original, texto nuevo, cantidad esperada).
PATCHES = {'app/academic.py': [('if current_user.role not in ("admin", "staff"):',
                      'if current_user.role not in ("admin", "staff", "director", "academic_secretary"):',
                      1)],
 'app/actas.py': [('("admin", "staff", *READ_ONLY_ROLES)',
                   '("admin", "staff", "director", "academic_secretary", *READ_ONLY_ROLES)',
                   1)],
 'app/admin.py': [('("liaison", "Vinculadora (solo consulta)")',
                   '("liaison", "Vinculadora (solo consulta)"), ("director", "Director"), '
                   '("academic_secretary", "Secretaría Docente")',
                   1)],
 'app/final_reports.py': [('("admin", "staff", *READ_ONLY_ROLES)',
                           '("admin", "staff", "director", "academic_secretary", *READ_ONLY_ROLES)',
                           1)],
 'app/grading.py': [('if current_user.role not in ("admin", "staff", "teacher"):',
                     'if current_user.role not in ("admin", "staff", "teacher", "director", '
                     '"academic_secretary"):',
                     1),
                    ('def components(course_id):\n    if current_user.role != "admin":',
                     'def components(course_id):\n'
                     '    if current_user.role not in ("admin", "director", "academic_secretary"):',
                     1),
                    ('if current_user.role not in ("admin", "teacher"):',
                     'if current_user.role not in ("admin", "teacher", "director", "academic_secretary"):',
                     1)],
 'app/models.py': [('ROLES = ("admin", "staff", "teacher", "student", "psychologist", "coordinator", '
                    '"liaison")',
                    'ROLES = ("admin", "staff", "teacher", "student", "psychologist", "coordinator", '
                    '"liaison", "director", "academic_secretary")',
                    1)],
 'app/people.py': [('        if current_user.role != "admin":\n            allowed_view = (',
                    '        if current_user.role not in ("admin", "director", "academic_secretary"):\n'
                    '            allowed_view = (',
                    1)],
 'app/templates/base.html': [('("admin", "staff", "teacher")',
                              '("admin", "staff", "teacher", "director", "academic_secretary")',
                              1)],
 'app/templates/dashboard.html': [('("admin", "staff", "teacher")',
                                   '("admin", "staff", "teacher", "director", "academic_secretary")',
                                   1),
                                  ("'liaison':'Vinculadora (consulta)'",
                                   "'liaison':'Vinculadora (consulta)', 'director':'Director', "
                                   "'academic_secretary':'Secretaría Docente'",
                                   1)],
 'app/templates/grading/reports.html': [("('admin', 'staff')",
                                         "('admin', 'staff', 'director', 'academic_secretary')",
                                         2)],
 'app/templates/grading/sheet.html': [("current_user.role == 'admin'",
                                       "current_user.role in ('admin', 'director', 'academic_secretary')",
                                       1)],
 'app/templates/grading/technical.html': [("('admin', 'teacher')",
                                           "('admin', 'teacher', 'director', 'academic_secretary')",
                                           3)]}

def run(apply=False):
    failures = []
    planned = {}
    already = []
    for relative, changes in PATCHES.items():
        target = ROOT / relative
        if not target.is_file():
            failures.append(f"Archivo no encontrado: {relative}")
            continue
        original = target.read_text(encoding="utf-8")
        updated = original
        for before, after, required in changes:
            before_count = updated.count(before)
            after_count = updated.count(after)
            if after_count == 0 and before_count == required:
                updated = updated.replace(before, after, required)
            elif after_count == required and before_count in (0, required):
                continue  # Cambio ya instalado: no duplicar.
            else:
                failures.append(
                    f"{relative}: estructura inesperada para cambio {before[:45]!r} "
                    f"(original={before_count}, actualizado={after_count}, esperado={required})"
                )
        if updated != original:
            try:
                if target.suffix == ".py":
                    compile(updated, str(target), "exec")
                elif target.suffix == ".html":
                    Environment().parse(updated)
            except (SyntaxError, TemplateSyntaxError) as exc:
                failures.append(f"{relative}: error de sintaxis después del cambio: {exc}")
            planned[target] = (original, updated)
        elif not any(relative in e for e in failures):
            already.append(relative)

    if failures:
        print("NO SE APLICÓ NADA. Revisa las incompatibilidades:", file=sys.stderr)
        for failure in failures:
            print(" - " + failure, file=sys.stderr)
        return 1

    print(f"Archivos por actualizar: {len(planned)}. Ya actualizados: {len(already)}.")
    for target in planned:
        print("  + " + str(target.relative_to(ROOT)))
    if not apply:
        print("\nVERIFICACIÓN CORRECTA. Ejecuta con --aplicar para guardar los cambios.")
        return 0
    if not planned:
        print("La actualización ya está instalada. Sin cambios.")
        return 0

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_root = ROOT / "respaldos_roles_director_secretaria" / stamp
    backup_root.mkdir(parents=True, exist_ok=False)
    modified = []
    try:
        # Respaldos de todos los archivos antes de modificar cualquiera.
        for target in planned:
            backup = backup_root / target.relative_to(ROOT)
            backup.parent.mkdir(parents=True, exist_ok=True)
            copy2(target, backup)
        for target, (_original, updated) in planned.items():
            fd, tmp_name = tempfile.mkstemp(
                prefix=target.name + ".actualizacion_", dir=str(target.parent)
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
                    stream.write(updated)
                os.replace(tmp_name, target)
                modified.append(target)
            finally:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
    except Exception as exc:
        for target in modified:
            copy2(backup_root / target.relative_to(ROOT), target)
        print(f"Error al instalar. Cambios restaurados: {exc}", file=sys.stderr)
        return 1
    print(f"\nACTUALIZACIÓN APLICADA. Respaldos en: {backup_root}")
    print("No se modificó la base de datos, no se crearon usuarios.")
    return 0

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true", help="Aplicar y respaldar los cambios")
    args = parser.parse_args()
    return run(apply=args.aplicar)

if __name__ == "__main__":
    raise SystemExit(main())
