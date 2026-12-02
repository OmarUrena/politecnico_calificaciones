from app import db
from app.models import SchoolYear, Grade, Section, StudentProfile, User, Enrollment
from flask_login import login_user

def test_promotions_preserve_history(app, client):
    with app.app_context():
        db.session.add_all([SchoolYear(name="2026-2027"), SchoolYear(name="2027-2028"), Grade(name="4to")])
        db.session.commit()
        years = SchoolYear.query.order_by(SchoolYear.id).all()
        grade = Grade.query.one()
        a = Section(name="A", year_id=years[0].id, grade_id=grade.id)
        b = Section(name="B", year_id=years[1].id, grade_id=grade.id)
        db.session.add_all([a,b]); db.session.commit()
        student = User.query.filter_by(username="student").one()
        profile = StudentProfile(user_id=student.id, code="T-001")
        db.session.add(profile); db.session.commit()
        db.session.add(Enrollment(student_id=profile.id, section_id=a.id)); db.session.commit()
        source, target = a.id,b.id
    with client.session_transaction() as session:
        session["_user_id"] = str(1)
        session["_fresh"] = True
    # CSRF token fetched from the actual form
    response = client.get("/academic/promotions")
    assert response.status_code == 200
    html = response.data.decode()
    import re
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
    assert token
    response = client.post("/academic/promotions", data={
        "csrf_token": token.group(1),
        "source_section_id": source, "target_section_id": target,
        "submit": "Promover estudiantes"
    })
    assert response.status_code == 302
    with app.app_context():
        assert Enrollment.query.count() == 2
        assert {e.section_id for e in Enrollment.query.all()} == {source,target}
