from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db, engine, Base
from app import models
from app.routers import employees

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Employee Management System API", version="1.0.0")
app.include_router(employees.router)


@app.get("/")
def root():
    return {"message": "Employee Management System API is running"}


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}