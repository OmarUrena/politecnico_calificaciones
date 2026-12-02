"""Portal familiar: solamente alumnos vinculados por un administrador."""
from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required
from app import db
from app.models import GuardianStudentLink, StudentProfile, User
from app.student_portal import build_grades_for_profile

guardian_bp = Blueprint("guardian", __name__, url_prefix="/familia")


@guardian_bp.after_request
def never_cache_family_pages(response):
    response.headers["Cache-Control"] = "private, no-store, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


@guardian_bp.get("/mis-hijos")
@login_required
def index():
    if current_user.role != "guardian":
        abort(403)
    children = (db.session.query(GuardianStudentLink)
                .join(GuardianStudentLink.student)
                .join(StudentProfile.user)
                .filter(GuardianStudentLink.guardian_id == current_user.id,
                        User.role == "student", User.enabled.is_(True))
                .order_by(GuardianStudentLink.id)
                .all())
    return render_template("guardian/index.html", children=children)


@guardian_bp.get("/hijos/<int:student_id>/calificaciones")
@login_required
def grades(student_id):
    if current_user.role != "guardian":
        abort(403)
    # Buscar mediante ambos identificadores: nunca consultar notas de IDs sin vincular.
    link = (db.session.query(GuardianStudentLink)
            .join(GuardianStudentLink.student)
            .join(StudentProfile.user)
            .filter(User.role == "student", User.enabled.is_(True),
                    GuardianStudentLink.guardian_id == current_user.id,
                    GuardianStudentLink.student_id == student_id)
            .first())
    if link is None:
        abort(404)
    profile = link.student
    return render_template(
        "student/my_grades.html",
        profile=profile, years=build_grades_for_profile(profile),
        portal_title=f"Calificaciones de {profile.user.full_name}",
        portal_subtitle="Consulta familiar de resultados. Solo lectura.",
        portal_back="guardian.index",
    )
