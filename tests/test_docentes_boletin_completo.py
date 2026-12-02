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


def test_docente_no_oficial_no_puede_ver_boletines_pero_si_sus_notas(app, client):
    ids = _seed(app)
    login(client, "doc-matematica")
    # Impartir Matemática en la sección no le da acceso al boletín.
    assert client.get("/grading/reports").status_code == 403
    assert client.get(f"/grading/reports?section_id={ids['section']}").status_code == 403
    assert client.get(f"/grading/reports/section/{ids['section']}?period=1").status_code == 403
    assert client.get(f"/grading/reports/section/{ids['section']}?period=4").status_code == 403
    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 403
    assert client.get(f"/grading/final/section/{ids['section']}?matricula_id={ids['enrollment']}").status_code == 403
    # Las hojas de calificación propias siguen disponibles.
    assert client.get(f"/grading/official/{ids['math']}").status_code == 200
    assert client.get(f"/grading/official/{ids['social']}").status_code == 403
    assert client.get(f"/grading/technical/{ids['technical']}").status_code == 403
    dashboard = client.get("/dashboard").get_data(as_text=True)
    assert 'href="/grading/reports"' not in dashboard


def test_docente_oficial_ve_todas_las_materias_y_modulos_en_ambos_boletines(app, client):
    ids = _seed(app)
    login(client, "doc-encargado")
    selection = client.get(f"/grading/reports?section_id={ids['section']}")
    assert selection.status_code == 200
    assert "Ver boletín final definitivo / imprimir" in selection.get_data(as_text=True)
    dashboard = client.get("/dashboard").get_data(as_text=True)
    assert 'href="/grading/reports"' in dashboard
    period = client.get(f"/grading/reports/section/{ids['section']}?period=1")
    assert period.status_code == 200
    html = period.get_data(as_text=True)
    assert "Matemática" in html
    assert "Ciencias Sociales" in html
    assert "Módulo técnico de prueba" in html
    assert "81" in html and "92" in html
    assert "boletín completo de tu sección" in html
    response = client.get(f"/grading/final/section/{ids['section']}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Matemática" in html and "Ciencias Sociales" in html
    assert "Módulo técnico de prueba" in html
    assert client.get(f"/grading/official/{ids['math']}").status_code == 403
    assert client.get(f"/grading/technical/{ids['technical']}").status_code == 403


def test_docente_ajeno_no_ve_boletines_ni_seleccion_de_seccion(app, client):
    ids = _seed(app)
    login(client, "doc-externo")
    assert client.get(f"/grading/reports?section_id={ids['section']}").status_code == 403
    assert client.get(f"/grading/reports/section/{ids['section']}").status_code == 403
    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 403
    assert client.get(f"/grading/final/section/{ids['section']}?matricula_id={ids['enrollment']}").status_code == 403
    assert client.get(f"/grading/reports/section/{ids['other']}").status_code == 403
    assert client.get(f"/grading/final/section/{ids['other']}").status_code == 403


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
    login(client, "doc-encargado")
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

def test_docente_oficial_en_a_pero_docente_de_asignatura_en_b(app, client):
    ids = _seed(app)
    with app.app_context():
        user = db.session.query(User).filter_by(username="doc-encargado").one()
        teacher = db.session.query(TeacherProfile).filter_by(user_id=user.id).one()
        subject = db.session.query(Course).filter_by(code="SOC-DOC-BOL").one()
        db.session.add(TeachingAssignment(
            teacher_id=teacher.id, section_id=ids["other"], course_id=subject.id))
        student_user = User(
            username="otro-estudiante-oficial",
            email="otro-estudiante-oficial@example.com", full_name="Otro Estudiante",
            role="student",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"),
        )
        db.session.add(student_user)
        db.session.flush()
        student = StudentProfile(user_id=student_user.id, code="EST-OTRO-BOLETIN")
        db.session.add(student)
        db.session.flush()
        db.session.add(Enrollment(student_id=student.id, section_id=ids["other"], numero_orden=1))
        db.session.commit()

    login(client, "doc-encargado")
    official_selection = client.get(f"/grading/reports?section_id={ids['section']}")
    assert "Ver boletín final definitivo / imprimir" in official_selection.get_data(as_text=True)
    # En B solo tiene una asignatura; NO es docente oficial de B.
    assert client.get(f"/grading/reports?section_id={ids['other']}").status_code == 403
    assert client.get(f"/grading/reports/section/{ids['other']}").status_code == 403
    assert client.get(f"/grading/final/section/{ids['other']}").status_code == 403
    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 200


def test_al_cambiar_docente_oficial_se_revoca_acceso_completo(app, client):
    ids = _seed(app)
    login(client, "doc-encargado")
    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 200
    with app.app_context():
        other_user = db.session.query(User).filter_by(username="doc-matematica").one()
        new_teacher = db.session.query(TeacherProfile).filter_by(user_id=other_user.id).one()
        link = db.session.query(SectionHomeroomTeacher).filter_by(section_id=ids["section"]).one()
        link.teacher_id = new_teacher.id
        link.teacher_name = "Nuevo encargado"
        db.session.commit()

    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 403
    assert client.get(f"/grading/reports/section/{ids['section']}").status_code == 403
    assert client.get("/grading/reports").status_code == 403
    with client.session_transaction() as session:
        session.clear()
    login(client, "doc-matematica")
    assert client.get(f"/grading/final/section/{ids['section']}").status_code == 200
    html = client.get(f"/grading/reports/section/{ids['section']}").get_data(as_text=True)
    assert "Matemática" in html and "Ciencias Sociales" in html
