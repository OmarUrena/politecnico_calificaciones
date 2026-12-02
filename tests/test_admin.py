import re
from app import db
from app.models import User
from werkzeug.security import check_password_hash

def csrf(html):
    return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)

def login(client, username="admin"):
    page = client.get("/auth/login")
    return client.post("/auth/login", data={"username": username, "password": "Prueba12345!",
                       "csrf_token": csrf(page.get_data(as_text=True))}, follow_redirects=True)

def test_admin_create_edit_reset_disable(client, app):
    login(client)
    page = client.get("/admin/users/new")
    assert page.status_code == 200
    token = csrf(page.get_data(as_text=True))
    result = client.post("/admin/users/new", data=dict(csrf_token=token, username="docente1",
        full_name="Docente Uno", email="docente1@example.com", role="teacher",
        enabled="y", password="NuevaClave123!"), follow_redirects=True)
    assert b"docente1" in result.data
    with app.app_context():
        u = User.query.filter_by(username="docente1").one()
        uid = u.id
        assert check_password_hash(u.password_hash, "NuevaClave123!")
    page = client.get(f"/admin/users/{uid}/edit")
    result = client.post(f"/admin/users/{uid}/edit", data=dict(csrf_token=csrf(page.get_data(as_text=True)),
        username="docente1", full_name="Docente Editado", email="docente1@example.com",
        role="teacher", enabled="y"), follow_redirects=True)
    assert b"Docente Editado" in result.data
    page = client.get(f"/admin/users/{uid}/reset")
    client.post(f"/admin/users/{uid}/reset", data={"csrf_token":csrf(page.get_data(as_text=True)),
        "password":"OtraClave123!"})
    with app.app_context():
        assert check_password_hash(db.session.get(User, uid).password_hash, "OtraClave123!")
    page = client.get("/admin/users")
    client.post(f"/admin/users/{uid}/toggle", data={"csrf_token":csrf(page.get_data(as_text=True))})
    with app.app_context():
        assert not db.session.get(User, uid).enabled

def test_student_cannot_manage_users(client):
    login(client, "student")
    assert client.get("/admin/users").status_code == 403
    assert client.get("/admin/users/new").status_code == 403

def test_csrf_required(client):
    login(client)
    assert client.post("/admin/users/new", data={"username":"intruso"}).status_code == 400

def test_cannot_disable_only_admin(client, app):
    login(client)
    with app.app_context():
        uid = User.query.filter_by(username="admin").one().id
    page = client.get("/admin/users")
    client.post(f"/admin/users/{uid}/toggle", data={"csrf_token":csrf(page.get_data(as_text=True))})
    with app.app_context():
        assert db.session.get(User, uid).enabled

def test_duplicate_user_rejected(client, app):
    login(client)
    page = client.get("/admin/users/new")
    result = client.post("/admin/users/new", data=dict(csrf_token=csrf(page.get_data(as_text=True)),
        username="student", full_name="Otro", email="otro@example.com",
        role="teacher", enabled="y", password="NuevaClave123!"))
    assert b"ya existe" in result.data
    with app.app_context():
        assert User.query.filter_by(username="student").count() == 1
