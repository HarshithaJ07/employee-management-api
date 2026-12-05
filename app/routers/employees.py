from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import get_current_user, require_roles
from app.database import get_db

# Every employee endpoint needs a logged-in user
router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
    dependencies=[Depends(get_current_user)],
)

can_edit = Depends(require_roles("admin", "hr"))
admin_only = Depends(require_roles("admin"))

# Whitelist of columns the client may sort by (never pass user input straight to getattr)
SORT_COLUMNS = {
    "id": models.Employee.id,
    "first_name": models.Employee.first_name,
    "last_name": models.Employee.last_name,
    "salary": models.Employee.salary,
    "hire_date": models.Employee.hire_date,
}

# Columns that are NOT NULL in the database, so PATCH must not set them to null
REQUIRED_FIELDS = {"first_name", "last_name", "email", "salary", "hire_date", "status"}


# ---------- Helpers ----------

def get_employee_or_404(employee_id: int, db: Session) -> models.Employee:
    employee = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )
    return employee


def check_email_unique(email: str, db: Session, exclude_id: int | None = None):
    query = db.query(models.Employee).filter(models.Employee.email == email)
    if exclude_id is not None:
        query = query.filter(models.Employee.id != exclude_id)
    if query.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee with this email already exists",
        )


def ensure_department_exists(dept_id: int | None, db: Session):
    """Fixes the earlier 500 error: an unknown dept_id now returns a clear 404."""
    if dept_id is None:
        return
    exists = db.query(models.Department).filter(models.Department.id == dept_id).first()
    if not exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Department {dept_id} not found",
        )


def commit_or_409(db: Session):
    """Safety net: if the database still rejects the change, roll back and return 409, not 500."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not save employee because of conflicting data",
        )


# ---------- CRUD ----------

@router.post(
    "/",
    response_model=schemas.EmployeeOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[can_edit],
)
def create_employee(employee: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    check_email_unique(employee.email, db)
    ensure_department_exists(employee.dept_id, db)

    db_employee = models.Employee(**employee.model_dump())
    db.add(db_employee)
    commit_or_409(db)
    db.refresh(db_employee)
    return db_employee


@router.get("/", response_model=schemas.EmployeeList)
def list_employees(
    search: str | None = Query(None, min_length=1, max_length=100, description="Name or email contains"),
    dept_id: int | None = Query(None),
    employee_status: schemas.EmployeeStatus | None = Query(None, alias="status"),
    min_salary: Decimal | None = Query(None, ge=0),
    max_salary: Decimal | None = Query(None, ge=0),
    sort_by: Literal["id", "first_name", "last_name", "salary", "hire_date"] = "id",
    order: Literal["asc", "desc"] = "asc",
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    if min_salary is not None and max_salary is not None and min_salary > max_salary:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="min_salary cannot be greater than max_salary",
        )

    # 1. Build the query step by step, only adding the filters that were sent
    query = db.query(models.Employee)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                models.Employee.first_name.ilike(pattern),
                models.Employee.last_name.ilike(pattern),
                models.Employee.email.ilike(pattern),
            )
        )
    if dept_id is not None:
        query = query.filter(models.Employee.dept_id == dept_id)
    if employee_status is not None:
        query = query.filter(models.Employee.status == employee_status)
    if min_salary is not None:
        query = query.filter(models.Employee.salary >= min_salary)
    if max_salary is not None:
        query = query.filter(models.Employee.salary <= max_salary)

    # 2. Count the FILTERED rows before paginating
    total = query.count()

    # 3. Sort (id as a tie-breaker keeps pages stable), then paginate
    sort_column = SORT_COLUMNS[sort_by]
    ordering = sort_column.desc() if order == "desc" else sort_column.asc()
    items = query.order_by(ordering, models.Employee.id).offset(skip).limit(limit).all()

    return {"total": total, "skip": skip, "limit": limit, "items": items}


@router.get("/{employee_id}", response_model=schemas.EmployeeOut)
def get_employee_by_id(employee_id: int, db: Session = Depends(get_db)):
    return get_employee_or_404(employee_id, db)


@router.put("/{employee_id}", response_model=schemas.EmployeeOut, dependencies=[can_edit])
def update_employee(
    employee_id: int,
    employee: schemas.EmployeeCreate,
    db: Session = Depends(get_db),
):
    db_employee = get_employee_or_404(employee_id, db)
    check_email_unique(employee.email, db, exclude_id=employee_id)
    ensure_department_exists(employee.dept_id, db)

    for key, value in employee.model_dump().items():
        setattr(db_employee, key, value)

    commit_or_409(db)
    db.refresh(db_employee)
    return db_employee


@router.patch("/{employee_id}", response_model=schemas.EmployeeOut, dependencies=[can_edit])
def partial_update_employee(
    employee_id: int,
    employee: schemas.EmployeeUpdate,
    db: Session = Depends(get_db),
):
    db_employee = get_employee_or_404(employee_id, db)
    update_data = employee.model_dump(exclude_unset=True)

    # Ignore explicit nulls for required columns (e.g. {"first_name": null})
    for field in REQUIRED_FIELDS:
        if field in update_data and update_data[field] is None:
            update_data.pop(field)

    if "email" in update_data:
        check_email_unique(update_data["email"], db, exclude_id=employee_id)
    if "dept_id" in update_data:
        ensure_department_exists(update_data["dept_id"], db)

    for key, value in update_data.items():
        setattr(db_employee, key, value)

    commit_or_409(db)
    db.refresh(db_employee)
    return db_employee


@router.delete(
    "/{employee_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[admin_only],
)
def delete_employee(employee_id: int, db: Session = Depends(get_db)):
    db_employee = get_employee_or_404(employee_id, db)
    db.delete(db_employee)
    db.commit()


# ---------- Transfers (transaction + rollback) ----------

@router.post(
    "/{employee_id}/transfer",
    response_model=schemas.EmployeeOut,
    dependencies=[can_edit],
)
def transfer_employee(
    employee_id: int,
    transfer: schemas.TransferRequest,
    db: Session = Depends(get_db),
):
    # Lock the employee row (SELECT ... FOR UPDATE) so two transfers can't run at the same time
    employee = (
        db.query(models.Employee)
        .filter(models.Employee.id == employee_id)
        .with_for_update()
        .first()
    )
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )
    if employee.dept_id == transfer.to_dept_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Employee is already in this department",
        )
    ensure_department_exists(transfer.to_dept_id, db)

    # Both changes are saved together or not at all
    try:
        db.add(
            models.TransferHistory(
                employee_id=employee.id,
                from_dept_id=employee.dept_id,
                to_dept_id=transfer.to_dept_id,
            )
        )
        employee.dept_id = transfer.to_dept_id
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Transfer failed. No changes were saved.",
        )

    db.refresh(employee)
    return employee


@router.get("/{employee_id}/transfers", response_model=list[schemas.TransferOut])
def get_transfer_history(employee_id: int, db: Session = Depends(get_db)):
    employee = get_employee_or_404(employee_id, db)
    return employee.transfers
