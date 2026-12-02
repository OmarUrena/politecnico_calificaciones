"""Firmas de boletines: permisos, persistencia, separación por años y secciones."""
import re

from werkzeug.security import generate_password_hash
from app import db
from app.models import (
    User, Grade, SchoolYear, Section, StudentProfile, TeacherProfile,
    Enrollment, SchoolYearDirector, SectionHomeroomTeacher,
)
from test_grading import login


def setup_signers(app):
    with app.app_context():
        years = [SchoolYear(name="2026-2027"), SchoolYear(name="2027-2028")]
        grade = Grade(name="3ro")
        teacher_user = User(
            username="encargado", email="encargado@example.test", full_name="Docente Responsable",
            role="teacher", password_hash=generate_password_hash("Prueba12345!", method="scrypt")
        )
        db.session.add_all([*years, grade, teacher_user])
        db.session.flush()
        sections = [
            Section(name="A", year_id=years[0].id, grade_id=grade.id),
            Section(name="B", year_id=years[0].id, grade_id=grade.id),
            Section(name="A", year_id=years[1].id, grade_id=grade.id),
        ]
        profile = TeacherProfile(user_id=teacher_user.id, code="DOC-ENC")
        student = db.session.query(User).filter_by(username="student").one()
        student_profile = StudentProfile(user_id=student.id, code="EST-ENC")
        db.session.add_all([*sections, profile, student_profile])
        db.session.flush()
        db.session.add_all([Enrollment(student_id=student_profile.id, section_id=sections[0].id),
                            Enrollment(student_id=student_profile.id, section_id=sections[2].id)])
        db.session.commit()
        return years[0].id, years[1].id, sections[0].id, sections[1].id, sections[2].id, profile.id


def token_for_form(client, prefix):
    page = client.get("/academic/report-signatures")
    assert page.status_code == 200
    match = re.search(r'name="' + prefix + r'-csrf_token"[^>]*value="([^"]+)"',
                      page.get_data(as_text=True))
    assert match, "No se encontró el token del formulario " + prefix
    return match.group(1)


def save_director(client, year, name):
    return client.post("/academic/report-signatures", data={
        "signatory_type": "director", "director-csrf_token": token_for_form(client, "director"),
        "director-year_id": str(year), "director-director_name": name,
        "director-submit": "Guardar director/a",
    }, follow_redirects=True)


def save_homeroom(client, section, teacher_id):
    return client.post("/academic/report-signatures", data={
        "signatory_type": "homeroom", "homeroom-csrf_token": token_for_form(client, "homeroom"),
        "homeroom-section_id": str(section), "homeroom-teacher_id": str(teacher_id),
        "homeroom-submit": "Guardar maestro/a encargado/a",
    }, follow_redirects=True)


def test_signatures_in_boletin_and_history(client, app):
    year1, year2, section_a, section_b, section_next, teacher_id = setup_signers(app)
    login(client, "admin")
    assert "Firmas de boletines" in client.get("/academic/").get_data(as_text=True)
    assert save_director(client, year1, "Dirección Escolar Uno").status_code == 200
    assert save_homeroom(client, section_a, teacher_id).status_code == 200

    page = client.get(f"/grading/reports/section/{section_a}?period=1").get_data(as_text=True)
    assert "Dirección Escolar Uno" in page
    assert "Docente Responsable" in page
    assert "Maestro/a encargado/a del grado" in page
    assert "Director/a del centro educativo" in page

    other_section = client.get(f"/grading/reports/section/{section_b}?period=1").get_data(as_text=True)
    assert "Dirección Escolar Uno" not in other_section  # sección vacía: no se imprime un boletín
    with app.app_context():
        assert SchoolYearDirector.query.filter_by(year_id=year1).one().name == "Dirección Escolar Uno"
        assert SectionHomeroomTeacher.query.filter_by(section_id=section_a).one().teacher_name == "Docente Responsable"
    # Año siguiente no hereda el director, pero sigue pudiendo generar boletines.
    page_next = client.get(f"/grading/reports/section/{section_next}?period=1").get_data(as_text=True)
    assert "Dirección Escolar Uno" not in page_next
    assert "Docente Responsable" not in page_next
    assert save_director(client, year2, "Dirección Escolar Dos").status_code == 200
    page_next = client.get(f"/grading/reports/section/{section_next}?period=1").get_data(as_text=True)
    assert "Dirección Escolar Dos" in page_next
    assert "Dirección Escolar Uno" not in page_next


def test_signatures_can_be_changed_and_removed(client, app):
    y1, _y2, section, _section_b, _next, teacher_id = setup_signers(app)
    login(client, "admin")
    save_director(client, y1, "Directora Primera")
    save_director(client, y1, "Directora Segunda")
    save_homeroom(client, section, teacher_id)
    assert save_homeroom(client, section, 0).status_code == 200
    with app.app_context():
        assert SchoolYearDirector.query.filter_by(year_id=y1).count() == 1
        assert SchoolYearDirector.query.filter_by(year_id=y1).one().name == "Directora Segunda"
        assert SectionHomeroomTeacher.query.filter_by(section_id=section).count() == 0
    page = client.get(f"/grading/reports/section/{section}?period=2").get_data(as_text=True)
    assert "Directora Segunda" in page
    assert "Docente Responsable" not in page


def test_only_managers_can_configure_signatures(client, app):
    y1, _y2, section, _section_b, _next, teacher_id = setup_signers(app)
    assert client.get("/academic/report-signatures").status_code == 302
    login(client, "student")
    assert client.get("/academic/report-signatures").status_code == 403
    with client.session_transaction() as sess:
        sess.clear()
    login(client, "encargado")
    assert client.get("/academic/report-signatures").status_code == 403
    with client.session_transaction() as sess:
        sess.clear()
    login(client, "admin")
    bad = client.post("/academic/report-signatures", data={
        "signatory_type": "director", "director-year_id": str(y1),
        "director-director_name": "No debe guardarse",
    })
    assert bad.status_code == 400  # CSRF protege ambas configuraciones.
    invalid = save_homeroom(client, section, 9999)
    assert invalid.status_code == 200
    with app.app_context():
        assert SectionHomeroomTeacher.query.count() == 0
