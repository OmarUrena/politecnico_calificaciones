from decimal import Decimal
import re

from app import db
from app.models import (
    User, SchoolYear, Grade, Section, Course, StudentProfile, TeacherProfile,
    Enrollment, TeachingAssignment, EvaluationComponent, GradeEntry, GradeAudit,
)
from werkzeug.security import generate_password_hash
from app.grading import calculate_average


def login(client, username="admin"):
    page = client.get("/auth/login")
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))
    if token is None:
        token = re.search(r'value="([^"]+)"[^>]*name="csrf_token"', page.get_data(as_text=True))
    assert token
    return client.post("/auth/login", data={"username": username, "password": "Prueba12345!",
                                             "csrf_token": token.group(1)}, follow_redirects=True)


def csrf(client, url):
    page = client.get(url)
    assert page.status_code == 200
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))
    assert token
    return token.group(1)


def setup(app):
    with app.app_context():
        y = SchoolYear(name="2026-2027")
        g = Grade(name="Primero")
        db.session.add_all([y, g])
        db.session.flush()
        section = Section(name="A", year_id=y.id, grade_id=g.id)
        course = Course(name="Matemática", code="MAT", kind="academic")
        teacher = User(username="profesor", email="profesor@example.test",
                       full_name="Profesor", role="teacher",
                       password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
        db.session.add_all([section, course, teacher])
        db.session.flush()
        tp = TeacherProfile(user_id=teacher.id, code="DOC1")
        student = db.session.query(User).filter_by(username="student").one()
        sp = StudentProfile(user_id=student.id, code="EST1")
        db.session.add_all([tp, sp])
        db.session.flush()
        a = TeachingAssignment(teacher_id=tp.id, section_id=section.id, course_id=course.id)
        e = Enrollment(student_id=sp.id, section_id=section.id)
        c = EvaluationComponent(course_id=course.id, name="P1", weight=100)
        db.session.add_all([a, e, c])
        db.session.commit()
        return a.id, e.id, c.id, course.id


def test_average_requires_complete_weights():
    class C:
        def __init__(self, id, weight):
            self.id, self.weight = id, weight
    assert calculate_average([C(1, 50), C(2, 50)], {1: Decimal("80")}) is None
    assert calculate_average([C(1, 50), C(2, 50)], {1: Decimal("80"), 2: Decimal("90")}) == Decimal("85.00")
    assert calculate_average([C(1, 60)], {1: Decimal("80")}) is None


def test_teacher_can_save_and_audit(client, app):
    a, e, c, _ = setup(app)
    login(client, "profesor")
    url = f"/grading/assignment/{a}"
    token = csrf(client, url)
    response = client.post(url, data={"csrf_token": token, f"score_{e}_{c}": "92"}, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        assert db.session.query(GradeEntry).one().score == Decimal("92")
        assert db.session.query(GradeAudit).count() == 1
    token = csrf(client, url)
    client.post(url, data={"csrf_token": token, f"score_{e}_{c}": "999"}, follow_redirects=True)
    with app.app_context():
        assert db.session.query(GradeEntry).one().score == Decimal("92")
        assert db.session.query(GradeAudit).count() == 1

    # Las calificaciones decimales ya no se permiten.
    token = csrf(client, url)
    client.post(url, data={"csrf_token": token, f"score_{e}_{c}": "91.50"}, follow_redirects=True)
    with app.app_context():
        assert db.session.query(GradeEntry).one().score == Decimal("92")
        assert db.session.query(GradeAudit).count() == 1


def test_student_denied(client, app):
    a, _, _, _ = setup(app)
    login(client, "student")
    assert client.get(f"/grading/assignment/{a}").status_code == 403


def test_admin_components_and_teacher_forbidden(client, app):
    a, _, _, course = setup(app)
    login(client, "profesor")
    assert client.get(f"/grading/course/{course}/components").status_code == 403
    client.post("/auth/logout", data={"csrf_token": csrf(client, f"/grading/assignment/{a}")})
    login(client, "admin")
    url = f"/grading/course/{course}/components"
    token = csrf(client, url)
    response = client.post(url, data={"csrf_token": token, "name": "P2", "weight": "1"}, follow_redirects=True)
    assert response.status_code == 200
    assert "superar 100" in response.get_data(as_text=True)
