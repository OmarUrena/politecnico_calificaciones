"""Regresión: boletín definitivo no altera la BD y protege los datos."""
from decimal import Decimal
from werkzeug.security import generate_password_hash

from app import db
from app.models import (
    User, SchoolYear, Grade, Section, Course, StudentProfile,
    TeacherProfile, Enrollment, TeachingAssignment, OfficialGrade,
    TechnicalRA, TechnicalRAMark,
)
from test_grading import login


def _setup(app):
    with app.app_context():
        y = SchoolYear(name="2026-2027")
        g = Grade(name="6to.")
        db.session.add_all([y, g])
        db.session.flush()
        s = Section(name="B Farmacia", grade_id=g.id, year_id=y.id)
        doc_user = User(
            username="docente-final", email="docente-final@example.test",
            full_name="Docente final", role="teacher",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"),
        )
        academic = Course(name="Matemática", code="MAT-DEF", kind="academic")
        technical = Course(name="Emprendimiento", code="EMP-DEF", kind="technical")
        db.session.add_all([s, doc_user, academic, technical])
        db.session.flush()
        teacher = TeacherProfile(user_id=doc_user.id, code="T-DEF")
        student = StudentProfile(
            user_id=db.session.query(User).filter_by(username="student").one().id,
            code="EST-DEF"
        )
        db.session.add_all([teacher, student])
        db.session.flush()
        e = Enrollment(student_id=student.id, section_id=s.id, numero_orden=11)
        a1 = TeachingAssignment(teacher_id=teacher.id, section_id=s.id, course_id=academic.id)
        a2 = TeachingAssignment(teacher_id=teacher.id, section_id=s.id, course_id=technical.id)
        db.session.add_all([e, a1, a2])
        db.session.flush()
        admin_id = db.session.query(User).filter_by(username="admin").one().id
        for group in range(1, 5):
            for period in range(1, 5):
                db.session.add(OfficialGrade(
                    enrollment_id=e.id, assignment_id=a1.id,
                    group_number=group, period_number=period, kind="P",
                    score=Decimal("80"), updated_by_id=admin_id
                ))
        ra1 = TechnicalRA(assignment_id=a2.id, number=1, maximum=10)
        ra2 = TechnicalRA(assignment_id=a2.id, number=2, maximum=90)
        db.session.add_all([ra1, ra2])
        db.session.flush()
        db.session.add_all([
            TechnicalRAMark(
                ra_id=ra1.id, enrollment_id=e.id, attempt=1,
                period_number=1, score=8, is_nc=False, updated_by_id=admin_id
            ),
            TechnicalRAMark(
                ra_id=ra2.id, enrollment_id=e.id, attempt=1,
                period_number=2, score=80, is_nc=False, updated_by_id=admin_id
            ),
        ])
        db.session.commit()
        return s.id, e.id


def test_boletin_final_dos_caras_lectura_sola(app, client):
    sid, eid = _setup(app)
    login(client, "admin")
    with app.app_context():
        prev = db.session.query(OfficialGrade).count(), db.session.query(TechnicalRAMark).count()
    resp = client.get(f"/grading/final/section/{sid}")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert html.count('class="final-page') == 2
    assert "Boletín de Calificaciones" in html
    assert "Matemática" in html and "Emprendimiento" in html
    assert "8/10" in html and "80/90" in html
    assert "PENDIENTE DE VALIDACIÓN" in html
    assert ">11<" in html
    with app.app_context():
        after = db.session.query(OfficialGrade).count(), db.session.query(TechnicalRAMark).count()
    assert after == prev


def test_boletin_final_estudiante_denegado_docente_de_seccion_permitido(app, client):
    sid, _ = _setup(app)
    login(client, "student")
    assert client.get(f"/grading/final/section/{sid}").status_code == 403
    with client.session_transaction() as session:
        session.clear()
    login(client, "docente-final")
    assert client.get(f"/grading/final/section/{sid}").status_code == 200


def test_boletin_final_filtro_matricula(app, client):
    sid, eid = _setup(app)
    login(client, "admin")
    assert client.get(f"/grading/final/section/{sid}?matricula_id={eid}").status_code == 200
    assert client.get(f"/grading/final/section/{sid}?matricula_id=999999").status_code == 404


def test_boletin_final_sin_nota_no_inventa_ceros(app, client):
    sid, eid = _setup(app)
    with app.app_context():
        db.session.query(OfficialGrade).delete()
        db.session.commit()
    login(client, "admin")
    resp = client.get(f"/grading/final/section/{sid}?matricula_id={eid}")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Calificaciones incompletas" in html
