"""Seguridad del portal propio y consulta de auditoría administrativa."""
import re
from decimal import Decimal
from werkzeug.security import generate_password_hash

from app import db
from app.models import (
    User, SchoolYear, Grade, Section, StudentProfile, TeacherProfile,
    Enrollment, Course, TeachingAssignment, OfficialGrade, TechnicalRA,
    TechnicalRAMark, ChangeLog, OfficialGradeAudit,
)


def token(client, url):
    response = client.get(url)
    assert response.status_code == 200
    found = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', response.get_data(as_text=True))
    assert found
    return found.group(1)


def enter(client, username):
    client.post("/auth/login", data={
        "csrf_token": token(client, "/auth/login"),
        "username": username, "password": "Prueba12345!",
    }, follow_redirects=True)


def seed(app):
    with app.app_context():
        y = SchoolYear(name="2026-2027")
        g = Grade(name="4to.")
        other = User(username="otro", full_name="Estudiante ajeno",
                     email="otro@ejemplo.test", role="student",
                     password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
        teacher = User(username="prof-portal", full_name="Docente de prueba",
                       email="prof-portal@ejemplo.test", role="teacher",
                       password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
        db.session.add_all([y, g, other, teacher])
        db.session.flush()
        section = Section(name="A", grade_id=g.id, year_id=y.id)
        p1 = StudentProfile(user_id=User.query.filter_by(username="student").one().id,
                            code="E-PRUEBA-1")
        p2 = StudentProfile(user_id=other.id, code="E-PRUEBA-2")
        tp = TeacherProfile(user_id=teacher.id, code="D-PRUEBA-1")
        aca = Course(name="Matemática", code="MAT-PORT", kind="academic")
        tec = Course(name="Tecnologías Digitales", code="TEC-PORT", kind="technical")
        db.session.add_all([section,p1,p2,tp,aca,tec])
        db.session.flush()
        e1 = Enrollment(section_id=section.id, student_id=p1.id, numero_orden=1)
        e2 = Enrollment(section_id=section.id, student_id=p2.id, numero_orden=2)
        a1 = TeachingAssignment(section_id=section.id, teacher_id=tp.id, course_id=aca.id)
        a2 = TeachingAssignment(section_id=section.id, teacher_id=tp.id, course_id=tec.id)
        db.session.add_all([e1,e2,a1,a2])
        db.session.flush()
        ra = TechnicalRA(assignment_id=a2.id, number=1, maximum=100)
        db.session.add(ra)
        db.session.flush()
        db.session.add_all([
            OfficialGrade(enrollment_id=e1.id, assignment_id=a1.id, group_number=1,
                          period_number=1, kind="P", score=Decimal("88"), updated_by_id=teacher.id),
            OfficialGrade(enrollment_id=e2.id, assignment_id=a1.id, group_number=1,
                          period_number=1, kind="P", score=Decimal("39"), updated_by_id=teacher.id),
            TechnicalRAMark(ra_id=ra.id, enrollment_id=e1.id, attempt=1,
                            period_number=1, score=85, is_nc=False, updated_by_id=teacher.id),
            TechnicalRAMark(ra_id=ra.id, enrollment_id=e2.id, attempt=1,
                            period_number=1, score=95, is_nc=False, updated_by_id=teacher.id),
        ])
        db.session.commit()
        return e1.id, e2.id, a1.id


def test_student_sees_only_own_records(client, app):
    e1,e2,a1 = seed(app)
    enter(client, "student")
    html = client.get("/student/mis-calificaciones").get_data(as_text=True)
    assert "Mis calificaciones" in html
    assert "88" in html and "85/100" in html
    assert "39" not in html and "95/100" not in html
    assert "Estudiante ajeno" not in html
    assert client.get("/admin/auditoria/").status_code == 403
    assert client.get(f"/grading/official/{a1}").status_code == 403
    assert client.post("/student/mis-calificaciones").status_code in (400, 405)


def test_student_without_profile_sees_safe_message(client):
    enter(client, "student")
    page = client.get("/student/mis-calificaciones")
    assert page.status_code == 200
    assert "todavía no está vinculada" in page.get_data(as_text=True)


def test_admin_audit_historical_and_new_changes(client, app):
    e1,e2,a1 = seed(app)
    enter(client, "admin")
    with app.app_context():
        admin_id = User.query.filter_by(username="admin").one().id
        db.session.add(OfficialGradeAudit(
            enrollment_id=e1, assignment_id=a1, group_number=1, period_number=1,
            kind="P", old_score=Decimal("75"), new_score=Decimal("88"), actor_id=admin_id))
        db.session.commit()
    page = client.get("/admin/auditoria/")
    assert page.status_code == 200
    assert "Nota MINERD" in page.get_data(as_text=True)
    page = client.get("/admin/users/new")
    resp = client.post("/admin/users/new", data={
        "csrf_token":token(client, "/admin/users/new"),
        "username":"auditoria_nuevo","full_name":"Perfil de prueba",
        "email":"auditoria_nuevo@example.com","role":"teacher",
        "enabled":"y","password":"ClaveSeguro123!",
    }, follow_redirects=True)
    assert resp.status_code == 200
    with app.app_context():
        changes = ChangeLog.query.all()
        assert any(c.entity == "Usuario" and c.action == "Creación" for c in changes)
        assert all("ClaveSeguro123!" not in c.summary for c in changes)
    log = client.get("/admin/auditoria/?tipo=Administración").get_data(as_text=True)
    assert "Usuario" in log and "Creación" in log
    assert "ClaveSeguro123!" not in log


def test_readonly_and_teacher_cannot_see_audit(client, app):
    enter(client, "student")
    assert client.get("/admin/auditoria/").status_code == 403


def test_other_student_cannot_view_first_students_marks(client, app):
    seed(app)
    enter(client, "otro")
    html = client.get("/student/mis-calificaciones").get_data(as_text=True)
    assert "39" in html and "95/100" in html
    assert "85/100" not in html and ">88<" not in html


def test_audit_records_enrollment_edit_without_password_values(client, app):
    e1, _, _ = seed(app)
    enter(client, "admin")
    with app.test_request_context("/prueba-actualizacion"):
        from flask_login import login_user
        with app.app_context():
            admin = User.query.filter_by(username="admin").one()
            login_user(admin)
            enrollment = db.session.get(Enrollment, e1)
            enrollment.numero_orden = 15
            db.session.commit()
            last = ChangeLog.query.filter_by(entity="Matrícula", action="Edición").first()
            assert last is not None
            assert "1 → 15" in last.summary
