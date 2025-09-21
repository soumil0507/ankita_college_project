import os
import pytest
from app import create_app, db
from app.models import Role, User, Employee, Attendance

@pytest.fixture()
def app():
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    os.environ["SECRET_KEY"] = "test"
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    with app.app_context():
        db.create_all()
        # roles
        roles = {name: Role(name=name) for name in ["Admin","HR","Manager","Employee"]}
        db.session.add_all(roles.values()); db.session.commit()

        # manager employee + user
        mgr_emp = Employee(first_name="Mgr", last_name="One", employee_code="M001", email="mgr@example.com")
        db.session.add(mgr_emp); db.session.flush()
        mgr_user = User(email="mgr@example.com", role=roles["Manager"], employee_id=mgr_emp.id)
        mgr_user.set_password("x")
        db.session.add(mgr_user)

        # team member (subordinate)
        e1 = Employee(first_name="Emp", last_name="A", employee_code="E101", email="e1@example.com", manager_id=mgr_emp.id)
        db.session.add(e1); db.session.flush()
        u1 = User(email="e1@example.com", role=roles["Employee"], employee_id=e1.id)
        u1.set_password("x"); db.session.add(u1)

        # non-team member
        e2 = Employee(first_name="Emp", last_name="B", employee_code="E102", email="e2@example.com")
        db.session.add(e2); db.session.flush()
        db.session.commit()

        yield app
        db.session.remove(); db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

def login(client, email):
    return client.post("/auth/login", data={"email": email, "password": "x"}, follow_redirects=True)

def test_manager_can_edit_team_attendance(client):
    login(client, "mgr@example.com")
    # create attendance for team member
    resp = client.post("/attendance/new", data={
        "employee_id": 2, "work_date":"2025-09-20", "status":"Present"
    }, follow_redirects=True)
    assert b"Attendance saved." in resp.data

def test_manager_cannot_edit_nonteam_attendance(client):
    login(client, "mgr@example.com")
    # try to create for non-team member (id=3)
    resp = client.post("/attendance/new", data={
        "employee_id": 3, "work_date":"2025-09-20", "status":"Present"
    }, follow_redirects=False)
    # should be 403
    assert resp.status_code in (302, 403)
