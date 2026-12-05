from datetime import date
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


class EmployeeCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    email: EmailStr
    phone: str | None = Field(None, max_length=15)
    salary: Decimal = Field(..., gt=0)
    hire_date: date
    status: str = "active"
    dept_id: int | None = None

class EmployeeOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None
    salary: Decimal
    hire_date: date
    status: str
    dept_id: int | None

    model_config = {"from_attributes": True}

