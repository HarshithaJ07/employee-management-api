def test_employees_not_found(client, auth_headers):
    response = client.get("/employees/999", headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Employee not found"

def test_create_employee(client, auth_headers):
    response = client.post(
        "/employees/",
        json={"name": "Ravi Kumar", "salary": 50000},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert "id" in response.json()
    assert response.json()["name"] == "Ravi Kumar"

def test_create_employee_with_no_name(client, auth_headers):
    response = client.post(
        "/employees/",
        json={"name": "     ", "salary": 50000},
        headers=auth_headers,
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "name"]

def test_wrong_departemnt(client, auth_headers):
    response = client.post(
        "/employees/",
        json={"name": "Ravi Kumar", "salary": 50000, "department_id": 777},
        headers=auth_headers,
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Department not found"

def test_get_employee_by_id(client, auth_headers):
    created = client.post(
        "/employees/",
        json={"name": "Ravi Kumar", "salary": 50000},
        headers=auth_headers,
    )
    employee_id = created.json()["id"]

    response = client.get(f"/employees/{employee_id}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "Ravi Kumar"


def test_patch_only_salary(client, auth_headers):
    created = client.post(
        "/employees/",
        json={"name": "Ravi Kumar", "salary": 50000},
        headers=auth_headers,
    )
    employee_id = created.json()["id"]

    response = client.patch(
        f"/employees/{employee_id}",
        json={"salary": 60000},
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["salary"] == 60000
    assert response.json()["name"] == "Ravi Kumar"

def test_pagination_limit(client, auth_headers):
    for name in ["Ravi Kumar", "Asha Rao", "Kiran Shetty"]:
        client.post("/employees/", json={"name": name}, headers=auth_headers)
    response = client.get("/employees/?limit=2", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()) == 2

def test_delete_employee_as_user_forbidden(client, auth_headers):
    created = client.post(
        "/employees/",
        json={"name": "Ravi Kumar", "salary": 50000},
        headers=auth_headers,
    )
    employee_id = created.json()["id"]

    response = client.delete(f"/employees/{employee_id}", headers=auth_headers)

    assert response.status_code == 403
    assert response.json()["detail"] == "Admins only"

def test_delete_employee_as_admin(client, admin_headers):
    created = client.post(
        "/employees/",
        json={"name": "Ravi Kumar", "salary": 50000},
        headers=admin_headers,
    )
    employee_id = created.json()["id"]

    response = client.delete(f"/employees/{employee_id}", headers=admin_headers)
    assert response.status_code == 200

    check = client.get(f"/employees/{employee_id}", headers=admin_headers)
    assert check.status_code == 404