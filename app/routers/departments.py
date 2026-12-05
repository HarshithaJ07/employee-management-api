from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import get_current_user, require_roles
from app.database import get_db

# Every department endpoint needs a logged-in user
router = APIRouter(
    prefix="/departments",
    tags=["Departments"],
    dependencies=[Depends(get_current_user)],
)

can_edit = Depends(require_roles("admin", "hr"))
admin_only = Depends(require_roles("admin"))


def get_department_or_404(department_id: int, db: Session) -> models.Department:
    department = db.query(models.Department).filter(models.Department.id == department_id).first()
    if not department:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found",
        )
    return department


def check_name_unique(name: str, db: Session, exclude_id: int | None = None):
    query = db.query(models.Department).filter(models.Department.name == name)
    if exclude_id is not None:
        query = query.filter(models.Department.id != exclude_id)
    if query.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Department with this name already exists",
        )


def commit_or_409(db: Session):
    """Safety net: if the database rejects the change (e.g. a race on a unique name), return 409."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Department with this name already exists",
        )


@router.post(
    "/",
    response_model=schemas.DepartmentOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[can_edit],
)
def create_department(department: schemas.DepartmentCreate, db: Session = Depends(get_db)):
    check_name_unique(department.name, db)
    db_department = models.Department(**department.model_dump())
    db.add(db_department)
    commit_or_409(db)
    db.refresh(db_department)
    return db_department


@router.get("/", response_model=list[schemas.DepartmentOut])
def list_departments(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.Department)
        .order_by(models.Department.id)
        .offset(skip)
        .limit(limit)
        .all()
    )


# NOTE: /stats must be declared BEFORE /{department_id},
# otherwise FastAPI tries to read "stats" as a department_id and returns 422.
@router.get("/stats", response_model=list[schemas.DepartmentStats])
def department_stats(db: Session = Depends(get_db)):
    rows = (
        db.query(
            models.Department.id.label("department_id"),
            models.Department.name.label("department_name"),
            func.count(models.Employee.id).label("total_employees"),
            func.count(models.Employee.id)
            .filter(models.Employee.status == "active")
            .label("active_employees"),
            func.round(func.avg(models.Employee.salary), 2).label("avg_salary"),
            func.min(models.Employee.salary).label("min_salary"),
            func.max(models.Employee.salary).label("max_salary"),
        )
        # LEFT JOIN so departments with no employees still appear (with 0)
        .outerjoin(models.Employee, models.Employee.dept_id == models.Department.id)
        .group_by(models.Department.id, models.Department.name)
        .order_by(models.Department.id)
        .all()
    )
    return [schemas.DepartmentStats.model_validate(dict(row._mapping)) for row in rows]


@router.get("/{department_id}", response_model=schemas.DepartmentOut)
def get_department(department_id: int, db: Session = Depends(get_db)):
    return get_department_or_404(department_id, db)


@router.get("/{department_id}/employees", response_model=list[schemas.EmployeeOut])
def get_department_employees(department_id: int, db: Session = Depends(get_db)):
    department = get_department_or_404(department_id, db)
    return department.employees


@router.put("/{department_id}", response_model=schemas.DepartmentOut, dependencies=[can_edit])
def update_department(
    department_id: int,
    department: schemas.DepartmentCreate,
    db: Session = Depends(get_db),
):
    db_department = get_department_or_404(department_id, db)
    check_name_unique(department.name, db, exclude_id=department_id)
    for key, value in department.model_dump().items():
        setattr(db_department, key, value)
    commit_or_409(db)
    db.refresh(db_department)
    return db_department


@router.patch("/{department_id}", response_model=schemas.DepartmentOut, dependencies=[can_edit])
def partial_update_department(
    department_id: int,
    department: schemas.DepartmentUpdate,
    db: Session = Depends(get_db),
):
    db_department = get_department_or_404(department_id, db)
    update_data = department.model_dump(exclude_unset=True)
    if update_data.get("name") is None:
        update_data.pop("name", None)  # name is required in the DB, ignore an explicit null
    if "name" in update_data:
        check_name_unique(update_data["name"], db, exclude_id=department_id)
    for key, value in update_data.items():
        setattr(db_department, key, value)
    commit_or_409(db)
    db.refresh(db_department)
    return db_department


@router.delete(
    "/{department_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[admin_only],
)
def delete_department(department_id: int, db: Session = Depends(get_db)):
    db_department = get_department_or_404(department_id, db)

    has_employees = (
        db.query(models.Employee).filter(models.Employee.dept_id == department_id).first()
    )
    if has_employees:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a department that still has employees",
        )

    db.delete(db_department)
    db.commit()
