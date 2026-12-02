"""Bitácora administrativa: cambios históricos de notas + cambios generales futuros."""
from datetime import timezone
from flask import Blueprint, abort, render_template, request
from flask_login import login_required, current_user
from app import db
from app.models import (
    User, Enrollment, TeachingAssignment, GradeAudit, OfficialGradeAudit,
    TechnicalRAMarkAudit, TechnicalRA, ChangeLog,
)

audit_bp = Blueprint("audit", __name__, url_prefix="/admin/auditoria")
CATEGORIES = ("Todos", "Calificaciones", "RA", "Administración")
MAX_PER_SOURCE = 200


def _as_text(value):
    if value is None:
        return "—"
    try:
        return str(int(value)) if value == int(value) else str(value)
    except (TypeError, ValueError):
        return str(value)


def _stamp(dt):
    if dt is None:
        return 0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


@audit_bp.route("/")
@login_required
def index():
    if current_user.role != "admin":
        abort(403)

    category = request.args.get("tipo", "Todos")
    if category not in CATEGORIES:
        abort(400)
    records = []
    if category in ("Todos", "Administración"):
        for item in (db.session.query(ChangeLog)
                     .order_by(ChangeLog.changed_at.desc(), ChangeLog.id.desc())
                     .limit(MAX_PER_SOURCE).all()):
            records.append(dict(date=item.changed_at, actor_id=item.actor_id,
                                category="Administración", action=item.action,
                                subject=f"{item.entity} #{item.record_id or '—'}",
                                detail=item.summary))
    grade_rows = []
    official_rows = []
    ra_rows = []
    if category in ("Todos", "Calificaciones"):
        grade_rows = (db.session.query(GradeAudit)
                      .order_by(GradeAudit.changed_at.desc(), GradeAudit.id.desc())
                      .limit(MAX_PER_SOURCE).all())
        official_rows = (db.session.query(OfficialGradeAudit)
                         .order_by(OfficialGradeAudit.changed_at.desc(),
                                   OfficialGradeAudit.id.desc())
                         .limit(MAX_PER_SOURCE).all())
    if category in ("Todos", "RA"):
        ra_rows = (db.session.query(TechnicalRAMarkAudit)
                   .order_by(TechnicalRAMarkAudit.changed_at.desc(),
                             TechnicalRAMarkAudit.id.desc())
                   .limit(MAX_PER_SOURCE).all())

    eid_set = {r.enrollment_id for r in grade_rows + official_rows + ra_rows}
    aid_set = {r.assignment_id for r in grade_rows + official_rows}
    ra_set = {r.ra_id for r in ra_rows}
    ras = (db.session.query(TechnicalRA).filter(TechnicalRA.id.in_(ra_set)).all()
           if ra_set else [])
    ra_map = {ra.id: ra for ra in ras}
    aid_set.update(ra.assignment_id for ra in ras)
    enrollments = (db.session.query(Enrollment).filter(Enrollment.id.in_(eid_set)).all()
                   if eid_set else [])
    assignment_rows = (db.session.query(TeachingAssignment)
                       .filter(TeachingAssignment.id.in_(aid_set)).all()
                       if aid_set else [])
    enrollment_names = {e.id: e.student.user.full_name for e in enrollments}
    assignment_names = {a.id: a.course.name for a in assignment_rows}

    for item in grade_rows:
        records.append(dict(
            date=item.changed_at, actor_id=item.actor_id,
            category="Calificaciones", action="Nota de hoja anterior",
            subject=f"{enrollment_names.get(item.enrollment_id, 'Matrícula #'+str(item.enrollment_id))} · "
                    f"{assignment_names.get(item.assignment_id, 'Asignación #'+str(item.assignment_id))}",
            detail=f"Componente #{item.component_id}: "
                   f"{_as_text(item.old_score)} → {_as_text(item.new_score)}"))
    for item in official_rows:
        location = (f"Grupo {item.group_number}, P{item.period_number}, {item.kind}"
                    if item.group_number else item.kind)
        records.append(dict(
            date=item.changed_at, actor_id=item.actor_id,
            category="Calificaciones", action="Nota MINERD",
            subject=f"{enrollment_names.get(item.enrollment_id, 'Matrícula #'+str(item.enrollment_id))} · "
                    f"{assignment_names.get(item.assignment_id, 'Asignación #'+str(item.assignment_id))}",
            detail=f"{location}: {_as_text(item.old_score)} → {_as_text(item.new_score)}"))
    for item in ra_rows:
        ra = ra_map.get(item.ra_id)
        module = assignment_names.get(ra.assignment_id, "Módulo") if ra else "Módulo"
        records.append(dict(
            date=item.changed_at, actor_id=item.actor_id,
            category="RA", action="Nota de módulo",
            subject=f"{enrollment_names.get(item.enrollment_id, 'Matrícula #'+str(item.enrollment_id))} · {module}",
            detail=f"RA{ra.number if ra else '?'} / oportunidad {item.attempt}: "
                   f"{item.old_value or '—'} → {item.new_value or '—'}"
                   f" (período {item.new_period or '—'})"))

    records.sort(key=lambda row: _stamp(row["date"]), reverse=True)
    records = records[:300]
    actor_ids = {row["actor_id"] for row in records}
    user_rows = (db.session.query(User).filter(User.id.in_(actor_ids)).all()
                 if actor_ids else [])
    actors = {user.id: f"{user.full_name} ({user.username})" for user in user_rows}
    return render_template("admin/audit.html", records=records, actors=actors,
                           category=category, categories=CATEGORIES)
