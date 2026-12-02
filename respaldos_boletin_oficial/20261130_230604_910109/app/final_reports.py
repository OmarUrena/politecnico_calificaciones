"""Consulta de boletines definitivos de solo lectura.

No modifica notas ni decide automáticamente la promoción del estudiante.
Diseño: dos páginas tamaño carta horizontal (portada + rendimiento).
"""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from flask import Blueprint, abort, render_template, request
from flask_login import current_user, login_required
from app import db
from app.models import READ_ONLY_ROLES
from app.models import (
    Section, Enrollment, TeachingAssignment, OfficialGrade,
    TechnicalRA, TechnicalRAMark,
)
from app.grading import official_calculate, ra_visible, technical_total

final_reports_bp = Blueprint("final_reports", __name__, url_prefix="/grading/final")


def _round_int(n):
    if n is None:
        return None
    return int(Decimal(str(n)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _format_number(n):
    """No inventar cero cuando la nota aún no existe."""
    if n is None:
        return ""
    value = Decimal(str(n))
    return str(int(value)) if value == value.to_integral_value() else format(value, "f").rstrip("0").rstrip(".")


def _grade_num(section):
    name = str(section.grade.name).strip()
    return int(name[0]) if name and name[0].isdigit() else 0


def _sort_rows(section, courses, modules):
    """Usar el catálogo de orden instalado; para 3.º conservar el del registro."""
    if _grade_num(section) == 3:
        from app.grading import _clave_materia_tercero
        courses.sort(key=lambda item: (_clave_materia_tercero(item["name"]), item["name"].casefold()))
    else:
        try:
            from app.report_order import ordenar_filas_boletin
        except ImportError:
            # Sin catálogo no cambiar un orden histórico que ya se hubiera configurado.
            pass
        else:
            ordenar_filas_boletin(section, courses, modules)


def _signatures(section):
    director, docente = "", ""
    # Compatibilidad con versiones anteriores de la aplicación.
    from app import models
    director_model = getattr(models, "SchoolYearDirector", None)
    teacher_model = getattr(models, "SectionHomeroomTeacher", None)
    if director_model is not None:
        item = db.session.query(director_model).filter_by(year_id=section.year_id).first()
        director = item.name if item else ""
    if teacher_model is not None:
        item = db.session.query(teacher_model).filter_by(section_id=section.id).first()
        docente = item.teacher_name if item else ""
    return director, docente


def _period_average(scores, period):
    """Promedio visual por período: requiere los cuatro grupos registrados."""
    vals = []
    for group in range(1, 5):
        p = scores.get((group, period, "P"))
        rp = scores.get((group, period, "RP"))
        if p is None:
            return None
        vals.append(rp if p < 70 and rp is not None else p)
    return _round_int(sum(vals) / Decimal(4))


def _academic_row(assignment, enrollment_id, scores):
    from app.grading import official_calculate
    vals = {
        (g.group_number, g.period_number, g.kind): g.score
        for g in scores.get((enrollment_id, assignment.id), [])
    }
    calc = official_calculate(vals)
    cf, cec, cex = calc["cf"], vals.get((0, 0, "CEC")), vals.get((0, 0, "CEX"))
    periods = [_period_average(vals, p) for p in range(1, 5)]
    cec_half = Decimal(cec) * Decimal("0.5") if cec is not None else None
    cf_half = Decimal(cf) * Decimal("0.5") if cec is not None and cf is not None else None
    cf_thirty = Decimal(cf) * Decimal("0.3") if cex is not None and cf is not None else None
    cex_seventy = Decimal(cex) * Decimal("0.7") if cex is not None else None
    return {
        "name": assignment.course.name,
        "periods": periods,
        "cf": _format_number(cf),
        "cf_half": _format_number(cf_half),
        "cec": _format_number(cec),
        "cec_half": _format_number(cec_half),
        "ccf": _format_number(calc["ccf"]),
        "cf_thirty": _format_number(cf_thirty),
        "cex": _format_number(cex),
        "cex_seventy": _format_number(cex_seventy),
        "cexf": _format_number(calc["cexf"]),
        "esp": _format_number(vals.get((0, 0, "ESP"))),
        "status": calc["status"],
        "complete": calc["status"] in ("A", "R"),
        "display_result": _format_number(calc["result"]) if calc["status"] in ("A", "R") else "",
    }


def _module_row(assignment, enrollment_id, ras, marks):
    ra_list = ras.get(assignment.id, [])
    by_ra = {
        ra.id: marks.get((enrollment_id, ra.id), [])
        for ra in ra_list
    }
    total, complete, _ = technical_total(ra_list, by_ra, upto_period=4)
    vals = {ra.number: ra_visible(ra, by_ra[ra.id], upto_period=4) for ra in ra_list}
    return {
        "name": assignment.course.name,
        "values": vals,
        "total": str(total) if complete else "",
        "status": "A" if complete and total >= 70 else "",
        "complete": bool(complete and total >= 70),
        "unconfigured": not ra_list or sum(ra.maximum for ra in ra_list) != 100,
    }


def build_sheets(section, matricula_id=None):
    """Leer exclusivamente del esquema existente, sin INSERT/UPDATE/DELETE."""
    assignments = db.session.query(TeachingAssignment).filter_by(section_id=section.id).order_by(TeachingAssignment.id).all()
    academic = [a for a in assignments if a.course.kind == "academic"]
    technical = [a for a in assignments if a.course.kind == "technical"]
    q = db.session.query(Enrollment).filter_by(section_id=section.id)
    if matricula_id is not None:
        q = q.filter_by(id=matricula_id)
    enrollments = q.order_by(Enrollment.numero_orden.is_(None), Enrollment.numero_orden, Enrollment.id).all()
    eids = [e.id for e in enrollments]
    aids = [a.id for a in academic]
    tids = [a.id for a in technical]
    official = (db.session.query(OfficialGrade)
                .filter(OfficialGrade.enrollment_id.in_(eids), OfficialGrade.assignment_id.in_(aids)).all()) if eids and aids else []
    scores = defaultdict(list)
    for item in official:
        scores[(item.enrollment_id, item.assignment_id)].append(item)
    all_ras = (db.session.query(TechnicalRA)
               .filter(TechnicalRA.assignment_id.in_(tids)).order_by(TechnicalRA.number).all()) if tids else []
    ras = defaultdict(list)
    for item in all_ras:
        ras[item.assignment_id].append(item)
    all_ra_ids = [ra.id for ra in all_ras]
    all_marks = (db.session.query(TechnicalRAMark)
                 .filter(TechnicalRAMark.enrollment_id.in_(eids), TechnicalRAMark.ra_id.in_(all_ra_ids)).all()) if eids and all_ra_ids else []
    marks = defaultdict(list)
    for item in all_marks:
        marks[(item.enrollment_id, item.ra_id)].append(item)
    director, docente = _signatures(section)
    number_of_ra_columns = max([11] + [ra.number for ra in all_ras])
    grade_num = _grade_num(section)
    expected_academic = 9 if grade_num == 3 else 8
    # El estado global siempre requiere validación del cierre por la dirección.
    result = []
    for enrollment in enrollments:
        courses = [_academic_row(a, enrollment.id, scores) for a in academic]
        modules = [_module_row(a, enrollment.id, ras, marks) for a in technical]
        _sort_rows(section, courses, modules)
        missing = (
            len(courses) < expected_academic
            or any(not a["complete"] for a in courses)
            or any(not m["complete"] for m in modules)
        )
        result.append({
            "enrollment": enrollment, "courses": courses, "modules": modules,
            "director_name": director, "teacher_name": docente,
            "ra_columns": number_of_ra_columns,
            "review_text": "Calificaciones incompletas: revisar antes del cierre" if missing
                           else "Calificaciones completas: pendiente validación de cierre",
            "all_complete": not missing,
        })
    return result


@final_reports_bp.route("/section/<int:section_id>")
@login_required
def section_final(section_id):
    # Los docentes pueden consultar el documento completo SOLO en sus secciones.
    # Se conserva el carácter de solo lectura y las restricciones de otros roles.
    if current_user.role == "teacher":
        from app.grading import teacher_visible_section_ids
        if section_id not in teacher_visible_section_ids():
            abort(403)
    elif current_user.role not in ("admin", "staff", "director", "academic_secretary", *READ_ONLY_ROLES):
        abort(403)
    section = db.get_or_404(Section, section_id)
    matricula_id = request.args.get("matricula_id", type=int)
    sheets = build_sheets(section, matricula_id)
    if matricula_id is not None and not sheets:
        abort(404)
    return render_template("grading/final_print.html", section=section, sheets=sheets)
