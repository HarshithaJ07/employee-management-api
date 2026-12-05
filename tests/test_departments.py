from decimal import Decimal

from tests.conftest import employee_payload


def create_department(client, headers, name="Engineering", location="Bengaluru"):
    response = client.post("/departments/", json={"name": name, "location": location}, headers=headers)
    assert response.status_code == 201
    return response.json()


def test_create_and_get_department(client, admin):
    dept = create_department(client, admin)
    response = client.get(f"/departments/{dept['id']}", headers=admin)
    assert response.status_code == 200
    assert response.json()["name"] == "Engineering"


def test_duplicate_department_name(client, admin):
    create_department(client, admin)
    response = client.post("/departments/", json={"name": "Engineering"}, headers=admin)
    assert response.status_code == 409


def test_department_not_found(client, admin):
    assert client.get("/departments/999", headers=admin).status_code == 404


def test_patch_department_only_changes_sent_fields(client, admin):
    dept = create_department(client, admin)
    response = client.patch(f"/departments/{dept['id']}", json={"location": "Pune"}, headers=admin)
    assert response.status_code == 200
    assert response.json() == {"id": dept["id"], "name": "Engineering", "location": "Pune"}


def test_delete_department_with_employees_is_blocked(client, admin):
    dept = create_department(client, admin)
    client.post("/employees/", json=employee_payload(dept_id=dept["id"]), headers=admin)

    response = client.delete(f"/departments/{dept['id']}", headers=admin)
    assert response.status_code == 409


def test_delete_empty_department(client, admin):
    dept = create_department(client, admin)
    assert client.delete(f"/departments/{dept['id']}", headers=admin).status_code == 204
    assert client.get(f"/departments/{dept['id']}", headers=admin).status_code == 404


def test_department_employees(client, admin):
    eng = create_department(client, admin, "Engineering")
    hr = create_department(client, admin, "HR")
    client.post("/employees/", json=employee_payload(dept_id=eng["id"]), headers=admin)

    eng_employees = client.get(f"/departments/{eng['id']}/employees", headers=admin).json()
    hr_employees = client.get(f"/departments/{hr['id']}/employees", headers=admin).json()
    assert len(eng_employees) == 1
    assert hr_employees == []


def test_department_stats(client, admin):
    eng = create_department(client, admin, "Engineering")
    create_department(client, admin, "HR")
    client.post(
        "/employees/",
        json=employee_payload(email="a@example.com", salary="50000", dept_id=eng["id"]),
        headers=admin,
    )
    client.post(
        "/employees/",
        json=employee_payload(
            email="b@example.com", salary="70000", status="inactive", dept_id=eng["id"]
        ),
        headers=admin,
    )

    response = client.get("/departments/stats", headers=admin)
    assert response.status_code == 200
    stats = {row["department_name"]: row for row in response.json()}

    assert stats["Engineering"]["total_employees"] == 2
    assert stats["Engineering"]["active_employees"] == 1
    assert Decimal(str(stats["Engineering"]["avg_salary"])) == Decimal("60000")
    assert Decimal(str(stats["Engineering"]["min_salary"])) == Decimal("50000")
    assert Decimal(str(stats["Engineering"]["max_salary"])) == Decimal("70000")

    # Department with no employees still appears, thanks to the LEFT JOIN
    assert stats["HR"]["total_employees"] == 0
    assert stats["HR"]["avg_salary"] is None
