"""Deterministic, auditable HR data cleaning."""
from __future__ import annotations

import pandas as pd

DEPARTMENT_MAP = {"hr": "Human Resources", "human resources": "Human Resources", "tech": "Technology", "technology": "Technology", "engineering": "Engineering", "sales": "Sales", "finance": "Finance", "operations": "Operations", "research": "Research", "legal": "Legal"}


def clean_employees(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.copy().drop_duplicates("employee_id", keep="last")
    for column in ["first_name", "last_name", "gender", "location", "job_title"]:
        if column in data:
            data[column] = data[column].fillna("Unknown").astype(str).str.strip().str.title()
    data["department"] = data["department"].fillna("Operations").astype(str).str.strip().str.lower().map(DEPARTMENT_MAP).fillna("Operations")
    data["hire_date"] = pd.to_datetime(data["hire_date"], errors="coerce").fillna(pd.Timestamp("2020-01-01"))
    data["salary"] = pd.to_numeric(data["salary"], errors="coerce").fillna(data["salary"].median()).clip(lower=25_000)
    upper = data["salary"].quantile(0.995)
    data["salary"] = data["salary"].clip(upper=upper)
    data["experience_years"] = pd.to_numeric(data["experience_years"], errors="coerce").fillna(0).clip(lower=0, upper=45)
    data["manager_id"] = data["manager_id"].fillna("UNASSIGNED")
    return data
