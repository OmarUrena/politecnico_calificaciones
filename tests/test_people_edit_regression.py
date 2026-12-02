"""Regresion: la edicion no envia el selector de cuenta de la pantalla de alta."""
import re

from werkzeug.security import generate_password_hash
from app import db
from app.models import User, StudentProfile


def _token(client, path):
    html = client.get(path).data
    found = re.search(rb'name="csrf_token"[^>]*value="([^"]+)"', html)
    assert found, "No se encontro el token CSRF"
    return found.group(1).decode()


def test_edit_student_without_existing_user_selector(client, app):
    with app.app_context():
        student = User(
            username="estudiante_edicion",
            email="estudiante.edicion@example.com",
            full_name="Nombre Original",
            role="student",
            enabled=True,
            password_hash=generate_password_hash("Segura12345!", method="scrypt"),
        )
        db.session.add(student)
        db.session.flush()
        profile = StudentProfile(user_id=student.id, code="MAT-EDICION-1")
        db.session.add(profile)
        db.session.commit()
        profile_id = profile.id

    login_url = "/auth/login"
    response = client.post(login_url, data={
        "csrf_token": _token(client, login_url),
        "username": "admin",
        "password": "Prueba12345!",
    })
    assert response.status_code in (200, 302)

    path = f"/people/students/{profile_id}/edit"
    edit_token = _token(client, path)
    result = client.post(path, data={
        "csrf_token": edit_token,
        "full_name": "Nombre Modificado",
        "code": "MAT-EDICION-1",
        "email": "estudiante.edicion@example.com",
        "phone": "8095550101",
        # El HTML de editar NO manda existing_user_id.
    }, follow_redirects=True)
    assert result.status_code == 200
    assert "Ficha actualizada." in result.get_data(as_text=True)

    with app.app_context():
        updated = db.session.get(StudentProfile, profile_id)
        assert updated.user.full_name == "Nombre Modificado"
        assert updated.code == "MAT-EDICION-1"
