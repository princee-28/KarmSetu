"""Data quality controls for employee master data."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Iterable

import pandas as pd

VALID_DEPARTMENTS = {"Engineering", "Sales", "Finance", "Human Resources", "Operations", "Research", "Legal", "Technology"}


@dataclass
class ValidationReport:
    rows: int
    missing_values: int
    duplicate_employee_ids: int
    invalid_salary: int
    invalid_dates: int
    invalid_departments: int
    negative_experience: int
    missing_manager: int

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame([asdict(self)]).T.rename(columns={0: "count"})


def validate_employees(frame: pd.DataFrame, departments: Iterable[str] = VALID_DEPARTMENTS) -> ValidationReport:
    dept_set = set(departments)
    date_values = pd.to_datetime(frame.get("hire_date"), errors="coerce")
    return ValidationReport(
        rows=len(frame),
        missing_values=int(frame.isna().sum().sum()),
        duplicate_employee_ids=int(frame.duplicated("employee_id").sum()),
        invalid_salary=int((pd.to_numeric(frame.get("salary"), errors="coerce") <= 0).sum()),
        invalid_dates=int(date_values.isna().sum()),
        invalid_departments=int((~frame.get("department", pd.Series(dtype=str)).isin(dept_set)).sum()),
        negative_experience=int((pd.to_numeric(frame.get("experience_years"), errors="coerce") < 0).sum()),
        missing_manager=int(frame.get("manager_id", pd.Series(dtype=str)).isna().sum()),
    )
