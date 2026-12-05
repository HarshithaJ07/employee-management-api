from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import auth, departments, employees

# Tables are created and updated by Alembic migrations (alembic upgrade head),
# not by Base.metadata.create_all().

app = FastAPI(
    title="Employee Management System API",
    version="1.0.0",
    description="REST API for managing employees and departments, built with FastAPI, "
    "SQLAlchemy and PostgreSQL. Log in via /auth/login and use the Authorize button.",
)

app.include_router(auth.router)
app.include_router(departments.router)
app.include_router(employees.router)


@app.get("/", tags=["Health"])
def root():
    return {"message": "Employee Management System API is running"}


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}
