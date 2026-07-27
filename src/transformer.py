"""Business-ready derived fields."""
from __future__ import annotations

import pandas as pd


def enrich_employees(frame: pd.DataFrame, as_of: str = "2025-12-31") -> pd.DataFrame:
    data = frame.copy()
    cutoff = pd.Timestamp(as_of)
    data["hire_date"] = pd.to_datetime(data["hire_date"])
    data["tenure_years"] = ((cutoff - data["hire_date"]).dt.days / 365.25).round(2)
    data["hire_month"] = data["hire_date"].dt.to_period("M").astype(str)
    data["salary_band"] = pd.cut(data["salary"], [0, 60_000, 90_000, 130_000, float("inf")], labels=["Entry", "Professional", "Senior", "Leadership"])
    return data
