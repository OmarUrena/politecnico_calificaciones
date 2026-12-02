"""Pruebas de permisos para Director y Secretaría Docente."""
import re
from decimal import Decimal

import pytest
from werkzeug.security import generate_password_hash

from app import db
from app.models import (
    ROLES, User, SchoolYear, Grade, Section, Course, TeacherProfile,
    StudentProfile, Enrollment, TeachingAssignment, EvaluationComponent,
    GradeEntry, GradeAudit,
)
from app.admin import ROLES as ADMIN_ROLES


PASSWORD = "ClavePrueba123!"


def csrf(client, path):
    response = client.get(path)
    assert response.status_code == 200, (path, response.status_code)
    match = re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', response.data)
    assert match, path
    return match.group(1).decode("ascii")


def login(client, username, password=PASSWORD):
    token = csrf(client, "/auth/login")
    response = client.post("/auth/login", data={
        "username": username, "password": password, "csrf_token": token
    })
    assert response.status_code == 302


def logout(client):
    response = client.get("/auth/login")
    if response.status_code == 302:
        token = csrf(client, "/dashboard")
        # El formulario de cerrar sesión incluye csrf_token.
        assert client.post("/auth/logout", data={"csrf_token": token}).status_code == 302


def make_role_user(app, role):
    with app.app_context():
        account = User(
            username=f"cuenta_{role}", email=f"{role}@example.test",
            full_name=f"Cuenta de prueba {role}", role=role,
            password_hash=generate_password_hash(PASSWORD, method="scrypt"),
        )
        db.session.add(account)
        db.session.commit()
        return account.id


def make_assignment(app):
    with app.app_context():
        year = SchoolYear(name="2026-2027")
        grade = Grade(name="Primero")
        db.session.add_all([year, grade])
        db.session.flush()
        section = Section(name="A", year_id=year.id, grade_id=grade.id)
        course = Course(name="Matemática", code="MAT-TEST", kind="academic")
        teacher = User(
            username="docente_para_roles",
            email="docente_para_roles@example.test",
            full_name="Docente de prueba", role="teacher",
            password_hash=generate_password_hash(PASSWORD, method="scrypt")
        )
        db.session.add_all([section, course, teacher])
        db.session.flush()
        tp = TeacherProfile(user_id=teacher.id, code="DOC-PERMISOS")
        student = User.query.filter_by(username="student").one()
        sp = StudentProfile(user_id=student.id, code="EST-PERMISOS")
        db.session.add_all([tp, sp])
        db.session.flush()
        assignment = TeachingAssignment(
            teacher_id=tp.id, section_id=section.id, course_id=course.id
        )
        enrollment = Enrollment(student_id=sp.id, section_id=section.id)
        component = EvaluationComponent(
            course_id=course.id, name="P1", weight=100
        )
        db.session.add_all([assignment, enrollment, component])
        db.session.commit()
        return assignment.id, enrollment.id, component.id


def test_admin_can_choose_both_roles(client):
    assert "director" in ROLES
    assert "academic_secretary" in ROLES
    assert dict(ADMIN_ROLES)["director"] == "Director"
    assert dict(ADMIN_ROLES)["academic_secretary"] == "Secretaría Docente"
    token = csrf(client, "/auth/login")
    client.post("/auth/login", data={
        "username": "admin", "password": "Prueba12345!", "csrf_token": token
    })
    html = client.get("/admin/users/new").get_data(as_text=True)
    assert 'value="director"' in html
    assert 'value="academic_secretary"' in html


@pytest.mark.parametrize("role", ["director", "academic_secretary"])
def test_working_roles_can_create_and_edit_information(client, app, role):
    make_role_user(app, role)
    login(client, f"cuenta_{role}")
    for url in (
        "/dashboard", "/academic/", "/academic/years",
        "/people/students", "/people/teachers",
        "/grading/", "/grading/reports",
    ):
        assert client.get(url).status_code == 200, (role, url)
    path = "/academic/years"
    response = client.post(path, data={
        "csrf_token": csrf(client, path),
        "name": "2028-2029"
    })
    assert response.status_code == 302
    with app.app_context():
        record = SchoolYear.query.filter_by(name="2028-2029").one()
        record_id = record.id
    url = f"/academic/years/{record_id}/edit"
    assert client.get(url).status_code == 200
    response = client.post(url, data={
        "csrf_token": csrf(client, url),
        "name": "2029-2030"
    })
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(SchoolYear, record_id).name == "2029-2030"


@pytest.mark.parametrize("role", ["director", "academic_secretary"])
def test_working_roles_edit_grades_and_history_records_actor(client, app, role):
    actor_id = make_role_user(app, role)
    assignment_id, enrollment_id, component_id = make_assignment(app)
    login(client, f"cuenta_{role}")
    url = f"/grading/assignment/{assignment_id}"
    assert client.get(url).status_code == 200
    response = client.post(url, data={
        "csrf_token": csrf(client, url),
        f"score_{enrollment_id}_{component_id}": "87",
    })
    assert response.status_code == 302
    with app.app_context():
        assert GradeEntry.query.one().score == Decimal("87")
        audit = GradeAudit.query.one()
        assert audit.actor_id == actor_id


@pytest.mark.parametrize("role", ["director", "academic_secretary"])
def test_working_roles_cannot_manage_accounts_or_audit(client, app, role):
    make_role_user(app, role)
    login(client, f"cuenta_{role}")
    assert client.get("/admin/users").status_code == 403
    assert client.get("/admin/users/new").status_code == 403
    assert client.get("/admin/auditoria/").status_code == 403
    assert client.get("/student/mis-calificaciones").status_code == 403
