def test_register_and_login(client):
    response = client.post(
        "/auth/register", json={"email": "new@example.com", "password": "password123"}
    )
    assert response.status_code == 201
    assert response.json()["role"] == "employee"
    assert "password" not in response.json()
    assert "hashed_password" not in response.json()

    response = client.post(
        "/auth/login", data={"username": "new@example.com", "password": "password123"}
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "new@example.com"


def test_register_duplicate_email(client):
    body = {"email": "dup@example.com", "password": "password123"}
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/register", json=body).status_code == 409


def test_register_short_password(client):
    response = client.post("/auth/register", json={"email": "a@example.com", "password": "short"})
    assert response.status_code == 422


def test_login_wrong_password(client):
    client.post("/auth/register", json={"email": "u@example.com", "password": "password123"})
    response = client.post(
        "/auth/login", data={"username": "u@example.com", "password": "wrongpassword"}
    )
    assert response.status_code == 401


def test_protected_endpoint_requires_token(client):
    assert client.get("/employees/").status_code == 401
    assert client.get("/departments/").status_code == 401


def test_invalid_token_rejected(client):
    response = client.get("/employees/", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_employee_role_cannot_create(client, auth_headers):
    headers = auth_headers("employee")
    assert client.get("/departments/", headers=headers).status_code == 200
    response = client.post("/departments/", json={"name": "Engineering"}, headers=headers)
    assert response.status_code == 403


def test_hr_cannot_delete(client, auth_headers):
    headers = auth_headers("hr")
    created = client.post("/departments/", json={"name": "HR"}, headers=headers)
    assert created.status_code == 201
    response = client.delete(f"/departments/{created.json()['id']}", headers=headers)
    assert response.status_code == 403
