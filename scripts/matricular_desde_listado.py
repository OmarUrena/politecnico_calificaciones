# -*- coding: utf-8 -*-
r"""
Importador seguro de matrículas existentes — 4.º A 2026-2027.

Ejecución desde la raíz del proyecto:
  .\.venv\Scripts\python.exe scripts\matricular_desde_listado.py
  .\.venv\Scripts\python.exe scripts\matricular_desde_listado.py --aplicar

El modo predeterminado NO cambia la base de datos.
"""
import argparse
import csv
from difflib import SequenceMatcher
from datetime import datetime
from pathlib import Path
import re
import sqlite3
import sys
import unicodedata

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from app import create_app, db
from app.models import Enrollment, Grade, SchoolYear, Section, StudentProfile, User

DEFAULT_FILE = BASE / "listados" / "4to_A_2026_2027.csv"


def normalize(raw):
    text = unicodedata.normalize("NFKD", str(raw or "").upper())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", text).split())


def read_list(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    if not rows:
        raise ValueError("El CSV no contiene estudiantes.")
    needed = {"numero_orden", "nombre_completo", "grado", "seccion", "anio_escolar"}
    if not needed.issubset(set(rows[0])):
        raise ValueError(f"Faltan columnas: {', '.join(sorted(needed - set(rows[0])))}")
    seen_order, seen_name = set(), set()
    result = []
    for line_no, row in enumerate(rows, start=2):
        name = (row.get("nombre_completo") or "").strip()
        try:
            order = int((row.get("numero_orden") or "").strip())
        except ValueError:
            raise ValueError(f"Línea {line_no}: número de orden inválido.")
        if order < 1 or order in seen_order:
            raise ValueError(f"Línea {line_no}: número de orden repetido o inválido ({order}).")
        key = normalize(name)
        if not key or key in seen_name:
            raise ValueError(f"Línea {line_no}: nombre vacío o duplicado: {name!r}.")
        if (normalize(row.get("seccion")) != "A" or
                normalize(row.get("grado")) not in {"4", "4 O", "4 TO", "4TO", "4 RO", "4RO", "CUARTO"} or
                re.findall(r"\d{4}", row.get("anio_escolar") or "") != ["2026", "2027"]):
            raise ValueError(f"Línea {line_no}: grado/sección/año no corresponden a 4.º A (2026-2027).")
        result.append((order, name, key))
        seen_order.add(order)
        seen_name.add(key)
    return sorted(result)


def print_sections():
    """Muestra las secciones creadas sin consultar datos de estudiantes."""
    print(f"Base SQLite consultada: {db.engine.url.database}")
    print("\nSECCIONES DISPONIBLES EN ESTA BASE DE DATOS:")
    sections = Section.query.order_by(Section.year_id, Section.grade_id, Section.id).all()
    if not sections:
        print("  (No hay secciones registradas en la base de datos consultada.)")
    for section in sections:
        print(f"  ID {section.id}: {section.grade.name} | {section.name} | {section.year.name}")
    print("\nEl ID es el identificador de la sección en tu base de datos.")
    print("Para seleccionar una sección explícitamente utiliza --seccion-id NUMERO.")


def section_is_a(raw):
    """Admite 'A', 'Sección A', '4to A', '4.º A' y variantes simples."""
    text = normalize(raw)
    if text in {"A", "SECCION A"}:
        return True
    words = text.split()
    if not words or words[-1] != "A":
        return False
    return words[0].startswith("4") or words[0] in {"CUARTO", "SECCION"}


def locate_section(section_id=None):
    years = [y for y in SchoolYear.query.all()
             if re.findall(r"\d{4}", y.name) == ["2026", "2027"]]
    if len(years) != 1:
        print_sections()
        raise ValueError("No se encontró un único año 2026-2027 en Años escolares.")

    grades = [g for g in Grade.query.all()
              if normalize(g.name).startswith("4") or normalize(g.name) == "CUARTO"]
    if len(grades) != 1:
        print_sections()
        raise ValueError("No se encontró un único grado 4.º. Revisa Gestión académica → Grados.")

    sections = Section.query.filter_by(year_id=years[0].id, grade_id=grades[0].id).all()

    if section_id is not None:
        selected = next((s for s in sections if s.id == section_id), None)
        if selected is None:
            print_sections()
            raise ValueError(
                f"La sección ID {section_id} no pertenece a 4.º del año 2026-2027. "
                "No se realizará ninguna matrícula.")
        print(f"Sección seleccionada: ID {selected.id} · "
              f"{selected.grade.name} / {selected.name} / {selected.year.name}")
        return years[0], selected

    matches = [s for s in sections if section_is_a(s.name)]
    if len(matches) != 1:
        print("\nNo se encontró exactamente una sección que coincida con '4.º A (2026-2027)'.")
        print("Secciones asociadas a 4.º y 2026-2027:")
        if not sections:
            print("  (No hay ninguna vinculada a este grado y año.)")
        for s in sections:
            print(f"  ID {s.id}: {s.grade.name} | {s.name} | {s.year.name}")
        print_sections()
        raise ValueError(
            "Selecciona la sección existente usando su ID: "
            "scripts/matricular_desde_listado.py --seccion-id NUMERO "
            "(primero sin --aplicar).")
    return years[0], matches[0]


def backup_database():
    url = db.engine.url
    if url.get_backend_name() != "sqlite":
        raise ValueError("No se puede hacer copia automática: no es SQLite. Crea un respaldo manual.")
    path = Path(url.database or "")
    if not path.is_file():
        raise ValueError(f"No se encontró la base SQLite: {path}")
    dest_dir = BASE / "instance" / "backups"
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / ("antes_matricular_4A_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".db")
    src = sqlite3.connect(str(path))
    try:
        dst = sqlite3.connect(str(target))
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    print("Copia de seguridad creada:", target)
    return target


def suggested_profiles(key, profiles, limit=4):
    """Sugerencias SOLO para inspección, nunca asignaciones automáticas."""
    def similarity(other):
        tokens_a = sorted(key.split())
        tokens_b = sorted(other.split())
        ordered = SequenceMatcher(None, key, other).ratio()
        reordered = SequenceMatcher(None, " ".join(tokens_a), " ".join(tokens_b)).ratio()
        shared = len(set(tokens_a) & set(tokens_b))
        union = len(set(tokens_a) | set(tokens_b)) or 1
        return max(ordered, reordered, 0.72 * (shared / union) + 0.28 * reordered)

    scored = []
    for profile in profiles:
        other = normalize(profile.user.full_name)
        if not other:
            continue
        scored.append((similarity(other), profile))
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[:limit]


def run(path, apply, section_id=None, listar_secciones=False, sugerencias=False):
    if apply and sugerencias:
        raise ValueError("Usa --sugerencias sin --aplicar: es exclusivamente un diagnóstico.")
    app = create_app()
    with app.app_context():
        if listar_secciones:
            print_sections()
            return 0

        rows = read_list(path)
        year, section = locate_section(section_id)
        all_profiles = StudentProfile.query.all()
        index = {}
        for student in all_profiles:
            index.setdefault(normalize(student.user.full_name), []).append(student)

        errors, plan = [], []
        for order, display_name, key in rows:
            found = index.get(key, [])
            if len(found) == 0:
                errors.append(f"N.º {order}: no coincide con una ficha existente: {display_name}")
                if sugerencias:
                    print(f"\\nPOSIBLES COINCIDENCIAS PARA N.º {order} ({display_name}):")
                    for score, profile in suggested_profiles(key, all_profiles):
                        print(f"  Perfil ID {profile.id} | {profile.user.full_name} "
                              f"| similitud aproximada {score:.0%}")
                    print("  Verifica cada persona en Estudiantes. "
                          "Estas sugerencias NO matriculan automáticamente.")
                continue
            if len(found) > 1:
                errors.append(f"N.º {order}: hay {len(found)} fichas con ese nombre: {display_name}")
                continue
            student = found[0]
            enrollments = (Enrollment.query.join(Section, Enrollment.section_id == Section.id)
                           .filter(Enrollment.student_id == student.id, Section.year_id == year.id).all())
            other = [e for e in enrollments if e.section_id != section.id]
            if other:
                errors.append(f"N.º {order}: ya está matriculado/a en otra sección de 2026-2027: {display_name}")
                continue
            existing = next((e for e in enrollments if e.section_id == section.id), None)
            plan.append((order, display_name, student, existing))

        current = Enrollment.query.filter_by(section_id=section.id).all()
        planned_ids = {student.id for _, _, student, _ in plan}
        planned_numbers = {order for order, _, _, _ in plan}
        for current_enrollment in current:
            if (current_enrollment.numero_orden in planned_numbers
                    and current_enrollment.student_id not in planned_ids):
                errors.append(f"El N.º {current_enrollment.numero_orden} ya está ocupado por otro "
                              f"estudiante de 4.º A: {current_enrollment.student.user.full_name}")
        if len(plan) != len(rows):
            errors.append("No se pudieron identificar todos los estudiantes.")
        if errors:
            print("\nNO SE MODIFICÓ NADA. Corrige estas coincidencias antes de aplicar:")
            for error in errors:
                print(" -", error)
            return 2

        create_count = sum(e is None for _, _, _, e in plan)
        change_count = sum(e is not None and e.numero_orden != order for order, _, _, e in plan)
        same_count = len(plan) - create_count - change_count
        print(f"\n4.º A · 2026-2027 · {len(rows)} estudiantes identificados por nombre completo.")
        print(f"Por crear: {create_count} matrículas | Por actualizar: {change_count} órdenes | "
              f"Sin cambios: {same_count}")
        for order, name, _, existing in plan:
            status = "NUEVA" if existing is None else (
                "ACTUALIZAR" if existing.numero_orden != order else "IGUAL")
            print(f"{order:02d} | {name} | {status}")

        if not apply:
            print("\nVISTA PREVIA: no se escribió en SQLite.")
            print("Revisa los nombres y, si están correctos, ejecuta de nuevo con --aplicar.")
            return 0

        if create_count == 0 and change_count == 0:
            print("\nNo hay cambios que aplicar.")
            return 0
        backup_database()
        try:
            # Libera primero los números de orden actuales para permitir intercambios seguros.
            for _, _, _, existing in plan:
                if existing is not None and existing.numero_orden is not None:
                    existing.numero_orden = None
            db.session.flush()
            for order, _, student, existing in plan:
                if existing is None:
                    existing = Enrollment(student_id=student.id,
                                          section_id=section.id,
                                          numero_orden=None)
                    db.session.add(existing)
            db.session.flush()
            # Ya no hay colisiones con matriculados ajenos al listado (comprobado arriba).
            for order, _, student, existing in plan:
                target = existing
                if target is None:
                    target = Enrollment.query.filter_by(
                        student_id=student.id, section_id=section.id).one()
                target.numero_orden = order
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        print(f"\nOK: 4.º A matriculado: {create_count} matrículas nuevas y "
              f"{change_count} números actualizados. No se crearon usuarios ni se cambiaron códigos.")
        return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Previsualizar o aplicar matrícula de 4.º A.")
    parser.add_argument("--archivo", type=Path, default=DEFAULT_FILE)
    parser.add_argument("--aplicar", action="store_true", help="Aplicar cambios (crea backup SQLite).")
    parser.add_argument("--listar-secciones", action="store_true",
                        help="Mostrar los ID reales de las secciones sin modificar nada.")
    parser.add_argument("--seccion-id", type=int,
                        help="Usar el ID exacto de una sección ya existente (debe ser 4.º, 2026-2027).")
    parser.add_argument("--sugerencias", action="store_true",
                        help="Mostrar nombres parecidos para los no encontrados. SOLO LECTURA.")
    args = parser.parse_args()
    try:
        sys.exit(run(args.archivo.resolve(), args.aplicar, args.seccion_id,
                     args.listar_secciones, args.sugerencias))
    except (ValueError, OSError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        sys.exit(2)
