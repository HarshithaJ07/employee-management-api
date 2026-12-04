
from sqlalchemy import Column, Date, ForeignKey, Numeric, String, Integer

from app.database import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key = True, index = True)
    name = Column(String(100), unique=True, nullable = False)
    lacation = Column(String(100), nullable = True)

class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    email = Column(String(100), unique=True, nullable=False, index=True)
    phone = Column(String(15), nullable=True)
    salary = Column(Numeric(10, 2), nullable=False)
    hire_date = Column(Date, nullable=False)
    status = Column(String(20), nullable=False, default="active")
    dept_id = Column(Integer, ForeignKey("departments.id"), nullable=True)