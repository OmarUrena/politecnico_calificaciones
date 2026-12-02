# Instalador de boletín completo para docentes. No cambia la base de datos.
import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_SOURCE = Path(__file__).with_name("pruebas_boletin_docentes.py.txt")
HELPER = 'def teacher_visible_section_ids():\n    """Secciones autorizadas para consulta, por asignación o encargaduría.\n\n    No concede permisos para registrar notas de otros docentes.\n    """\n    profile = db.session.query(TeacherProfile).filter_by(user_id=current_user.id).first()\n    if current_user.role != "teacher" or profile is None:\n        return set()\n    taught = db.session.query(TeachingAssignment.section_id).filter_by(\n        teacher_id=profile.id).distinct().all()\n    homeroom = db.session.query(SectionHomeroomTeacher.section_id).filter_by(\n        teacher_id=profile.id).all()\n    return {row[0] for row in taught} | {row[0] for row in homeroom}\n\n\n'

CHANGES = {
    "app/grading.py": [
        (
            "def allowed_assignment(assignment_id):\n",
            HELPER + "def allowed_assignment(assignment_id):\n",
        ),
        (
            '''    if current_user.role == "teacher":
        profile = db.session.query(TeacherProfile).filter_by(user_id=current_user.id).first()
        ids = db.session.query(TeachingAssignment.section_id).filter_by(teacher_id=profile.id if profile else -1)
        q = q.filter(Section.id.in_(ids))
    sections = q.all()
''',
            '''    if current_user.role == "teacher":
        q = q.filter(Section.id.in_(teacher_visible_section_ids()))
    sections = q.all()
''',
        ),
        (
            '''    q = db.session.query(TeachingAssignment).filter_by(section_id=section.id)
    if current_user.role == "teacher":
        profile = db.session.query(TeacherProfile).filter_by(user_id=current_user.id).first()
        q = q.filter_by(teacher_id=profile.id if profile else -1)
    assignments = q.order_by(TeachingAssignment.id).all()
    if current_user.role == "teacher" and not assignments:
        abort(403)
''',
            '''    # La consulta del boletín es por sección autorizada, no por asignatura propia.
    # El registro/edición de calificaciones mantiene allowed_assignment sin cambios.
    if current_user.role == "teacher" and section.id not in teacher_visible_section_ids():
        abort(403)
    assignments = (db.session.query(TeachingAssignment)
                   .filter_by(section_id=section.id)
                   .order_by(TeachingAssignment.id).all())
''',
        ),
    ],
    "app/final_reports.py": [
        (
            '''    # El documento reúne todas las asignaturas de cada estudiante. No exponerlo a docentes
    # de otras secciones ni a estudiantes hasta implementar permisos por boletín.
    if current_user.role not in ("admin", "staff", "director", "academic_secretary", *READ_ONLY_ROLES):
        abort(403)
    section = db.get_or_404(Section, section_id)
''',
            '''    # Los docentes pueden consultar el documento completo SOLO en sus secciones.
    # Se conserva el carácter de solo lectura y las restricciones de otros roles.
    if current_user.role == "teacher":
        from app.grading import teacher_visible_section_ids
        if section_id not in teacher_visible_section_ids():
            abort(403)
    elif current_user.role not in ("admin", "staff", "director", "academic_secretary", *READ_ONLY_ROLES):
        abort(403)
    section = db.get_or_404(Section, section_id)
''',
        ),
    ],
    "app/templates/grading/reports.html": [
        (
            '''{% if (current_user.role in ('admin', 'staff', 'director', 'academic_secretary') or readonly_mode) %}
<section class="mt-4 pt-3 border-top" aria-label="Boletín final definitivo">''',
            '''{% if (current_user.role in ('admin', 'staff', 'director', 'academic_secretary', 'teacher') or readonly_mode) %}
<section class="mt-4 pt-3 border-top" aria-label="Boletín final definitivo">''',
        ),
    ],
    "app/templates/grading/report_print.html": [
        (
            '''{% if limited %}<p class="no-print text-muted small">Vista docente: incluye únicamente asignaturas asignadas a tu cuenta.</p>{% endif %}''',
            '''{% if limited %}<p class="no-print text-muted small">Vista docente de consulta: incluye todas las asignaturas y módulos de esta sección. Solo puedes registrar notas en tus propias asignaciones.</p>{% endif %}''',
        ),
    ],
    "tests/test_boletin_final.py": [
        (
            '''def test_boletin_final_no_expuesto_a_estudiantes_ni_docentes(app, client):
    sid, _ = _setup(app)
    login(client, "student")
    assert client.get(f"/grading/final/section/{sid}").status_code == 403
    with client.session_transaction() as session:
        session.clear()
    login(client, "docente-final")
    assert client.get(f"/grading/final/section/{sid}").status_code == 403
''',
            '''def test_boletin_final_estudiante_denegado_docente_de_seccion_permitido(app, client):
    sid, _ = _setup(app)
    login(client, "student")
    assert client.get(f"/grading/final/section/{sid}").status_code == 403
    with client.session_transaction() as session:
        session.clear()
    login(client, "docente-final")
    assert client.get(f"/grading/final/section/{sid}").status_code == 200
''',
        ),
    ],
}


def transformations():
    results = {}
    for name, edits in CHANGES.items():
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            raise RuntimeError("Archivo necesario no encontrado o enlace no permitido: " + name)
        raw = path.read_bytes()
        has_crlf = b"\r\n" in raw
        original = raw.decode("utf-8").replace("\r\n", "\n")
        content = original
        for old, new in edits:
            if content.count(new) == 1:
                pass  # Ya instalado (el bloque nuevo puede contener el marcador antiguo).
            elif content.count(old) == 1:
                content = content.replace(old, new, 1)
            else:
                raise RuntimeError(
                    "La versión de " + name + " es diferente de la esperada. "
                    "No se hará ningún cambio; envía el ZIP más reciente."
                )
        if name.endswith(".py"):
            compile(content, name, "exec")
        encoded = content.replace("\n", "\r\n").encode("utf-8") if has_crlf else content.encode("utf-8")
        results[path] = (raw, encoded)

    if not TEST_SOURCE.is_file():
        raise RuntimeError("No se encontró el archivo de pruebas junto al instalador.")
    test_data = TEST_SOURCE.read_bytes()
    compile(test_data, "tests/test_docentes_boletin_completo.py", "exec")
    destination = ROOT / "tests/test_docentes_boletin_completo.py"
    if destination.exists():
        if destination.read_bytes() != test_data:
            raise RuntimeError("Ya existe una prueba con el mismo nombre y contenido diferente.")
    else:
        results[destination] = (None, test_data)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--aplicar", action="store_true", help="Instalar los cambios después de verificar.")
    args = parser.parse_args()
    try:
        results = transformations()
    except (RuntimeError, UnicodeError, SyntaxError) as exc:
        print("VERIFICACIÓN FALLIDA:", exc)
        return 1

    modified = {path: pair for path, pair in results.items() if pair[0] != pair[1]}
    if not modified:
        print("VERIFICACIÓN CORRECTA: la actualización ya está instalada.")
        return 0
    if not args.aplicar:
        print("VERIFICACIÓN CORRECTA: se pueden aplicar los cambios.")
        print("Archivos a actualizar:")
        for path in modified:
            print(" -", path.relative_to(ROOT))
        print("Para instalar: python scripts/instalar_boletin_docentes.py --aplicar")
        return 0

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_dir = ROOT / "respaldos_boletin_docentes" / stamp
    written = []
    try:
        for path, (previous, _) in modified.items():
            if previous is not None:
                backup = backup_dir / path.relative_to(ROOT)
                backup.parent.mkdir(parents=True, exist_ok=True)
                backup.write_bytes(previous)
        for path, (_, updated) in modified.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_name(path.name + ".boletin_docentes_tmp")
            try:
                temp.write_bytes(updated)
                os.replace(temp, path)
            finally:
                if temp.exists():
                    temp.unlink()
            written.append(path)
    except Exception:
        for path in reversed(written):
            previous = modified[path][0]
            if previous is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(previous)
        raise

    print("INSTALACIÓN CORRECTA.")
    print("Respaldos:", backup_dir)
    print("No se alteró la base de datos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
