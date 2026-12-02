from app import db
from app.models import SchoolYear, Grade, Section, Course, User, StudentProfile, Enrollment
from werkzeug.security import generate_password_hash

def test_schema_and_history(app):
    with app.app_context():
        db.session.add_all([SchoolYear(name="2026-2027"), Grade(name="4to")])
        db.session.commit()
        year = SchoolYear.query.filter_by(name="2026-2027").one()
        grade = Grade.query.filter_by(name="4to").one()
        section = Section(name="A", year_id=year.id, grade_id=grade.id)
        db.session.add(section)
        db.session.commit()
        student = User.query.filter_by(username="student").one()
        profile = StudentProfile(user_id=student.id, code="MAT-001")
        db.session.add(profile)
        db.session.commit()
        db.session.add(Enrollment(student_id=profile.id, section_id=section.id))
        db.session.commit()
        assert Enrollment.query.one().section.year.name == "2026-2027"

def test_protected_routes(client):
    assert client.get("/academic/").status_code == 302
    assert client.get("/academic/years").status_code == 302

def test_invalid_model(client):
    assert client.get("/academic/does-not-exist").status_code == 302
