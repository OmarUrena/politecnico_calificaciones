"""Acta final: permisos, 40 espacios, fidelidad de notas y lectura solamente."""
from decimal import Decimal

from app import db
from app.models import (
    Course, Enrollment, Grade, OfficialGrade, SchoolYear, Section,
    StudentProfile, TeachingAssignment, TeacherProfile, User,
)
from test_grading import login
from test_boletin_final import _setup as create_sixth_grade


def test_acta_tecnica_y_academica_sin_cambiar_notas(app, client):
    section_id, _ = create_sixth_grade(app)
    login(client, "admin")
    with app.app_context():
        before = db.session.query(OfficialGrade).count()
    response = client.get(f"/grading/actas/section/{section_id}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'ACTA FINAL DE CALIFICACIONES' in html
    assert 'ACTA FINAL · MÓDULOS FORMATIVOS' in html
    assert html.count('<section class="acta-page') == 2
    assert html.count('class="student-name"') == 80
    assert 'Matemática' in html and 'Emprendimiento' in html
    assert '<td>80</td>' in html
    assert '<td>88</td>' in html  # 8 + 80: dos RA configurados y aprobados
    assert 'PENDIENTE DE VALIDACIÓN' in html
    with app.app_context():
        assert db.session.query(OfficialGrade).count() == before


def test_acta_denegada_a_estudiantes_y_docentes(app, client):
    section_id, _ = create_sixth_grade(app)
    login(client, "student")
    assert client.get(f"/grading/actas/section/{section_id}").status_code == 403
    with client.session_transaction() as session:
        session.clear()
    login(client, "docente-final")
    assert client.get(f"/grading/actas/section/{section_id}").status_code == 403


def test_acta_tercero_es_una_pagina_con_40_espacios_y_notas_vacias(app, client):
    with app.app_context():
        year = SchoolYear(name="2026-2027")
        grade = Grade(name="3ro.")
        db.session.add_all([year, grade])
        db.session.flush()
        section = Section(name="A", year_id=year.id, grade_id=grade.id)
        sp = StudentProfile(
            user_id=db.session.query(User).filter_by(username="student").one().id,
            code="ESP-001",
        )
        db.session.add_all([section, sp])
        db.session.flush()
        enrollment = Enrollment(student_id=sp.id, section_id=section.id, numero_orden=25)
        db.session.add(enrollment)
        db.session.commit()
        section_id = section.id
    login(client, "admin")
    response = client.get(f"/grading/actas/section/{section_id}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert html.count('<section class="acta-page') == 1
    assert html.count('class="student-name"') == 40
    assert 'FRA' in html and 'FIHR' in html
    assert 'Estudiante de prueba' in html
    assert 'C.F.' in html and 'C.EX.' in html
    assert 'ACTA FINAL · MÓDULOS' not in html


def test_acta_con_41_estudiantes_divide_40_40(app, client):
    with app.app_context():
        year = SchoolYear(name="2026-2027")
        grade = Grade(name="3ro.")
        db.session.add_all([year, grade])
        db.session.flush()
        section = Section(name="B", year_id=year.id, grade_id=grade.id)
        db.session.add(section)
        db.session.flush()
        password_hash = db.session.query(User).filter_by(username="student").one().password_hash
        for n in range(1, 42):
            user = User(username=f"acta-alumno-{n}", email=f"acta-alumno-{n}@example.test",
                        full_name=f"Alumno acta {n}", role="student", password_hash=password_hash)
            db.session.add(user)
            db.session.flush()
            student = StudentProfile(user_id=user.id, code=f"ACTA-{n}")
            db.session.add(student)
            db.session.flush()
            db.session.add(Enrollment(student_id=student.id, section_id=section.id, numero_orden=n))
        db.session.commit()
        section_id = section.id
    login(client, "admin")
    response = client.get(f"/grading/actas/section/{section_id}")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert html.count('<section class="acta-page') == 2
    assert html.count('class="student-name"') == 80
    assert 'Alumno acta 41' in html
    assert 'Hoja 2' in html


def test_acta_sin_numero_no_inventa_numero_de_matricula(app, client):
    with app.app_context():
        year = SchoolYear(name="2026-2027")
        grade = Grade(name="3ro.")
        db.session.add_all([year, grade])
        db.session.flush()
        section = Section(name="C", year_id=year.id, grade_id=grade.id)
        student = StudentProfile(
            user_id=db.session.query(User).filter_by(username="student").one().id,
            code="SIN-NUM",
        )
        db.session.add_all([section, student])
        db.session.flush()
        db.session.add(Enrollment(student_id=student.id, section_id=section.id, numero_orden=None))
        db.session.commit()
        section_id = section.id
    login(client, "admin")
    html = client.get(f"/grading/actas/section/{section_id}").get_data(as_text=True)
    assert 'S/N' in html
    assert '1 estudiante(s) sin número de orden' in html


def test_acta_aparece_en_reportes_para_admin(app, client):
    login(client, "admin")
    html = client.get("/grading/reports").get_data(as_text=True)
    assert "Acta final de calificaciones" in html
