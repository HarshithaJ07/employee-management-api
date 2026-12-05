# Employee Management System API

A REST API for managing employees and departments, built with **FastAPI**, **SQLAlchemy** and **PostgreSQL**.
It includes JWT authentication with role-based access, search and filtering, aggregate reports,
transactional employee transfers, database migrations, automated tests and Docker support.

## Tech stack

| Area | Tools |
|---|---|
| API | FastAPI, Pydantic v2 |
| Database | PostgreSQL, SQLAlchemy ORM, Alembic migrations |
| Auth | JWT (PyJWT), bcrypt password hashing, OAuth2 password flow |
| Testing | pytest, FastAPI TestClient, in-memory SQLite |
| DevOps | Docker, docker-compose |

## Features

- **Employee and department CRUD** with POST, GET, PUT (full update), PATCH (partial update) and DELETE
- **Validation**: email format, positive salary, field lengths, allowed status values (422 on bad input)
- **Clear error handling**: 404 for missing records, 409 for duplicate emails/department names,
  400 for invalid requests, and no 500s from foreign-key violations
- **Search, filtering, sorting and pagination**: search by name/email, filter by department, status
  and salary range, sort by any whitelisted column, with total counts
- **Department statistics**: headcount, active headcount, and average/min/max salary per department
  using `LEFT JOIN`, `GROUP BY` and `COUNT(...) FILTER (WHERE ...)`
- **Employee transfers** run as a single transaction with row locking (`SELECT ... FOR UPDATE`)
  and rollback, and every transfer is recorded in a history table
- **Authentication and authorization**: JWT login, and three roles:
  - `employee`: read-only access
  - `hr`: can create and update employees and departments
  - `admin`: full access, including deletes
- **Alembic migrations** for schema changes
- **30 automated tests** covering CRUD, validation, auth, roles, stats and transfers

## Database schema

```
departments (id, name UNIQUE, location)
     1
     │
     * 
employees (id, first_name, last_name, email UNIQUE, phone, salary NUMERIC(10,2),
           hire_date, status, dept_id → departments.id)
     1
     │
     *
transfer_history (id, employee_id → employees.id, from_dept_id, to_dept_id, transferred_at)

users (id, email UNIQUE, hashed_password, role, created_at)
```

## API endpoints

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/auth/register` | Public | Register (role: employee) |
| POST | `/auth/login` | Public | Get a JWT access token |
| GET | `/auth/me` | Logged in | Current user |
| GET | `/departments/` | Logged in | List departments |
| GET | `/departments/stats` | Logged in | Per-department statistics |
| GET | `/departments/{id}` | Logged in | Get a department |
| GET | `/departments/{id}/employees` | Logged in | Employees in a department |
| POST | `/departments/` | Admin, HR | Create a department |
| PUT / PATCH | `/departments/{id}` | Admin, HR | Update a department |
| DELETE | `/departments/{id}` | Admin | Delete (blocked if it has employees) |
| GET | `/employees/` | Logged in | List with search, filters, sorting and pagination |
| GET | `/employees/{id}` | Logged in | Get an employee |
| POST | `/employees/` | Admin, HR | Create an employee |
| PUT / PATCH | `/employees/{id}` | Admin, HR | Update an employee |
| DELETE | `/employees/{id}` | Admin | Delete an employee |
| POST | `/employees/{id}/transfer` | Admin, HR | Transfer to another department |
| GET | `/employees/{id}/transfers` | Logged in | Transfer history |

Example list query:

```
GET /employees/?search=ra&dept_id=1&status=active&min_salary=50000&sort_by=salary&order=desc&skip=0&limit=10
```

## Run locally

```bash
git clone https://github.com/HarshithaJ07/employee-management-api.git
cd employee-management-api
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env              # then fill in DATABASE_URL and SECRET_KEY
createdb ems_db                   # or: psql postgres -c "CREATE DATABASE ems_db;"
alembic upgrade head              # create the tables

python -m app.create_admin admin@example.com StrongPass123 admin
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/docs**, click **Authorize**, and log in with the admin email and password.

## Run with Docker

```bash
docker compose up --build
docker compose exec api python -m app.create_admin admin@example.com StrongPass123 admin
```

The API runs at http://localhost:8000/docs.

## Run tests

```bash
pytest -v
```

The tests use an in-memory SQLite database, so they never touch your real data.

## Project structure

```
app/
├── main.py            # App setup and routers
├── database.py        # Engine, session and get_db dependency
├── config.py          # Settings from .env
├── models.py          # SQLAlchemy models
├── schemas.py         # Pydantic request/response schemas
├── auth.py            # Password hashing, JWT and role checks
├── create_admin.py    # CLI to create admin/HR users
└── routers/
    ├── auth.py
    ├── departments.py
    └── employees.py
alembic/               # Database migrations
tests/                 # pytest test suite
Dockerfile
docker-compose.yml
```
