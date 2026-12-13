
def test_register(client):
    response = client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password123"},
    )
    assert response.status_code == 201
    assert "password" not in response.json()

def test_register_duplicate_email(client):
    response = client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password123"},
    )
    response = client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password123"},
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "Email already registered"

def test_register_short_password(client):
    response = client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "1234"}
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "password"]

def test_login_success(client):
    client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password123"}
    )
    response = client.post(
        "/auth/login",
        data={"username": "test@example.com", "password": "password123"} 
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_with_wrong_password(client):
    client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password123"}
    )
    response = client.post(
        "/auth/login",
        data={"username": "test@example.com", "password": "passworabcd"} 
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password" 

def test_login(client):
    client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password123"}
    )
    response = client.post(
        "/auth/login",
        data={"username": "test@example.com", "password": "password123"} 
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    token = response.json()["access_token"]                                       # step 3: get the token

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})   # step 4: use it

    assert response.status_code == 200                                            # step 5: check
    assert response.json()["email"] == "test@example.com"