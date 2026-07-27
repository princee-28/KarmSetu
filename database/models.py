"""SQLAlchemy ORM metadata for optional application integrations."""
from __future__ import annotations

from sqlalchemy import Column, Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class Employee(Base):
    __tablename__ = "employees"
    employee_id = Column(String, primary_key=True)
    first_name = Column(String)
    last_name = Column(String)
    department_id = Column(Integer, ForeignKey("departments.department_id"))
    manager_id = Column(String, ForeignKey("managers.manager_id"))
    hire_date = Column(Date)
    salary = Column(Float)
    employment_status = Column(String)


class Department(Base):
    __tablename__ = "departments"
    department_id = Column(Integer, primary_key=True)
    department_name = Column(String, unique=True, nullable=False)
