from app import db
from app.models import OfficialGrade
from test_grading import setup, login, csrf


def test_registro_minerd_rechaza_decimales(client, app):
    assignment_id, enrollment_id, _, _ = setup(app)
    with app.app_context():
        from app.models import Grade
        grade = db.session.query(Grade).first()
        grade.name = "3ro de Secundaria"
        db.session.commit()
    login(client, "profesor")
    url = f"/grading/official/{assignment_id}"
    token = csrf(client, url)
    response = client.post(
        url,
        data={"csrf_token": token, f"n_{enrollment_id}_1_1_P": "55.5"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    with app.app_context():
        assert db.session.query(OfficialGrade).count() == 0


def test_registro_minerd_muestra_enteros_sin_punto_cero(client, app):
    assignment_id, enrollment_id, _, _ = setup(app)
    with app.app_context():
        from app.models import Grade
        grade = db.session.query(Grade).first()
        grade.name = "3ro de Secundaria"
        db.session.commit()
    login(client, "profesor")
    url = f"/grading/official/{assignment_id}"
    token = csrf(client, url)
    response = client.post(
        url,
        data={"csrf_token": token, f"n_{enrollment_id}_1_1_P": "55"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    markup = response.get_data(as_text=True)
    assert f'name="n_{enrollment_id}_1_1_P" value="55"' in markup
