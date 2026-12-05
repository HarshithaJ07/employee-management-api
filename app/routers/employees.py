from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.post("/", response_model=schemas.EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(employee: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    # 1. Check the database for an existing employee with this email
    existing = db.query(models.Employee).filter(models.Employee.email == employee.email).first()

    # 2. If one is found, stop and return a 409 error
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee with this email already exists",
        )

    # 3. Otherwise, create and save the new employee
    db_employee = models.Employee(**employee.model_dump())
    db.add(db_employee)
    db.commit()
    db.refresh(db_employee)
    return db_employee

@router.get("/", response_model=list[schemas.EmployeeOut])
def list_employees(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    employees = (
        db.query(models.Employee)
        .order_by(models.Employee.id)
        .offset(skip)
        .limit(limit)
        .all()
    )
    return employees

@router.get("/{employee_id}", response_model=schemas.EmployeeOut)
def get_employee_by_id(employee_id: int, db: Session = Depends(get_db)):
    employee = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(
            status_code=404,
            detail="User not Found"
        )
    return employee

@router.put("/{employee_id}", response_model=schemas.EmployeeOut)
def update_employee(
    employee_id: int,
    employee: schemas.EmployeeCreate,
    db: Session = Depends(get_db),
):
    # 1. Find the existing employee
    db_employee = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not db_employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )

    # 2. Make sure the new email isn't used by a DIFFERENT employee
    email_taken = (
        db.query(models.Employee)
        .filter(models.Employee.email == employee.email, models.Employee.id != employee_id)
        .first()
    )
    if email_taken:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee with this email already exists",
        )

    # 3. Replace every field with the new values
    for key, value in employee.model_dump().items():
        setattr(db_employee, key, value)

    # 4. Save and return
    db.commit()
    db.refresh(db_employee)
    return db_employee

