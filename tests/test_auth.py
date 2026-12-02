import re
from app import db
from app.models import User


def csrf(client, path="/auth/login"):
    response = client.get(path)
    return re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', response.data).group(1).decode()


def test_login_page(client):
    response = client.get("/auth/login")
    assert response.status_code == 200
    assert "Politécnico Profesor Plinio Martínez".encode() in response.data


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_valid_login_and_logout(client):
    response = client.post("/auth/login", data={
        "csrf_token": csrf(client), "username": "admin", "password": "Prueba12345!"
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Panel principal" in response.data
    token = re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', response.data).group(1).decode()
    response = client.post("/auth/logout", data={"csrf_token": token})
    assert response.status_code == 302
    assert client.get("/dashboard").status_code == 302


def test_invalid_login(client):
    response = client.post("/auth/login", data={
        "csrf_token": csrf(client), "username": "admin", "password": "incorrecta"
    })
    assert b"Credenciales" in response.data
    assert client.get("/dashboard").status_code == 302


def test_csrf_rejects_missing_token(client):
    response = client.post("/auth/login", data={"username": "admin", "password": "Prueba12345!"})
    assert response.status_code == 400


def test_external_redirect_rejected(client):
    response = client.post("/auth/login?next=https://malicioso.example/", data={
        "csrf_token": csrf(client), "username": "admin", "password": "Prueba12345!"
    })
    assert response.status_code == 302
    assert response.headers["Location"] == "/dashboard"


def test_password_is_hashed_and_disabled_account_rejected(app, client):
    with app.app_context():
        user = User.query.filter_by(username="admin").one()
        assert user.password_hash != "Prueba12345!"
        user.enabled = False
        db.session.commit()
    response = client.post("/auth/login", data={
        "csrf_token": csrf(client), "username": "admin", "password": "Prueba12345!"
    })
    assert b"Credenciales" in response.data


def test_database_init_is_idempotent(app):
    with app.app_context():
        before = db.session.query(User).count()
        db.create_all()
        assert db.session.query(User).count() == before
