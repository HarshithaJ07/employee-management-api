from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.auth import get_current_user, require_admin

from app.database import get_db
from app.models import Department, Employee
from app.schemas import EmployeeAdd, EmployeeRead, EmployeeUpdate

router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
    dependencies=[Depends(get_current_user)],
)


# ---------- Helpers ----------

def get_employee_or_404(employee_id: int, db: Session):
    employee = db.scalar(select(Employee).where(Employee.id == employee_id))
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


def department_or_null(department_id: int | None, db: Session):
    if department_id is None:
        return
    department = db.scalar(select(Department).where(Department.id == department_id))
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")


# ---------- Endpoints ----------

@router.get("/", response_model=list[EmployeeRead])
def get_employees(page: int = 1, limit: int = 10, department_id: int | None = None, db: Session = Depends(get_db)):
    offset = (page - 1) * limit
    stmt = select(Employee)
    if department_id:
        stmt = stmt.where(Employee.department_id == department_id)
    stmt = stmt.order_by(Employee.id).offset(offset).limit(limit)
    return db.scalars(stmt).all()


@router.get("/{employee_id}", response_model=EmployeeRead)
def get_employee_by_id(employee_id: int, db: Session = Depends(get_db)):
    return get_employee_or_404(employee_id, db)


@router.post("/", response_model=EmployeeRead, status_code=201)
def add_employee(employee: EmployeeAdd, db: Session = Depends(get_db)):
    department_or_null(employee.department_id, db)
    new_employee = Employee(**employee.model_dump())
    db.add(new_employee)
    db.commit()
    db.refresh(new_employee)
    return new_employee


@router.put("/{id}", response_model=EmployeeRead)
def update_employee(id: int, employee_data: EmployeeAdd, db: Session = Depends(get_db)):
    employee = get_employee_or_404(id, db)
    department_or_null(employee_data.department_id, db)

    employee.name = employee_data.name
    employee.department_id = employee_data.department_id
    employee.salary = employee_data.salary

    db.commit()
    db.refresh(employee)
    return employee


@router.patch("/{id}", response_model=EmployeeRead)
def partial_update_employee(id: int, employee_data: EmployeeUpdate, db: Session = Depends(get_db)):
    employee = get_employee_or_404(id, db)
    department_or_null(employee_data.department_id, db)

    update_data = employee_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(employee, key, value)

    db.commit()
    db.refresh(employee)
    return employee


@router.delete("/{id}", dependencies=[Depends(require_admin)])
def delete_employee(id: int, db: Session = Depends(get_db)):
    employee = get_employee_or_404(id, db)
    db.delete(employee)
    db.commit()
    return {"message": "Employee record deleted"}