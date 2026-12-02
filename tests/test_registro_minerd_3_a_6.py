"""Regresión: asignaturas académicas de 3.º a 6.º usan registro MINERD."""
from decimal import Decimal

import pytest
from werkzeug.security import generate_password_hash

from app import db
from app.models import (
    Course, Enrollment, Grade, OfficialGrade, SchoolYear, Section,
    StudentProfile, TeacherProfile, TeachingAssignment, User,
)
from test_grading import csrf, login


@pytest.mark.parametrize("grade_name", ["3ro.", "4to.", "5to.", "6to."])
def test_registro_minerd_todos_los_grados(client, app, grade_name):
    with app.app_context():
        year = SchoolYear(name="2026-2027")
        grade = Grade(name=grade_name)
        db.session.add_all([year, grade])
        db.session.flush()
        section = Section(name="A", year_id=year.id, grade_id=grade.id)
        course = Course(name="Matemática", code="MAT", kind="academic")
        docente_user = User(
            username="docente-registro",
            email="docente-registro@example.test",
            full_name="Docente de prueba",
            role="teacher",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"),
        )
        db.session.add_all([section, course, docente_user])
        db.session.flush()
        teacher = TeacherProfile(user_id=docente_user.id, code="DOC-REG")
        student_user = db.session.query(User).filter_by(username="student").one()
        student = StudentProfile(user_id=student_user.id, code="EST-REG")
        db.session.add_all([teacher, student])
        db.session.flush()
        enrollment = Enrollment(student_id=student.id, section_id=section.id, numero_orden=7)
        assignment = TeachingAssignment(teacher_id=teacher.id, section_id=section.id,
                                        course_id=course.id)
        db.session.add_all([enrollment, assignment])
        db.session.commit()
        aid, eid = assignment.id, enrollment.id

    login(client)
    index = client.get("/grading/").get_data(as_text=True)
    assert f"/grading/official/{aid}" in index
    assert grade_name in index

    official_url = f"/grading/official/{aid}"
    page = client.get(official_url)
    assert page.status_code == 200
    assert grade_name.upper() in page.get_data(as_text=True)
    assert '7.' in page.get_data(as_text=True)

    response = client.post(
        official_url,
        data={"csrf_token": csrf(client, official_url),
              f"n_{eid}_1_1_P": "88"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with app.app_context():
        note = db.session.query(OfficialGrade).one()
        assert note.score == Decimal("88")


def test_grado_no_secundario_conserva_hoja_generica(client, app):
    with app.app_context():
        year = SchoolYear(name="2026-2027")
        grade = Grade(name="Primero")
        db.session.add_all([year, grade])
        db.session.flush()
        section = Section(name="A", year_id=year.id, grade_id=grade.id)
        course = Course(name="Matemática", code="MAT", kind="academic")
        teacher_user = User(
            username="profesor-generico", email="generico@example.test",
            full_name="Profesor genérico", role="teacher",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"),
        )
        db.session.add_all([section, course, teacher_user])
        db.session.flush()
        teacher = TeacherProfile(user_id=teacher_user.id, code="DOC-GEN")
        db.session.add(teacher)
        db.session.flush()
        assignment = TeachingAssignment(teacher_id=teacher.id, section_id=section.id,
                                        course_id=course.id)
        db.session.add(assignment)
        db.session.commit()
        aid = assignment.id
    login(client)
    html = client.get("/grading/").get_data(as_text=True)
    assert f"/grading/assignment/{aid}" in html
    assert client.get(f"/grading/official/{aid}").status_code == 404
