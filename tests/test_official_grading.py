from decimal import Decimal
from app.grading import official_calculate
from app import db
from app.models import OfficialGrade, OfficialGradeAudit
from test_grading import setup, login, csrf


def test_official_average_recovery_and_final():
    values = {(g, p, "P"): Decimal("80") for g in range(1, 5) for p in range(1, 5)}
    values[(1, 2, "P")] = Decimal("60")
    values[(1, 2, "RP")] = Decimal("90")
    result = official_calculate(values)
    assert result["pcs"][0] == Decimal("82.5")
    assert result["cf"] == Decimal("81")
    assert result["status"] == "A"


def test_official_incomplete_is_not_zero():
    result = official_calculate({(1, 1, "P"): Decimal("0")})
    assert result["cf"] is None
    assert result["status"] == "Pend."


def test_official_completiva_extraordinaria():
    vals = {(g, p, "P"): Decimal("60") for g in range(1, 5) for p in range(1, 5)}
    vals[(0, 0, "CEC")] = Decimal("65")
    vals[(0, 0, "CEX")] = Decimal("80")
    result = official_calculate(vals)
    assert result["cf"] == Decimal("60")
    assert result["ccf"] == Decimal("63")
    assert result["cexf"] == Decimal("74")
    assert result["status"] == "A"


def test_teacher_official_save_and_audit(client, app):
    assignment_id, enrollment_id, _, _ = setup(app)
    with app.app_context():
        from app.models import Grade
        grade = db.session.query(Grade).first()
        grade.name = "3ro de Secundaria"
        db.session.commit()
    login(client, "profesor")
    url = f"/grading/official/{assignment_id}"
    token = csrf(client, url)
    resp = client.post(url, data={
        "csrf_token": token, f"n_{enrollment_id}_1_1_P": "65",
        f"n_{enrollment_id}_1_1_RP": "85",
    }, follow_redirects=True)
    assert resp.status_code == 200
    with app.app_context():
        assert db.session.query(OfficialGrade).count() == 2
        assert db.session.query(OfficialGradeAudit).count() == 2
    token = csrf(client, url)
    client.post(url, data={"csrf_token": token,
                           f"n_{enrollment_id}_1_1_P": "70",
                           f"n_{enrollment_id}_1_1_RP": "90"}, follow_redirects=True)
    with app.app_context():
        assert db.session.query(OfficialGrade).count() == 2


def test_student_denied_official(client, app):
    assignment_id, _, _, _ = setup(app)
    login(client, "student")
    assert client.get(f"/grading/official/{assignment_id}").status_code == 403
