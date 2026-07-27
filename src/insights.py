"""Rule-based executive narrative and recommendations."""
from __future__ import annotations
import pandas as pd


def generate_insights(employees: pd.DataFrame) -> tuple[list[str], list[str]]:
    active = employees.query("employment_status == 'Active'")
    department = active.groupby("department").agg(headcount=("employee_id","count"), salary=("salary","mean"))
    company_salary = active.salary.mean()
    highest_salary = department.salary.idxmax(); largest = department.headcount.idxmax()
    exited = employees[employees.employment_status.eq("Exited")].groupby("department").size()
    risk_department = exited.idxmax() if not exited.empty else largest
    insights = [f"{largest} is the largest workforce segment with {department.loc[largest, 'headcount']:,} active employees.", f"{highest_salary} salaries are {(department.loc[highest_salary, 'salary']/company_salary-1)*100:.1f}% above the company average.", f"{risk_department} records the highest volume of exits and warrants focused retention monitoring."]
    recommendations = [f"Prioritize succession and capacity planning for {largest}.", f"Benchmark {highest_salary} compensation against the external market before the next hiring cycle.", f"Run stay interviews and manager-level attrition reviews in {risk_department}."]
    return insights, recommendations
