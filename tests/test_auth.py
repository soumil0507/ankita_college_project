import os
import pytest
from app import create_app, db
from app.models import User

@pytest.fixture()
def app():
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    os.environ["SECRET_KEY"] = "test"
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

def test_register_login_logout(client):
    # register
    resp = client.post("/auth/register", data={
        "email": "user@example.com",
        "password": "Password123!",
        "confirm": "Password123!",
        "submit": "Register"
    }, follow_redirects=True)
    assert b"Registration successful" in resp.data

    # login
    resp = client.post("/auth/login", data={
        "email": "user@example.com",
        "password": "Password123!",
        "submit": "Log In"
    }, follow_redirects=True)
    assert b"Welcome back!" in resp.data

    # dashboard (protected)
    resp = client.get("/dashboard")
    assert resp.status_code == 200
    assert b"user@example.com" in resp.data

    # logout
    resp = client.get("/auth/logout", follow_redirects=True)
    assert b"Logged out." in resp.data
