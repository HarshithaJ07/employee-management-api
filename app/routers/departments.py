
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.auth import get_current_user

from app.database import get_db
from app.models import Department
from app.schemas import DepartmentRead, DepartmentAdd, EmployeeRead


router = APIRouter(
    prefix="/departments",
    tags=["Departments"],
    dependencies=[Depends(get_current_user)],
)

@router.get("/", response_model=list[DepartmentRead])
def get_departments( db: Session = Depends(get_db)):
    department = db.scalars(select(Department)).all()
    return department

@router.post("/",response_model=DepartmentRead, status_code=201)
def add_employee(department: DepartmentAdd, db: Session = Depends(get_db)):
    new_department = Department(**department.model_dump())
    db.add(new_department)
    db.commit()
    db.refresh(new_department)
    return new_department

@router.get("/{department_id}/employees", response_model=list[EmployeeRead])
def get_department_employees(department_id: int, db: Session = Depends(get_db)):
    department = db.scalar(select(Department).where(Department.id == department_id))
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    return department.employees