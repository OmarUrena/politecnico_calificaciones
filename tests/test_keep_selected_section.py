"""Comprueba que el formulario recuerde la última sección tras matricular."""
import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlparse

from app import db
from app.models import User, StudentProfile, SchoolYear, Grade, Section, Enrollment


class SectionParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.selected = None

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "select" and data.get("id") == "section_id":
            self.inside = True
        if self.inside and tag == "option" and "selected" in data:
            self.selected = data.get("value")

    def handle_endtag(self, tag):
        if tag == "select" and self.inside:
            self.inside = False


def csrf(html):
    return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)


def login(client):
    page = client.get("/auth/login")
    response = client.post("/auth/login", data={
        "username": "admin",
        "password": "Prueba12345!",
        "csrf_token": csrf(page.get_data(as_text=True)),
    })
    assert response.status_code in (200, 302)


def test_remember_section_after_enrollment(client, app):
    with app.app_context():
        year = SchoolYear(name="2026-2027")
        grade = Grade(name="4to.")
        db.session.add_all([year, grade])
        db.session.flush()
        section_a = Section(name="A Informática", year_id=year.id, grade_id=grade.id)
        section_b = Section(name="B Farmacia", year_id=year.id, grade_id=grade.id)
        db.session.add_all([section_a, section_b])
        db.session.flush()
        student = User.query.filter_by(username="student").one()
        profile = StudentProfile(user_id=student.id, code="P-001")
        db.session.add(profile)
        db.session.commit()
        sid, eid = section_a.id, profile.id

    login(client)
    form_page = client.get("/academic/enrollments")
    assert form_page.status_code == 200
    response = client.post("/academic/enrollments", data={
        "csrf_token": csrf(form_page.get_data(as_text=True)),
        "student_id": str(eid),
        "section_id": str(sid),
        "numero_orden": "4",
    }, follow_redirects=False)
    assert response.status_code == 302
    location = response.headers["Location"]
    assert parse_qs(urlparse(location).query).get("section_id") == [str(sid)]

    new_page = client.get(location)
    assert new_page.status_code == 200
    html = new_page.get_data(as_text=True)
    parser = SectionParser()
    parser.feed(html)
    assert parser.selected == str(sid)

    with app.app_context():
        record = Enrollment.query.one()
        assert record.section_id == sid and record.numero_orden == 4


def test_nonexistent_section_is_not_preselected(client):
    login(client)
    page = client.get("/academic/enrollments?section_id=999999")
    assert page.status_code == 200
    parser = SectionParser()
    parser.feed(page.get_data(as_text=True))
    assert parser.selected is None
