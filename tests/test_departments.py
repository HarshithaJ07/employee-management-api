def create_department(client, auth_headers):
    response = client.post(
        "/departments/",
        json={"name": "IT"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["name"] == "IT"

def test_create_departments(client, auth_headers):
    client.post("/departments/", json={"name": "IT"}, headers=auth_headers)

    response = client.get("/departments/", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_department_employees_not_found(client, auth_headers):
    response = client.get("/departments/999/employees", headers=auth_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Department not found"

def test_filter_by_department(client, auth_headers):
    dept = client.post("/departments/", json={"name": "IT"}, headers=auth_headers)
    dept_id = dept.json()["id"]
    client.post(
        "/employees/",
        json={"name": "Ravi Kumar", "department_id": dept_id},
        headers=auth_headers,
    )
    client.post(
        "/employees/",
        json={"name": "Asha Rao"},
        headers=auth_headers,
    )

    response = client.get(f"/employees/?department_id={dept_id}", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Ravi Kumar"