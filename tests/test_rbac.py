import os
import pytest
from app import create_app, db
from app.models import Role, User, Employee

@pytest.fixture()
def app():
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    os.environ["SECRET_KEY"] = "test"
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with app.app_context():
        db.create_all()
        # seed roles
        for name in ["Admin","HR","Manager","Employee"]:
            if not Role.query.filter_by(name=name).first():
                db.session.add(Role(name=name))
        db.session.commit()
        # HR user
        hr = User(email="hr@example.com", role=Role.query.filter_by(name="HR").first())
        hr.set_password("x")
        db.session.add(hr)
        # Employee user + employee profile
        emp_profile = Employee(first_name="A", last_name="B", employee_code="E001", email="e1@example.com")
        db.session.add(emp_profile); db.session.flush()
        emp_user = User(email="emp1@example.com", role=Role.query.filter_by(name="Employee").first(), employee_id=emp_profile.id)
        emp_user.set_password("x")
        db.session.add(emp_user)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

def login(client, email):
    return client.post("/auth/login", data={"email": email, "password": "x", "submit":"Log In"}, follow_redirects=True)

def test_hr_can_create_employee(client):
    login(client, "hr@example.com")
    resp = client.post("/employees/new", data={
        "first_name": "C", "last_name":"D", "employee_code":"E002",
        "email":"e2@example.com", "department":"IT", "designation":"Eng",
        "date_joined":"2025-09-01", "is_active":"y", "submit":"Save"
    }, follow_redirects=True)
    assert b"Employee created." in resp.data

def test_employee_cannot_create_employee(client):
    login(client, "emp1@example.com")
    resp = client.get("/employees/new", follow_redirects=False)
    assert resp.status_code in (302, 403)  # redirect to /auth/login if not authed, else 403
    if resp.status_code == 302:
        # follow to see 403 or login
        resp2 = client.get("/employees/new", follow_redirects=True)
        assert resp2.status_code == 403 or b"Login" in resp2.data
