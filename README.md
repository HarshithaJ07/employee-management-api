# Employee Management API

A REST API for managing employees and departments, built with FastAPI and PostgreSQL.

**Live demo:** https://employee-management-practice.onrender.com/docs
(Free hosting: the first load can take ~50 seconds while it wakes up.)

## Try it
1. POST /auth/register with any email and a password (8+ characters)
2. Click **Authorize** and log in with the same email and password
3. Create a department, then employees, and try the filters

## Features
- CRUD for employees and departments (one-to-many relationship)
- Pagination and filtering by department
- JWT authentication, bcrypt password hashing, admin-only deletes
- Alembic migrations
- Request-logging middleware
- 23 Pytest tests (in-memory SQLite)
- Docker Compose setup; deployed on Render + Neon PostgreSQL

## Tech stack
Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, PostgreSQL, Alembic, PyJWT, Pytest, Docker

## Run locally
(the commands you use: create the venv, pip install, .env, alembic upgrade head, uvicorn)

## Run tests
pytest