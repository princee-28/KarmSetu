"""KPI calculation service independent of presentation layer."""
from __future__ import annotations

import pandas as pd


def calculate_kpis(
    employees: pd.DataFrame,
    promotions: pd.DataFrame | None = None,
    recruitment: pd.DataFrame | None = None,
) -> dict[str, float]:
    """Calculate documented workforce KPIs at the selected reporting grain."""
    required = {"employee_id", "employment_status", "salary", "tenure_years", "experience_years"}
    if missing := required - set(employees.columns):
        raise ValueError(f"Cannot calculate KPIs; missing fields: {sorted(missing)}")
    active = employees[employees["employment_status"].eq("Active")]
    total = len(employees)
    exited = total - len(active)
    promoted = promotions["employee_id"].nunique() if promotions is not None else 0
    hired = recruitment["employee_id"].notna().sum() if recruitment is not None else 0
    def value(series: pd.Series, statistic: str = "mean") -> float:
        result = getattr(series, statistic)()
        return round(float(result), 2) if pd.notna(result) else 0.0
    return {"headcount": len(active), "attrition_rate": round(exited / total * 100, 2) if total else 0.0, "retention_rate": round(len(active) / total * 100, 2) if total else 0.0, "average_salary": value(active.salary), "median_salary": value(active.salary, "median"), "salary_p25": round(float(active.salary.quantile(.25)), 2) if len(active) else 0.0, "salary_p75": round(float(active.salary.quantile(.75)), 2) if len(active) else 0.0, "promotion_rate": round(promoted / total * 100, 2) if total else 0.0, "hiring_rate": round(hired / total * 100, 2) if total else 0.0, "average_tenure": value(active.tenure_years), "average_experience": value(active.experience_years)}


def department_metrics(employees: pd.DataFrame) -> pd.DataFrame:
    """Return benchmarkable workforce KPIs by department."""
    metrics = employees.groupby("department", as_index=False).agg(
        headcount=("employee_id", "count"), active_headcount=("employment_status", lambda values: values.eq("Active").sum()), average_salary=("salary", "mean"), average_experience=("experience_years", "mean"), average_tenure=("tenure_years", "mean"),
    )
    metrics["attrition_rate"] = ((metrics.headcount - metrics.active_headcount) / metrics.headcount * 100).round(2)
    return metrics.sort_values("headcount", ascending=False)
