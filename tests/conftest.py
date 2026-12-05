import os

# Must be set BEFORE importing the app, so tests never touch your real database
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import models  # noqa: E402
from app.auth import create_access_token, hash_password  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

# One in-memory SQLite database shared by all connections during a test
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(db_session):
    """Creates a user with the given role and returns an Authorization header for it."""

    def _make(role: str = "admin") -> dict:
        user = models.User(
            email=f"{role}@example.com",
            hashed_password=hash_password("password123"),
            role=role,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}

    return _make


@pytest.fixture()
def admin(auth_headers):
    return auth_headers("admin")


def employee_payload(**overrides) -> dict:
    data = {
        "first_name": "Harshitha",
        "last_name": "J",
        "email": "harshitha@example.com",
        "phone": "9876543210",
        "salary": "75000.50",
        "hire_date": "2025-04-01",
    }
    data.update(overrides)
    return data
