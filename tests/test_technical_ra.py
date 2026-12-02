"""Pruebas para RA: ponderación, oportunidades, permisos y boletines acumulativos."""
from app import db
from app.models import (
    Course, Enrollment, Grade, SchoolYear, Section, StudentProfile,
    TeacherProfile, TeachingAssignment, SectionHomeroomTeacher, TechnicalRA, TechnicalRAMark,
    TechnicalRAMarkAudit, User,
)
from werkzeug.security import generate_password_hash
from test_grading import login, csrf


def setup_ra(app):
    with app.app_context():
        y = SchoolYear(name="2026-2027")
        grade = Grade(name="4to de Secundaria")
        db.session.add_all([y, grade])
        db.session.flush()
        section = Section(name="A", grade_id=grade.id, year_id=y.id)
        course = Course(name="Tecnologías Digitales", code="TEC-DIG", kind="technical")
        teacher = User(
            username="tecnico", email="tecnico@example.test",
            full_name="Docente RA", role="teacher",
            password_hash=generate_password_hash("Prueba12345!", method="scrypt"),
        )
        db.session.add_all([section, course, teacher])
        db.session.flush()
        tp = TeacherProfile(user_id=teacher.id, code="DOC-RA")
        stud = db.session.query(User).filter_by(username="student").one()
        sp = StudentProfile(user_id=stud.id, code="EST-RA")
        db.session.add_all([tp, sp])
        db.session.flush()
        enrollment = Enrollment(student_id=sp.id, section_id=section.id, numero_orden=5)
        assignment = TeachingAssignment(teacher_id=tp.id, section_id=section.id, course_id=course.id)
        db.session.add_all([
            enrollment, assignment,
            SectionHomeroomTeacher(section_id=section.id, teacher_id=tp.id,
                                   teacher_name="Docente RA"),
        ])
        db.session.commit()
        return assignment.id, enrollment.id, section.id


def configure(client, aid, weights=(10, 90)):
    url = f"/grading/technical/{aid}"
    payload = {"csrf_token": csrf(client, url), "action": "configure",
               "ra_count": str(len(weights))}
    payload.update({f"maximum_{index}": str(weight)
                    for index, weight in enumerate(weights, 1)})
    return client.post(url, data=payload, follow_redirects=True)


def test_ra_configuration_and_technical_access(client, app):
    aid, eid, _ = setup_ra(app)
    login(client, "tecnico")
    assert client.get(f"/grading/technical/{aid}").status_code == 200
    bad = configure(client, aid, (20, 20))
    assert "deben sumar 100" in bad.get_data(as_text=True)
    with app.app_context():
        assert db.session.query(TechnicalRA).count() == 0
    response = configure(client, aid, (10, 90))
    assert response.status_code == 200
    assert "100/100" in response.get_data(as_text=True)
    with app.app_context():
        assert [ra.maximum for ra in db.session.query(TechnicalRA).order_by(TechnicalRA.number)] == [10, 90]


def test_ra_marks_nc_sequence_audit_period_reports(client, app):
    aid, eid, sid = setup_ra(app)
    login(client, "tecnico")
    configure(client, aid)
    url = f"/grading/technical/{aid}"
    with app.app_context():
        ra1, ra2 = db.session.query(TechnicalRA).order_by(TechnicalRA.number).all()
        id1, id2 = ra1.id, ra2.id

    response = client.post(url, data={
        "csrf_token": csrf(client, url), "action": "save", "period": "1",
        f"ra_{eid}_{id1}_1": "8",
        f"ra_{eid}_{id2}_1": "NC",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert "2 cambio(s)" in response.get_data(as_text=True)
    p1 = client.get(f"/grading/reports/section/{sid}?period=1").get_data(as_text=True)
    assert "8/10" in p1 and "NC" in p1 and "N.º de orden:" in p1
    assert "<strong>N.º de orden:</strong> 5" in p1
    with app.app_context():
        assert db.session.query(TechnicalRAMarkAudit).count() == 2

    response = client.post(url, data={
        "csrf_token": csrf(client, url), "action": "save", "period": "2",
        f"ra_{eid}_{id2}_2": "70",
    }, follow_redirects=True)
    assert "1 cambio(s)" in response.get_data(as_text=True)
    # P1 no debe anticipar la segunda oportunidad guardada en P2.
    p1_again = client.get(f"/grading/reports/section/{sid}?period=1").get_data(as_text=True)
    p2 = client.get(f"/grading/reports/section/{sid}?period=2").get_data(as_text=True)
    assert "70/90" not in p1_again
    assert "70/90" in p2 and "78/100" in p2
    with app.app_context():
        assert db.session.query(TechnicalRAMark).count() == 3
        assert db.session.query(TechnicalRAMarkAudit).count() == 3
    # No se permite reconfigurar RA que ya tienen notas.
    blocked = configure(client, aid, (50, 50))
    assert "bloqueada" in blocked.get_data(as_text=True) or "No puedes modificar" in blocked.get_data(as_text=True)
    with app.app_context():
        assert [ra.maximum for ra in db.session.query(TechnicalRA).order_by(TechnicalRA.number)] == [10, 90]


def test_ra_invalid_scores_and_skipped_opportunity(client, app):
    aid, eid, _ = setup_ra(app)
    login(client, "tecnico")
    configure(client, aid)
    url = f"/grading/technical/{aid}"
    with app.app_context():
        id1, id2 = [ra.id for ra in db.session.query(TechnicalRA).order_by(TechnicalRA.number)]
    for bad in ("6", "11", "7.5", "-1", "1e1"):
        response = client.post(url, data={
            "csrf_token": csrf(client, url), "action": "save", "period": "1",
            f"ra_{eid}_{id1}_1": bad,
        }, follow_redirects=True)
        assert response.status_code == 200
        with app.app_context():
            assert db.session.query(TechnicalRAMark).count() == 0
    # Una 2.ª oportunidad requiere NC en la primera.
    client.post(url, data={
        "csrf_token": csrf(client, url), "action": "save", "period": "2",
        f"ra_{eid}_{id2}_2": "75",
    }, follow_redirects=True)
    with app.app_context():
        assert db.session.query(TechnicalRAMark).count() == 0
    # La especial no se registra en P1, aunque existan tres NC.
    client.post(url, data={
        "csrf_token": csrf(client, url), "action": "save", "period": "1",
        f"ra_{eid}_{id2}_1": "NC", f"ra_{eid}_{id2}_2": "NC",
        f"ra_{eid}_{id2}_3": "NC", f"ra_{eid}_{id2}_4": "70",
    }, follow_redirects=True)
    with app.app_context():
        assert db.session.query(TechnicalRAMark).count() == 0


def test_ra_permissions_and_no_legacy_technical_route(client, app):
    aid, _, _ = setup_ra(app)
    login(client, "student")
    assert client.get(f"/grading/technical/{aid}").status_code == 403
    with client.session_transaction() as sess:
        sess.clear()
    login(client, "admin")
    response = client.get(f"/grading/assignment/{aid}")
    assert response.status_code == 302
    assert f"/grading/technical/{aid}" in response.headers["Location"]
