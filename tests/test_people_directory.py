from app.models import User, StudentProfile, TeacherProfile
from app import db
from werkzeug.security import generate_password_hash

def login(client):
    import re
    r = client.get("/auth/login")
    token = re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', r.data).group(1).decode()
    client.post("/auth/login", data={"username":"admin","password":"Prueba12345!","csrf_token":token})

def test_visual_directory_and_filters(client, app):
    login(client)
    with app.app_context():
        for role, model, code in (("student", StudentProfile, "EST-100"), ("teacher", TeacherProfile, "DOC-100")):
            user = User(username=code.lower(), email=f"{code.lower()}@example.com",
                        full_name=f"Ejemplo {role}", role=role, enabled=True,
                        password_hash=generate_password_hash("Prueba12345!", method="scrypt"))
            db.session.add(user)
            db.session.flush()
            db.session.add(model(user_id=user.id, code=code))
        db.session.commit()
    response = client.get("/people/students?q=EST-100")
    assert response.status_code == 200
    assert b"EST-100" in response.data
    assert b"DOC-100" not in response.data
    assert b"Sin asignaci" in response.data
    response = client.get("/people/teachers?assignment=unassigned")
    assert response.status_code == 200
    assert b"DOC-100" in response.data
    assert b"EST-100" not in response.data
