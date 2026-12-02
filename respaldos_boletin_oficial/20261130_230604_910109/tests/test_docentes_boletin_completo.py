"""Docentes: boletines completos de sus secciones, sin acceso a otras ni a notas ajenas."""
from decimal import Decimal

from werkzeug.security import generate_password_hash

from app import db
from app.models import (
    User, SchoolYear, Grade, Section, Course, StudentProfile, TeacherProfile,
    Enrollment, TeachingAssignment, SectionHomeroomTeacher,
    OfficialGrade, TechnicalRA,
)
from test_grading import login


def _seed(app):
    with app.app_context():
        year = SchoolYear(name="2026-2027")
        grade = Grade(name="6to.")
        db.session.add_all([year, grade])
        db.session.flush()
        section = Section(name="A", year_id=year.id, grade_id=grade.id)
        other = Section(name="B", year_id=year.id, grade_id=grade.id)
        subjects = [
            Course(name="Matemática", code="MAT-DOC-BOL", kind="academic"),
            Course(name="Ciencias Sociales", code="SOC-DOC-BOL", kind="academic"),
            Course(name="Módulo técnico de prueba", code="TEC-DOC-BOL", kind="technical"),
        ]
        users = [
            User(username=name, email=f"{name}@example.com",
                 full_name=name, role="teacher",
                 password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
            for name in ("doc-matematica", "doc-sociales", "doc-externo", "doc-encargado")
        ]
        db.session.add_all([section, other, *subjects, *users])
        db.session.flush()
        profiles = [
            TeacherProfile(user_id=user.id, code=f"DOC-BOL-{i}")
            for i, user in enumerate(users, 1)
        ]
        student_user = db.session.query(User).filter_by(username="student").one()
        student = StudentProfile(user_id=student_user.id, code="EST-DOC-BOL")
        db.session.add_all([*profiles, student])
        db.session.flush()
        enrollment = Enrollment(student_id=student.id, section_id=section.id, numero_orden=1)
        math = TeachingAssignment(
            teacher_id=profiles[0].id, section_id=section.id, course_id=subjects[0].id)
        social = TeachingAssignment(
            teacher_id=profiles[1].id, section_id=section.id, course_id=subjects[1].id)
        technical = TeachingAssignment(
            teacher_id=profiles[1].id, section_id=section.id, course_id=subjects[2].id)
        outsider = TeachingAssignment(
            teacher_id=profiles[2].id, section_id=other.id, course_id=subjects[0].id)
        homeroom = SectionHomeroomTeacher(
            section_id=section.id, teacher_id=profiles[3].id,
            teacher_name="Docente Encargado")
        db.session.add_all([enrollment, math, social, technical, outsider, homeroom])
        db.session.flush()
        for group in range(1, 5):
            for assignment, score in ((math, 81), (social, 92)):
                db.session.add(OfficialGrade(
                    enrollment_id=enrollment.id, assignment_id=assignment.id,
                    group_number=group, period_number=1, kind="P",
                    score=Decimal(score), updated_by_id=users[0].id))
        db.session.add(TechnicalRA(assignment_id=technical.id, number=1, maximum=100))
        db.session.commit()
        return dict(section=section.id, other=other.id,
                    math=math.id, social=social.id, technical=technical.id,
                    enrollment=enrollment.id)


def test_docente_ve_todas_las_materias_y_modulos_en_boletin_de_periodo(app, client):
    ids = _seed(app)
    login(client, "doc-matematica")
    selection = client.get(f"/grading/reports?section_id={ids['section']}")
    assert selection.status_code == 200
    assert "Boletín final definitivo" in selection.get_data(as_text=True)
    response = client.get(f"/grading/reports/section/{ids['section']}?period=1")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Matemática" in html
    assert "Ciencias Sociales" in html
    assert "Módulo técnico de prueba" in html
    assert "81" in html and "92" in html
    assert "incluye todas las asignaturas" in html


def test_docente_ve_boletin_final_completo_pero_no_edita_ajenas(app, client):
    ids = _seed(app)
    login(client, "doc-matematica")
    response = client.get(f"/grading/final/section/{ids['section']}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Matemática" in html and "Ciencias Sociales" in html
    assert "Módulo técnico de prueba" in html
    assert client.get(f"/grading/official/{ids['social']}").status_code == 403
    assert client.get(f"/grading/technical/{ids['technical']}").status_code == 403
    assert client.get(f"/grading/official/{ids['math']}").status_code == 200


def test_docente_ajeno_no_ve_boletines_ni_seleccion_de_seccion(app, client):
    ids = _seed(app)
    login(client, "doc-externo")
    assert client.get(f"/grading/reports?section_id={ids['section']}").status_code == 403
    assert client.get(f"/grading/reports/section/{ids['section']}").status_code == 403
    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 403
    assert client.get(f"/grading/final/section/{ids['section']}?matricula_id={ids['enrollment']}").status_code == 403
    assert client.get(f"/grading/reports/section/{ids['other']}").status_code == 200


def test_docente_encargado_puede_consultar_sin_asignatura(app, client):
    ids = _seed(app)
    login(client, "doc-encargado")
    assert client.get(f"/grading/reports?section_id={ids['section']}").status_code == 200
    assert client.get(f"/grading/reports/section/{ids['section']}").status_code == 200
    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 200
    assert client.get(f"/grading/reports/section/{ids['other']}").status_code == 403
    assert client.get(f"/grading/official/{ids['math']}").status_code == 403


def test_consulta_no_modifica_notas_ni_matriculas_y_estudiante_denegado(app, client):
    ids = _seed(app)
    with app.app_context():
        prev = (db.session.query(OfficialGrade).count(),
                db.session.query(Enrollment).count())
    login(client, "doc-matematica")
    assert client.get(f"/grading/reports/section/{ids['section']}").status_code == 200
    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 200
    with app.app_context():
        assert prev == (db.session.query(OfficialGrade).count(),
                        db.session.query(Enrollment).count())
    with client.session_transaction() as session:
        session.clear()
    login(client, "student")
    assert client.get(f"/grading/reports/section/{ids['section']}").status_code == 403
    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 403
