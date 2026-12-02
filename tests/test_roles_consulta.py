"""Pruebas de roles con permisos globales de solo lectura."""
import re
import pytest
from werkzeug.security import generate_password_hash
from app import db
from app.models import (
    User, SchoolYear, Grade, Section, Course,
    StudentProfile, TeacherProfile, Enrollment, TeachingAssignment,
    EvaluationComponent, OfficialGrade, READ_ONLY_ROLES,
)

ROLES = ("psychologist", "coordinator", "liaison")


def csrf(client, path):
    page = client.get(path)
    assert page.status_code == 200
    match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))
    assert match is not None, page.get_data(as_text=True)[:500]
    return match.group(1)


def seed(app, role):
    with app.app_context():
        account = User(
            username=f"consulta_{role}", full_name=f"Cuenta consulta {role}",
            email=f"{role}@example.test", role=role,
            password_hash=generate_password_hash("Prueba12345!", method="scrypt")
        )
        y = SchoolYear(name="2026-2027")
        g = Grade(name="4to.")
        course = Course(name="Matemática", code="MAT-ROLES", kind="academic")
        teacher = User(
            username="docente-roles", full_name="Docente prueba",
            email="docente-roles@example.test", role="teacher",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt")
        )
        db.session.add_all([account, y, g, course, teacher])
        db.session.flush()
        section = Section(name="A Informática", year_id=y.id, grade_id=g.id)
        tprof = TeacherProfile(user_id=teacher.id, code="T-ROLES")
        student = StudentProfile(
            user_id=db.session.query(User).filter_by(username="student").one().id,
            code="E-ROLES"
        )
        db.session.add_all([section, tprof, student])
        db.session.flush()
        enrollment = Enrollment(section_id=section.id, student_id=student.id, numero_orden=1)
        assignment = TeachingAssignment(
            teacher_id=tprof.id, section_id=section.id, course_id=course.id
        )
        component = EvaluationComponent(course_id=course.id, name="P1", weight=100)
        db.session.add_all([enrollment, assignment, component])
        db.session.commit()
        return section.id, assignment.id, course.id, enrollment.id


def login(client, role):
    token = csrf(client, "/auth/login")
    response = client.post("/auth/login", data={
        "csrf_token": token,
        "username": f"consulta_{role}",
        "password": "Prueba12345!"
    }, follow_redirects=True)
    assert response.status_code == 200
    assert f"consulta {role}" in response.get_data(as_text=True)


@pytest.mark.parametrize("role", ROLES)
def test_consulta_academica_y_bloqueo_escritura(app, client, role):
    section_id, assignment_id, course_id, enrollment_id = seed(app, role)
    assert role in READ_ONLY_ROLES
    login(client, role)

    visible = [
        "/dashboard", "/academic/", "/academic/enrollments",
        "/academic/report-signatures", "/people/students", "/people/teachers",
        "/grading/", "/grading/reports",
        f"/grading/official/{assignment_id}",
        f"/grading/course/{course_id}/components",
        f"/grading/reports/section/{section_id}?period=1",
        f"/grading/final/section/{section_id}",
    ]
    if "actas.section_acta" in app.view_functions:
        visible.append(f"/grading/actas/section/{section_id}")
    for url in visible:
        response = client.get(url)
        assert response.status_code == 200, (role, url, response.status_code)

    html = client.get(f"/grading/official/{assignment_id}").get_data(as_text=True)
    assert "Modo consulta" in html
    assert "Guardar registro</button>" not in html
    assert 'disabled' in html

    assert client.get("/admin/users").status_code == 403
    assert client.get("/academic/promotions").status_code == 403
    assert client.get("/people/students/new").status_code == 403

    with app.app_context():
        before = (Enrollment.query.count(), OfficialGrade.query.count())
    # Aunque se envíen datos válidos y un CSRF legítimo, las escrituras se deniegan.
    token = csrf(client, "/dashboard")
    response = client.post("/academic/enrollments", data={
        "csrf_token": token, "student_id": "1", "section_id": str(section_id),
        "numero_orden": "2"
    })
    assert response.status_code == 403
    token = csrf(client, "/dashboard")
    response = client.post(f"/grading/official/{assignment_id}", data={
        "csrf_token": token, f"n_{enrollment_id}_1_1_P": "90"
    })
    assert response.status_code == 403
    assert client.delete(f"/academic/enrollments/{enrollment_id}/edit").status_code == 403
    with app.app_context():
        after = (Enrollment.query.count(), OfficialGrade.query.count())
    assert after == before

    # Cerrar sesión sigue siendo posible.
    token = csrf(client, "/dashboard")
    assert client.post("/auth/logout", data={"csrf_token": token}).status_code == 302


def test_roles_en_lista_de_creacion(app, client):
    token = csrf(client, "/auth/login")
    client.post("/auth/login", data={
        "csrf_token": token, "username": "admin",
        "password": "Prueba12345!"
    })
    html = client.get("/admin/users/new").get_data(as_text=True)
    assert 'value="psychologist"' in html
    assert 'value="coordinator"' in html
    assert 'value="liaison"' in html
