
import re
from app.models import User, StudentProfile, TeacherProfile, PersonDetails
from werkzeug.security import check_password_hash

def token(client, path):
    response = client.get(path)
    return re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', response.data).group(1).decode()

def login(client, username="admin"):
    return client.post("/auth/login", data={
        "username": username, "password": "Prueba12345!",
        "csrf_token": token(client, "/auth/login")})

def test_create_student_and_account(client, app):
    login(client)
    path = "/people/students/new"
    response = client.post(path, data={
        "csrf_token": token(client, path), "existing_user_id": "0",
        "full_name": "Ana Ejemplo", "code": "MAT-NEW",
        "email": "ana@example.com", "username": "ana_ejemplo",
        "password": "ClaveSegura123!", "guardian1_name": "Tutor de Ana",
    }, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        user = User.query.filter_by(username="ana_ejemplo").one()
        assert user.role == "student"
        assert check_password_hash(user.password_hash, "ClaveSegura123!")
        assert StudentProfile.query.filter_by(user_id=user.id).one().code == "MAT-NEW"
        assert PersonDetails.query.filter_by(user_id=user.id).one().guardian1_name == "Tutor de Ana"

def test_duplicate_rolls_back(client, app):
    login(client)
    path = "/people/teachers/new"
    payload = {"existing_user_id": "0", "full_name": "Profesor Uno", "code": "DOC-1",
        "email": "profesor@example.com", "username": "profesor_uno", "password": "ClaveSegura123!"}
    client.post(path, data={**payload, "csrf_token": token(client, path)})
    payload.update({"email": "otro@example.com", "username": "profesor_dos"})
    response = client.post(path, data={**payload, "csrf_token": token(client, path)})
    assert b"existe" in response.data
    with app.app_context():
        assert TeacherProfile.query.count() == 1
        assert User.query.filter_by(username="profesor_dos").first() is None

def test_student_cannot_access_people(client):
    login(client, "student")
    assert client.get("/people/students").status_code == 403
