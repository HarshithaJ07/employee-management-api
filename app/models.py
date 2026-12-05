from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    location = Column(String(100), nullable=True)

    employees = relationship("Employee", back_populates="department")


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
    dept_id = Column(Integer, ForeignKey("departments.id"), nullable=True, index=True)

    department = relationship("Department", back_populates="employees")
    transfers = relationship(
        "TransferHistory",
        back_populates="employee",
        cascade="all, delete-orphan",
        order_by="TransferHistory.id",
    )


class TransferHistory(Base):
    __tablename__ = "transfer_history"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(
        Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_dept_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    to_dept_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    transferred_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    employee = relationship("Employee", back_populates="transfers")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="employee")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
