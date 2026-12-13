from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from typing import Literal

class EmployeeAdd(BaseModel):
    name: str = Field(min_length=4,max_length=100)
    department_id: int | None = None
    salary: int | None = Field(None)
    email: EmailStr | None = None

    @field_validator("name")
    @classmethod
    def name_not_null(cls,value):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name cannot be empty")
        return cleaned
    model_config = ConfigDict(from_attributes=True)

class EmployeeRead(BaseModel):
    id: int
    name: str
    department_id: int | None = None
    salary: int | None
    email: EmailStr | None = None

class EmployeeUpdate(BaseModel):
    name: str | None = Field(None, min_length=4, max_length=100)
    department_id: int | None = None
    salary: int|None
    email: EmailStr | None = None

class DepartmentAdd(BaseModel):
    name: str = Field(min_length=1, max_length=50)

class DepartmentRead(BaseModel):
    id: int
    name: str

class UserCreate(BaseModel):
    email: EmailStr
    password: str =  Field(min_length = 10)

class UserRead(BaseModel):
    id: int
    email: EmailStr
    role: str

model_config = ConfigDict(from_attributes=True)