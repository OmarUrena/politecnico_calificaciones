"""Autorización de tutores, auditoría y prohibición de acceso a terceros."""
import re
from decimal import Decimal

from werkzeug.security import generate_password_hash
from app import db
from app.models import (
    User, StudentProfile, GuardianStudentLink, SchoolYear, Grade, Section,
    Enrollment, TeacherProfile, Course, TeachingAssignment, OfficialGrade,
    ChangeLog,
)


def csrf(client, url):
    page = client.get(url)
    assert page.status_code == 200
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))
    assert match, url
    return match.group(1)


def enter(client, username):
    result = client.post("/auth/login", data={
        "csrf_token": csrf(client, "/auth/login"),
        "username": username,
        "password": "Prueba12345!",
    }, follow_redirects=True)
    assert result.status_code == 200


def logout(client):
    result = client.post("/auth/logout", data={"csrf_token": csrf(client, "/dashboard")})
    assert result.status_code == 302


def seed(app):
    with app.app_context():
        guardian = User(
            username="tutor1", email="tutor1@example.test",
            full_name="Tutor autorizado", role="guardian",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
        guardian2 = User(
            username="tutor2", email="tutor2@example.test",
            full_name="Segundo tutor", role="guardian",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
        pupil2 = User(
            username="alumno2", email="alumno2@example.test",
            full_name="Segundo alumno", role="student",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
        outsider = User(
            username="alumno3", email="alumno3@example.test",
            full_name="Alumno no autorizado", role="student",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
        year = SchoolYear(name="2026-2027")
        grade = Grade(name="3ro.")
        teacher = User(
            username="docente_tutor", email="docente_tutor@example.test",
            full_name="Docente de prueba", role="teacher",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
        db.session.add_all([guardian, guardian2, pupil2, outsider, year, grade, teacher])
        db.session.flush()
        students = [
            db.session.query(User).filter_by(username="student").one(),
            pupil2, outsider,
        ]
        profiles = [
            StudentProfile(user_id=stu.id, code=f"FAMILIA-{i}")
            for i, stu in enumerate(students, start=1)
        ]
        section = Section(name="A", grade_id=grade.id, year_id=year.id)
        teacher_profile = TeacherProfile(user_id=teacher.id, code="DOC-FAM")
        course = Course(name="Matemática", code="MAT-FAM", kind="academic")
        db.session.add_all([*profiles, section, teacher_profile, course])
        db.session.flush()
        enrollments = [
            Enrollment(student_id=stu.id, section_id=section.id, numero_orden=i)
            for i, stu in enumerate(profiles, start=1)
        ]
        assignment = TeachingAssignment(
            section_id=section.id, teacher_id=teacher_profile.id, course_id=course.id)
        db.session.add_all([*enrollments, assignment])
        db.session.flush()
        for enrollment, score in zip(enrollments, [81, 92, 37]):
            db.session.add(OfficialGrade(
                enrollment_id=enrollment.id, assignment_id=assignment.id,
                group_number=1, period_number=1, kind="P",
                score=Decimal(str(score)), updated_by_id=teacher.id))
        db.session.commit()
        return guardian.id, guardian2.id, tuple(p.id for p in profiles), assignment.id


def link(client, guardian_id, student_id):
    url = f"/admin/users/{guardian_id}/hijos/{student_id}/agregar"
    return client.post(url, data={
        "csrf_token": csrf(client, f"/admin/users/{guardian_id}/hijos?q=FAMILIA-")
    }, follow_redirects=True)


def test_administrator_can_create_guardian_account(client, app):
    enter(client, "admin")
    create_url = "/admin/users/new"
    page = client.get(create_url).get_data(as_text=True)
    assert "Padre/Madre/Tutor" in page
    result = client.post(create_url, data={
        "csrf_token": csrf(client, create_url),
        "username": "responsable",
        "full_name": "Responsable de prueba",
        "email": "responsable@example.com",
        "role": "guardian",
        "enabled": "y",
        "password": "Prueba12345!",
    }, follow_redirects=True)
    assert result.status_code == 200
    assert "Vincular hijos" in result.get_data(as_text=True)
    with app.app_context():
        assert User.query.filter_by(username="responsable").one().role == "guardian"


def test_guardian_without_links_sees_safe_message_and_no_other_pages(client, app):
    guardian_id, _, students, assignment = seed(app)
    enter(client, "tutor1")
    page = client.get("/familia/mis-hijos")
    assert page.status_code == 200
    assert "no hay estudiantes vinculados" in page.get_data(as_text=True)
    assert "Vincular hijos" not in page.get_data(as_text=True)
    assert client.get("/student/mis-calificaciones").status_code == 403
    assert client.get("/admin/users").status_code == 403
    assert client.get("/admin/auditoria/").status_code == 403
    assert client.get("/academic/").status_code == 403
    assert client.get(f"/grading/official/{assignment}").status_code == 403
    assert client.get(f"/familia/hijos/{students[0]}/calificaciones").status_code == 404
    assert client.get(f"/familia/hijos/{students[2]}/calificaciones").status_code == 404
    logout(client)


def test_guardian_sees_only_linked_children_and_grades(client, app):
    guardian_id, _, students, assignment = seed(app)
    enter(client, "admin")
    assert link(client, guardian_id, students[0]).status_code == 200
    assert link(client, guardian_id, students[1]).status_code == 200
    logout(client)
    enter(client, "tutor1")
    page = client.get("/familia/mis-hijos")
    html = page.get_data(as_text=True)
    assert "Estudiante de prueba" in html
    assert "Segundo alumno" in html
    assert "Alumno no autorizado" not in html
    first = client.get(f"/familia/hijos/{students[0]}/calificaciones")
    assert first.status_code == 200
    first_html = first.get_data(as_text=True)
    assert "Calificaciones de Estudiante de prueba" in first_html
    assert re.search(r"<td>\s*81\s*</td>", first_html)
    assert not re.search(r"<td>\s*(?:92|37)\s*</td>", first_html)
    assert "no-store" in first.headers["Cache-Control"]
    second = client.get(f"/familia/hijos/{students[1]}/calificaciones")
    second_html = second.get_data(as_text=True)
    assert re.search(r"<td>\s*92\s*</td>", second_html)
    assert not re.search(r"<td>\s*81\s*</td>", second_html)
    assert client.get(f"/familia/hijos/{students[2]}/calificaciones").status_code == 404


def test_guardian_cannot_write_or_explore_other_endpoints(client, app):
    guardian_id, _, students, assignment = seed(app)
    enter(client, "tutor1")
    page = client.get("/dashboard").get_data(as_text=True)
    assert "Mis hijos" in page
    assert "Registro de calificaciones" not in page
    data = {"csrf_token": csrf(client, "/dashboard")}
    assert client.post(f"/grading/official/{assignment}", data=data).status_code == 403
    assert client.get("/grading/reports").status_code == 403
    assert client.get("/people/students").status_code == 403
    assert client.get("/grading/final/section/1").status_code == 403


def test_admin_revokes_link_and_logs_changes(client, app):
    guardian_id, _, students, _ = seed(app)
    enter(client, "admin")
    assert link(client, guardian_id, students[0]).status_code == 200
    with app.app_context():
        assert GuardianStudentLink.query.count() == 1
        assert ChangeLog.query.filter_by(entity="Vínculo familiar", action="Vinculación").count() == 1
    page = client.post(
        f"/admin/users/{guardian_id}/hijos/{students[0]}/quitar",
        data={"csrf_token": csrf(client, f"/admin/users/{guardian_id}/hijos")},
        follow_redirects=True,
    )
    assert "revocado" in page.get_data(as_text=True)
    with app.app_context():
        assert GuardianStudentLink.query.count() == 0
        assert ChangeLog.query.filter_by(entity="Vínculo familiar", action="Desvinculación").count() == 1
    logout(client)
    enter(client, "tutor1")
    assert client.get(f"/familia/hijos/{students[0]}/calificaciones").status_code == 404


def test_role_change_revokes_links(client, app):
    guardian_id, _, students, _ = seed(app)
    enter(client, "admin")
    link(client, guardian_id, students[0])
    edit_url = f"/admin/users/{guardian_id}/edit"
    data = {
        "csrf_token": csrf(client, edit_url),
        "username": "tutor1",
        "full_name": "Tutor autorizado",
        "email": "tutor1@example.com",
        "role": "coordinator",
        "enabled": "y",
        "password": "",
    }
    resp = client.post(edit_url, data=data, follow_redirects=True)
    assert resp.status_code == 200
    with app.app_context():
        assert GuardianStudentLink.query.count() == 0
        assert ChangeLog.query.filter_by(entity="Vínculo familiar", action="Desvinculación").count() == 1
    data["csrf_token"] = csrf(client, edit_url)
    data["role"] = "guardian"
    resp = client.post(edit_url, data=data, follow_redirects=True)
    assert resp.status_code == 200
    with app.app_context():
        assert GuardianStudentLink.query.count() == 0


def test_second_guardian_needs_own_link(client, app):
    guardian_id, guardian2_id, students, _ = seed(app)
    enter(client, "admin")
    link(client, guardian_id, students[0])
    logout(client)
    enter(client, "tutor2")
    assert client.get(f"/familia/hijos/{students[0]}/calificaciones").status_code == 404
    logout(client)
    enter(client, "admin")
    link(client, guardian2_id, students[0])
    logout(client)
    enter(client, "tutor2")
    assert client.get(f"/familia/hijos/{students[0]}/calificaciones").status_code == 200


def test_guardian_link_post_requires_csrf_and_admin(client, app):
    guardian_id, _, students, _ = seed(app)
    enter(client, "admin")
    route = f"/admin/users/{guardian_id}/hijos/{students[0]}/agregar"
    assert client.post(route, data={}).status_code == 400
    with app.app_context():
        assert GuardianStudentLink.query.count() == 0
    logout(client)
    enter(client, "tutor1")
    assert client.get(f"/admin/users/{guardian_id}/hijos").status_code == 403
    assert client.post(route, data={"csrf_token": csrf(client, "/dashboard")}).status_code == 403


def test_guardian_table_cli_is_idempotent(app):
    runner = app.test_cli_runner()
    with app.app_context():
        GuardianStudentLink.__table__.drop(bind=db.engine)
    first = runner.invoke(args=["init-guardian-links"])
    assert first.exit_code == 0, first.output
    second = runner.invoke(args=["init-guardian-links"])
    assert second.exit_code == 0, second.output
    with app.app_context():
        assert GuardianStudentLink.query.count() == 0
        assert User.query.filter_by(username="admin").count() == 1
