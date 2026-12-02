import pytest
from werkzeug.security import generate_password_hash
from app import create_app, db
from app.models import User


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "testing-only-secret-do-not-use-in-production",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "test.db"),
        "WTF_CSRF_ENABLED": True,
    })
    with app.app_context():
        db.create_all()
        db.session.add(User(username="admin", email="admin@example.test",
                            full_name="Administrador de prueba", role="admin",
                            password_hash=generate_password_hash("Prueba12345!", method="scrypt")))
        db.session.add(User(username="student", email="student@example.test",
                            full_name="Estudiante de prueba", role="student",
                            password_hash=generate_password_hash("Prueba12345!", method="scrypt")))
        db.session.commit()
    yield app


@pytest.fixture
def client(app):
    return app.test_client()
