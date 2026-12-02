"""Registrar cambios administrativos sin guardar contraseñas ni datos privados.

Los cambios de notas cuentan con auditorías históricas especializadas,
presentadas junto con estos eventos en la bitácora administrativa.
"""
from flask import has_request_context
from flask_login import current_user
from sqlalchemy import event, inspect as sa_inspect
from sqlalchemy.orm import Session
from app.models import (
    ChangeLog, User, StudentProfile, TeacherProfile, PersonDetails,
    Enrollment, TeachingAssignment, SchoolYear, Grade, Section, Course,
    EvaluationComponent, TechnicalRA, SchoolYearDirector, SectionHomeroomTeacher,
)

# Campo -> descripción legible. Campos personales sensibles se registran
# únicamente por nombre, nunca con su contenido.
WATCHED = {
    User: ("Usuario", {
        "username": "usuario", "full_name": "nombre", "email": "correo",
        "role": "rol", "enabled": "estado", "password_hash": "contraseña",
    }),
    StudentProfile: ("Ficha de estudiante", {"code": "código"}),
    TeacherProfile: ("Ficha de docente", {"code": "código"}),
    PersonDetails: ("Datos personales", {
        "document": "documento", "birth_date": "fecha de nacimiento",
        "nationality": "nacionalidad", "address": "dirección",
        "phone": "teléfono", "occupation": "ocupación", "notes": "observaciones",
        "specialty": "especialidad", "qualification": "titulación",
        "hire_date": "fecha de contratación", "entry_date": "fecha de ingreso",
        "guardian1_name": "tutor 1", "guardian1_phone": "teléfono tutor 1",
        "guardian1_relationship": "parentesco tutor 1",
        "guardian2_name": "tutor 2", "guardian2_phone": "teléfono tutor 2",
        "guardian2_relationship": "parentesco tutor 2",
        "photo_filename": "fotografía",
    }),
    Enrollment: ("Matrícula", {
        "student_id": "estudiante ID", "section_id": "sección ID",
        "numero_orden": "número de orden",
    }),
    TeachingAssignment: ("Asignación docente", {
        "teacher_id": "docente ID", "section_id": "sección ID",
        "course_id": "materia ID",
    }),
    SchoolYear: ("Año escolar", {"name": "nombre"}),
    Grade: ("Grado", {"name": "nombre"}),
    Section: ("Sección", {"name": "nombre", "year_id": "año ID", "grade_id": "grado ID"}),
    Course: ("Asignatura o módulo", {
        "name": "nombre", "code": "código", "kind": "tipo",
    }),
    EvaluationComponent: ("Componente de evaluación", {
        "course_id": "materia ID", "name": "nombre", "weight": "ponderación",
        "position": "posición",
    }),
    TechnicalRA: ("Ponderación de RA", {
        "assignment_id": "asignación ID", "number": "RA", "maximum": "máximo",
    }),
    SchoolYearDirector: ("Director del año escolar", {
        "year_id": "año ID", "name": "director",
    }),
    SectionHomeroomTeacher: ("Maestro encargado", {
        "section_id": "sección ID", "teacher_id": "docente ID",
        "teacher_name": "nombre",
    }),
}
PRIVATE_MODELS = (PersonDetails,)
PRIVATE_FIELDS = {"password_hash", "email"}
# Solo se registran cambios solicitados por usuarios autenticados en una petición HTTP.


def _safe_value(model, attr, value):
    if model in PRIVATE_MODELS or attr in PRIVATE_FIELDS:
        return "(actualizado)" if value is not None else "(vacío)"
    if value is None:
        return "(vacío)"
    text = str(value)
    return text[:100] + ("…" if len(text) > 100 else "")


@event.listens_for(Session, "after_flush")
def capture_changes(session, flush_context):
    if not has_request_context() or not current_user.is_authenticated:
        return
    # Antes de ejecutar la migración, las demás acciones siguen funcionando.
    # No se escribe un registro que no tenga tabla en SQLite.
    if not sa_inspect(session.connection()).has_table(ChangeLog.__tablename__):
        return
    actor_id = current_user.id
    changes = []
    for obj in list(session.new) + list(session.dirty) + list(session.deleted):
        model = type(obj)
        if model not in WATCHED:
            continue
        label, fields = WATCHED[model]
        state = sa_inspect(obj)
        if obj in session.new:
            action = "Creación"
            # No registrar información privada ni contraseñas.
            summary = f"Se creó un registro de {label.lower()}."
        elif obj in session.deleted:
            action = "Eliminación"
            summary = f"Se eliminó un registro de {label.lower()}."
        else:
            action = "Edición"
            parts = []
            for attr, human_name in fields.items():
                history = state.attrs[attr].history
                if not history.has_changes():
                    continue
                old = history.deleted[0] if history.deleted else None
                new = history.added[0] if history.added else getattr(obj, attr)
                if attr in PRIVATE_FIELDS or model in PRIVATE_MODELS:
                    parts.append(f"{human_name} (actualizado, valor reservado)")
                else:
                    parts.append(f"{human_name}: {_safe_value(model, attr, old)} → {_safe_value(model, attr, new)}")
            if not parts:
                continue
            summary = "; ".join(parts)[:1500]
        changes.append(ChangeLog(
            actor_id=actor_id, action=action, entity=label,
            record_id=state.identity[0] if state.identity else None,
            summary=summary))
    if changes:
        session.add_all(changes)
