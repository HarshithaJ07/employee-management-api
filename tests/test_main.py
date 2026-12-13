from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200

def test_get_employees_without_token():
    response = client.get("/employees")
    assert response.status_code == 401

def test_get_departments_without_token():
    response = client.get("/departments")
    assert response.status_code == 401

def test_get_auth_without_token():
    response = client.get("/auth/me")
    assert response.status_code == 401

def test_employee_with_fake_token():
    response = client.get("/employees", headers={"Authorization": "Bearer abc123"})
    assert response.status_code == 401