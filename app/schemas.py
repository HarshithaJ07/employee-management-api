from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

EmployeeStatus = Literal["active", "inactive"]
Role = Literal["admin", "hr", "employee"]


# ---------- Employees ----------

class EmployeeCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    email: EmailStr
    phone: str | None = Field(None, max_length=15)
    salary: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)
    hire_date: date
    status: EmployeeStatus = "active"
    dept_id: int | None = None


class EmployeeUpdate(BaseModel):
    first_name: str | None = Field(None, min_length=1, max_length=50)
    last_name: str | None = Field(None, min_length=1, max_length=50)
    email: EmailStr | None = None
    phone: str | None = Field(None, max_length=15)
    salary: Decimal | None = Field(None, gt=0, max_digits=10, decimal_places=2)
    hire_date: date | None = None
    status: EmployeeStatus | None = None
    dept_id: int | None = None


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None
    salary: Decimal
    hire_date: date
    status: str
    dept_id: int | None


class EmployeeList(BaseModel):
    total: int
    skip: int
    limit: int
    items: list[EmployeeOut]


# ---------- Departments ----------

class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    location: str | None = Field(None, max_length=100)


class DepartmentUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    location: str | None = Field(None, max_length=100)


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    location: str | None


class DepartmentStats(BaseModel):
    department_id: int
    department_name: str
    total_employees: int
    active_employees: int
    avg_salary: Decimal | None
    min_salary: Decimal | None
    max_salary: Decimal | None


# ---------- Transfers ----------

class TransferRequest(BaseModel):
    to_dept_id: int


class TransferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    from_dept_id: int | None
    to_dept_id: int | None
    transferred_at: datetime


# ---------- Auth ----------

class UserCreate(BaseModel):
    email: EmailStr
    # bcrypt only uses the first 72 bytes of a password
    password: str = Field(..., min_length=8, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
