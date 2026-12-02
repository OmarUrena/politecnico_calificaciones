"""Acta final de calificaciones: consulta de solo lectura del registro MINERD.

La vista no acredita la promoción ni altera datos. Las recuperaciones y módulos
utilizan los mismos cálculos del boletín final del proyecto.
"""
from math import ceil

from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required

from app import db
from app.models import READ_ONLY_ROLES
from app.models import Section, TeachingAssignment
from app.final_reports import build_sheets, _sort_rows, _grade_num
from app.grading import _clave_materia_tercero
from app.report_order import _indice_academico

actas_bp = Blueprint("actas", __name__, url_prefix="/grading/actas")

MATERIAS_3 = (
    ("ESP", "Lengua Española"),
    ("ING", "Lenguas Extranjeras - Inglés"),
    ("FRA", "Lenguas Extranjeras - Francés"),
    ("MAT", "Matemática"),
    ("SOC", "Ciencias Sociales"),
    ("NAT", "Ciencias de la Naturaleza - Ciencias Físicas"),
    ("ART", "Educación Artística"),
    ("ED.F.", "Educación Física"),
    ("FIHR", "Formación Integral Humana y Religiosa"),
)
MATERIAS_TECNICAS = {
    4: (
        ("ESP", "Lengua Española"), ("ING", "Inglés"),
        ("MAT", "Matemática"), ("SOC", "Ciencias Sociales"),
        ("NAT", "Ciencias de la Naturaleza - Biología"),
        ("ART", "Educación Artística"), ("ED.F.", "Educación Física"),
        ("FIHR", "Formación Integral Humana y Religiosa"),
    ),
    5: (
        ("ESP", "Lengua Española"), ("ING", "Inglés Técnico"),
        ("MAT", "Matemática"), ("SOC", "Ciencias Sociales"),
        ("NAT", "Ciencias de la Naturaleza - Química"),
        ("ART", "Educación Artística"), ("ED.F.", "Educación Física"),
        ("FIHR", "Formación Integral Humana y Religiosa"),
    ),
    6: (
        ("ESP", "Lengua Española"), ("ING", "Inglés Técnico"),
        ("MAT", "Matemática"), ("SOC", "Ciencias Sociales"),
        ("NAT", "Ciencias de la Naturaleza - Física"),
        ("ART", "Educación Artística"), ("ED.F.", "Educación Física"),
        ("FIHR", "Formación Integral Humana y Religiosa"),
    ),
}
SCHOOL_NAME = "POLITÉCNICO PROF. PLINIO RAFAEL MARTÍNEZ LUZÓN"
SCHOOL_CODE = "15674"
REGIONAL = "08"
DISTRICT = "08-04"


def _indice_asignatura(nombre, grado):
    indice = (_clave_materia_tercero(nombre) if grado == 3
              else _indice_academico(nombre))
    return indice if indice is not None and 0 <= indice < (9 if grado == 3 else 8) else None


def _lista_asignaciones(section):
    """Nombres de asignaturas/módulos, incluso si la sección aún no tiene alumnos."""
    assignments = (
        db.session.query(TeachingAssignment)
        .filter_by(section_id=section.id)
        .order_by(TeachingAssignment.id)
        .all()
    )
    academic = [{"name": a.course.name} for a in assignments if a.course.kind == "academic"]
    technical = [{"name": a.course.name} for a in assignments if a.course.kind == "technical"]
    _sort_rows(section, academic, technical)
    return academic, technical


def _columnas_academicas(section, reference):
    """Materias oficiales + asignaciones desconocidas/duplicadas, sin eliminar notas."""
    grade = _grade_num(section)
    base = MATERIAS_3 if grade == 3 else MATERIAS_TECNICAS[grade]
    result = [{"code": code, "name": label, "position": None} for code, label in base]
    seen = set()
    for index, course in enumerate(reference):
        subject_index = _indice_asignatura(course["name"], grade)
        if subject_index is not None and subject_index not in seen:
            result[subject_index]["position"] = index
            seen.add(subject_index)
        else:
            result.append({
                "code": f"EX{len(result) - len(base) + 1}",
                "name": course["name"], "position": index,
            })
    return result


def _paginate_40(sheets):
    """Hasta 40 espacios por hoja, conservando números manuales y sin inventarlos."""
    assigned = {}
    unnumbered = []
    for sheet in sheets:
        number = sheet["enrollment"].numero_orden
        if isinstance(number, int) and number > 0 and number not in assigned:
            assigned[number] = sheet
        else:
            unnumbered.append(sheet)

    # Quienes no tienen orden se añaden al final sin presentar un número inventado.
    next_slot = max(assigned, default=0) + 1
    for sheet in unnumbered:
        assigned[next_slot] = sheet
        next_slot += 1

    page_count = max(1, ceil(max(assigned, default=0) / 40))
    pages = []
    for page_index in range(page_count):
        start = 40 * page_index + 1
        rows = []
        for position in range(start, start + 40):
            sheet = assigned.get(position)
            display = (
                sheet["enrollment"].numero_orden
                if sheet is not None and sheet["enrollment"].numero_orden is not None
                else ("S/N" if sheet is not None else position)
            )
            rows.append({"number": display, "sheet": sheet})
        pages.append({"number": page_index + 1, "rows": rows})
    return pages, len(unnumbered)


def build_acta(section):
    """Construye el acta en memoria; no escribe en la base de datos."""
    grade = _grade_num(section)
    if grade not in (3, 4, 5, 6):
        raise ValueError("Solo están disponibles actas de 3.º a 6.º.")

    sheets = build_sheets(section)
    academic_refs, technical_refs = (
        (sheets[0]["courses"], sheets[0]["modules"])
        if sheets else _lista_asignaciones(section)
    )
    subjects = _columnas_academicas(section, academic_refs)
    modules = [{"code": f"M{index}", "name": module["name"], "position": index - 1}
               for index, module in enumerate(technical_refs, 1)]

    pages, without_number = _paginate_40(sheets)
    for page in pages:
        for row in page["rows"]:
            sheet = row["sheet"]
            if sheet is None:
                row["grades"] = [None] * len(subjects)
                row["modules"] = [None] * len(modules)
                continue
            course_rows = sheet["courses"]
            module_rows = sheet["modules"]
            row["grades"] = [
                course_rows[c["position"]] if c["position"] is not None
                and c["position"] < len(course_rows) else None
                for c in subjects
            ]
            row["modules"] = [
                module_rows[m["position"]] if m["position"] < len(module_rows) else None
                for m in modules
            ]

    director = sheets[0]["director_name"] if sheets else ""
    if not sheets:
        from app.models import SchoolYearDirector
        stored = db.session.query(SchoolYearDirector).filter_by(year_id=section.year_id).first()
        director = stored.name if stored else ""

    return {
        "section": section, "subjects": subjects, "modules": modules,
        "pages": pages, "director_name": director,
        "without_number": without_number, "grade": grade,
        "school_name": SCHOOL_NAME, "school_code": SCHOOL_CODE,
        "regional": REGIONAL, "district": DISTRICT,
        "pending_review": True,
    }


@actas_bp.route("/section/<int:section_id>")
@login_required
def section_acta(section_id):
    # Documento de toda la sección: restringido a administración y personal autorizado.
    if current_user.role not in ("admin", "staff", "director", "academic_secretary", *READ_ONLY_ROLES):
        abort(403)
    section = db.get_or_404(Section, section_id)
    if _grade_num(section) not in (3, 4, 5, 6):
        abort(404)
    context = build_acta(section)
    return render_template("grading/acta_print.html", **context)
