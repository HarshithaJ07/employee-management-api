from decimal import Decimal

from tests.conftest import employee_payload


def create_employee(client, headers, **overrides):
    response = client.post("/employees/", json=employee_payload(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def create_department(client, headers, name):
    response = client.post("/departments/", json={"name": name}, headers=headers)
    assert response.status_code == 201
    return response.json()


# ---------- Create ----------

def test_create_employee(client, admin):
    data = create_employee(client, admin)
    assert data["id"] > 0
    assert data["status"] == "active"
    assert data["dept_id"] is None
    assert Decimal(data["salary"]) == Decimal("75000.50")


def test_duplicate_email_returns_409(client, admin):
    create_employee(client, admin)
    response = client.post("/employees/", json=employee_payload(), headers=admin)
    assert response.status_code == 409


def test_unknown_department_returns_404_not_500(client, admin):
    response = client.post("/employees/", json=employee_payload(dept_id=999), headers=admin)
    assert response.status_code == 404
    assert "Department" in response.json()["detail"]


def test_validation_errors(client, admin):
    assert client.post("/employees/", json=employee_payload(salary="-5"), headers=admin).status_code == 422
    assert client.post("/employees/", json=employee_payload(email="abc"), headers=admin).status_code == 422
    assert client.post("/employees/", json=employee_payload(status="fired"), headers=admin).status_code == 422


# ---------- Read ----------

def test_get_employee_not_found(client, admin):
    assert client.get("/employees/999", headers=admin).status_code == 404


def test_list_pagination(client, admin):
    for i in range(5):
        create_employee(client, admin, email=f"user{i}@example.com")

    response = client.get("/employees/?skip=2&limit=2", headers=admin)
    body = response.json()
    assert response.status_code == 200
    assert body["total"] == 5
    assert len(body["items"]) == 2
    assert client.get("/employees/?limit=500", headers=admin).status_code == 422


def test_list_search_filter_and_sort(client, admin):
    eng = create_department(client, admin, "Engineering")
    create_employee(client, admin, first_name="Ravi", email="ravi@example.com", salary="40000", dept_id=eng["id"])
    create_employee(client, admin, first_name="Asha", email="asha@example.com", salary="90000", dept_id=eng["id"])
    create_employee(client, admin, first_name="Kiran", email="kiran@example.com", salary="60000", status="inactive")

    search = client.get("/employees/?search=rav", headers=admin).json()
    assert [e["first_name"] for e in search["items"]] == ["Ravi"]

    by_dept = client.get(f"/employees/?dept_id={eng['id']}", headers=admin).json()
    assert by_dept["total"] == 2

    inactive = client.get("/employees/?status=inactive", headers=admin).json()
    assert [e["first_name"] for e in inactive["items"]] == ["Kiran"]

    salary_range = client.get("/employees/?min_salary=50000&max_salary=95000", headers=admin).json()
    assert salary_range["total"] == 2

    sorted_desc = client.get("/employees/?sort_by=salary&order=desc", headers=admin).json()
    assert [e["first_name"] for e in sorted_desc["items"]] == ["Asha", "Kiran", "Ravi"]

    bad_range = client.get("/employees/?min_salary=100&max_salary=10", headers=admin)
    assert bad_range.status_code == 400


# ---------- Update ----------

def test_put_replaces_all_fields(client, admin):
    emp = create_employee(client, admin)
    body = employee_payload(phone=None, salary="80000")
    body.pop("phone")
    response = client.put(f"/employees/{emp['id']}", json=body, headers=admin)
    assert response.status_code == 200
    assert response.json()["phone"] is None  # PUT reset the field that was left out


def test_patch_updates_only_sent_fields(client, admin):
    emp = create_employee(client, admin)
    response = client.patch(f"/employees/{emp['id']}", json={"salary": "90000"}, headers=admin)
    assert response.status_code == 200
    assert Decimal(response.json()["salary"]) == Decimal("90000")
    assert response.json()["phone"] == "9876543210"  # unchanged


def test_patch_email_taken_by_other_employee(client, admin):
    create_employee(client, admin, email="first@example.com")
    second = create_employee(client, admin, email="second@example.com")
    response = client.patch(
        f"/employees/{second['id']}", json={"email": "first@example.com"}, headers=admin
    )
    assert response.status_code == 409


# ---------- Delete ----------

def test_delete_employee(client, admin):
    emp = create_employee(client, admin)
    assert client.delete(f"/employees/{emp['id']}", headers=admin).status_code == 204
    assert client.get(f"/employees/{emp['id']}", headers=admin).status_code == 404
    assert client.delete("/employees/999", headers=admin).status_code == 404


# ---------- Transfer ----------

def test_transfer_employee(client, admin):
    eng = create_department(client, admin, "Engineering")
    hr = create_department(client, admin, "HR")
    emp = create_employee(client, admin, dept_id=eng["id"])

    response = client.post(f"/employees/{emp['id']}/transfer", json={"to_dept_id": hr["id"]}, headers=admin)
    assert response.status_code == 200
    assert response.json()["dept_id"] == hr["id"]

    history = client.get(f"/employees/{emp['id']}/transfers", headers=admin).json()
    assert len(history) == 1
    assert history[0]["from_dept_id"] == eng["id"]
    assert history[0]["to_dept_id"] == hr["id"]


def test_transfer_to_same_department(client, admin):
    eng = create_department(client, admin, "Engineering")
    emp = create_employee(client, admin, dept_id=eng["id"])
    response = client.post(f"/employees/{emp['id']}/transfer", json={"to_dept_id": eng["id"]}, headers=admin)
    assert response.status_code == 400


def test_transfer_to_unknown_department(client, admin):
    emp = create_employee(client, admin)
    response = client.post(f"/employees/{emp['id']}/transfer", json={"to_dept_id": 999}, headers=admin)
    assert response.status_code == 404
    # Nothing was saved
    assert client.get(f"/employees/{emp['id']}/transfers", headers=admin).json() == []
