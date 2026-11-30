import base64
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app  # noqa: E402

ADMIN = {"Authorization": "Basic " + base64.b64encode(b"admin:admin123").decode()}
STAFF = {"Authorization": "Basic " + base64.b64encode(b"employee:employee123").decode()}

NEW_EMP = {
    "emp_code": "EMP9001", "full_name": "Test User", "email": "test.user@company.com",
    "phone": "9000000000", "department": "Engineering", "designation": "Associate Software Engineer",
    "salary": 450000, "join_date": "2026-07-01", "city": "Hyderabad",
}


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    return app.test_client()


def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=True)


def test_login_page_loads(client):
    assert client.get("/login").status_code == 200


def test_wrong_password_is_rejected(client):
    assert b"Invalid username or password" in login(client, "admin", "wrong").data


def test_admin_sees_employee_list(client):
    response = login(client, "admin", "admin123")
    assert b"Total Employees" in response.data


def test_employee_cannot_open_admin_page(client):
    login(client, "employee", "employee123")
    response = client.get("/employees", follow_redirects=True)
    assert b"do not have permission" in response.data


def test_api_needs_login(client):
    assert client.get("/api/employees").status_code == 401


def test_api_blocks_non_admin(client):
    assert client.get("/api/employees", headers=STAFF).status_code == 403


def test_api_list_returns_sample_data(client):
    response = client.get("/api/employees", headers=ADMIN)
    assert response.status_code == 200
    assert len(response.get_json()) == 30


def test_api_create_update_delete(client):
    created = client.post("/api/employees", json=NEW_EMP, headers=ADMIN)
    assert created.status_code == 201
    emp_id = created.get_json()["id"]

    updated = client.put(f"/api/employees/{emp_id}", json={"salary": 500000}, headers=ADMIN)
    assert updated.get_json()["salary"] == 500000

    deleted = client.delete(f"/api/employees/{emp_id}", headers=ADMIN)
    assert deleted.status_code == 200
    assert client.get(f"/api/employees/{emp_id}", headers=ADMIN).status_code == 404


def test_api_rejects_bad_data(client):
    bad = dict(NEW_EMP, email="not-an-email", salary=-5)
    response = client.post("/api/employees", json=bad, headers=ADMIN)
    assert response.status_code == 400
    assert "email is not valid" in response.get_json()["errors"]


def test_duplicate_email_is_rejected(client):
    client.post("/api/employees", json=NEW_EMP, headers=ADMIN)
    again = dict(NEW_EMP, emp_code="EMP9002")
    response = client.post("/api/employees", json=again, headers=ADMIN)
    assert "email already exists" in response.get_json()["errors"]
