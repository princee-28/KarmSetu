"""Generate realistic, deterministic synthetic HR data and initialize SQLite."""
from __future__ import annotations

import random
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import SETTINGS  # noqa: E402

RNG = np.random.default_rng(42)
random.seed(42)
DEPARTMENTS = ["Engineering", "Sales", "Finance", "Human Resources", "Operations", "Research", "Legal", "Technology"]
LOCATIONS = ["New York", "London", "Bengaluru", "Singapore", "Hyderabad"]
TITLES = {"Engineering": ["Software Engineer", "Data Engineer", "Engineering Manager"], "Sales": ["Account Executive", "Sales Manager", "Sales Analyst"], "Finance": ["Financial Analyst", "Finance Manager", "Controller"], "Human Resources": ["HR Analyst", "HR Business Partner", "HR Manager"], "Operations": ["Operations Analyst", "Operations Manager", "Program Manager"], "Research": ["Quantitative Researcher", "Research Analyst", "Research Manager"], "Legal": ["Legal Counsel", "Paralegal", "Legal Manager"], "Technology": ["Cloud Engineer", "Product Manager", "Technology Manager"]}


def generate_data(n: int = 15_500) -> dict[str, pd.DataFrame]:
    ids = [f"E{i:06d}" for i in range(1, n + 1)]
    dept = RNG.choice(DEPARTMENTS, n, p=[.24, .16, .11, .08, .14, .10, .05, .12])
    dates = pd.Timestamp("2015-01-01") + pd.to_timedelta(RNG.integers(0, 4018, n), unit="D")
    salary_base = {"Engineering": 125000, "Sales": 105000, "Finance": 112000, "Human Resources": 85000, "Operations": 92000, "Research": 135000, "Legal": 125000, "Technology": 118000}
    managers = {d: f"M{index:03d}" for index, d in enumerate(DEPARTMENTS, 1)}
    employees = pd.DataFrame({
        "employee_id": ids, "first_name": [f"Employee{i}" for i in range(1, n + 1)], "last_name": [f"Northstar{i}" for i in range(1, n + 1)],
        "gender": RNG.choice(["Female", "Male", "Non-Binary"], n, p=[.46, .49, .05]), "department": dept,
        "manager_id": [managers[d] for d in dept], "job_title": [RNG.choice(TITLES[d]) for d in dept], "location": RNG.choice(LOCATIONS, n),
        "hire_date": dates.date.astype(str), "salary": [max(35000, RNG.normal(salary_base[d], 22000)) for d in dept],
        "experience_years": np.round(RNG.gamma(2.3, 3.0, n), 1), "employment_status": RNG.choice(["Active", "Active", "Active", "Active", "Exited"], n),
    })
    employees["tenure_years"] = np.round((pd.Timestamp("2025-12-31") - pd.to_datetime(employees.hire_date)).dt.days / 365.25, 2)
    recruits = pd.DataFrame({"candidate_id": [f"C{i:06d}" for i in range(1, n + 3001)], "employee_id": ids + [None] * 3000,
        "requisition_date": (dates.min() + pd.to_timedelta(RNG.integers(0, 4018, n + 3000), unit="D")).date.astype(str),
        "application_date": (dates.min() + pd.to_timedelta(RNG.integers(0, 4018, n + 3000), unit="D")).date.astype(str),
        "hire_date": list(employees.hire_date) + [None] * 3000, "source": RNG.choice(["Referral", "LinkedIn", "Campus", "Agency", "Careers Site"], n + 3000),
        "stage": RNG.choice(["Applied", "Screen", "Interview", "Offer", "Hired", "Rejected"], n + 3000, p=[.1,.15,.2,.1,.3,.15]), "department": RNG.choice(DEPARTMENTS, n + 3000), "recruiter": RNG.choice(["Asha", "Liam", "Noah", "Priya", "Maya"], n + 3000)})
    attendance = pd.DataFrame({"employee_id": ids, "attendance_month": "2025-12-01", "attendance_rate": np.round(RNG.uniform(.78, 1, n), 3), "absence_days": np.round(RNG.gamma(1.4, 1.4, n), 1)})
    payroll = pd.DataFrame({"employee_id": ids, "pay_month": "2025-12-01", "base_salary": employees.salary, "bonus": np.round(employees.salary * RNG.uniform(0, .25, n), 2)})
    payroll["total_compensation"] = payroll.base_salary + payroll.bonus
    performance = pd.DataFrame({"employee_id": ids, "review_date": "2025-12-31", "rating": np.round(RNG.normal(3.4, .7, n).clip(1, 5), 1), "potential_rating": np.round(RNG.normal(3.3, .7, n).clip(1, 5), 1)})
    promotions = employees.sample(frac=.15, random_state=42)[["employee_id", "job_title"]].rename(columns={"job_title":"old_title"})
    promotions["promotion_date"] = "2025-07-01"; promotions["new_title"] = "Senior " + promotions.old_title
    exits = employees[employees.employment_status.eq("Exited")].copy(); exits = exits[["employee_id"]]; exits["resignation_date"] = "2025-10-01"; exits["reason"] = RNG.choice(["Career growth", "Compensation", "Manager", "Relocation"], len(exits)); exits["regrettable"] = RNG.integers(0, 2, len(exits))
    return {"employees": employees, "recruitment": recruits, "attendance": attendance, "payroll": payroll, "performance": performance, "promotions": promotions, "resignations": exits}


def seed_database(n: int = 15_500) -> None:
    data = generate_data(n)
    SETTINGS.data_dir.mkdir(exist_ok=True)
    data["employees"].to_csv(SETTINGS.data_dir / "sample_hr_data.csv", index=False)
    data["recruitment"].to_csv(SETTINGS.data_dir / "recruitment_data.csv", index=False)
    data["payroll"].to_csv(SETTINGS.data_dir / "payroll.csv", index=False)
    data["attendance"].to_csv(SETTINGS.data_dir / "attendance.csv", index=False)
    db = ROOT / "database" / "hr.db"
    with sqlite3.connect(db) as conn:
        conn.executescript((ROOT / "database" / "schema.sql").read_text())
        for table in ["resignations", "promotions", "performance", "payroll", "attendance", "recruitment", "employees", "managers", "departments"]: conn.execute(f"DELETE FROM {table}")
        departments = pd.DataFrame({"department_id": range(1, 9), "department_name": DEPARTMENTS, "cost_center": [f"CC-{i:03d}" for i in range(1,9)], "location": LOCATIONS[:3] + LOCATIONS[:5]})
        departments.to_sql("departments", conn, if_exists="append", index=False)
        managers = pd.DataFrame({"manager_id": [f"M{i:03d}" for i in range(1,9)], "manager_name": [f"Director {d}" for d in DEPARTMENTS], "department_id": range(1,9)})
        managers.to_sql("managers", conn, if_exists="append", index=False)
        dept_ids = {d:i for i,d in enumerate(DEPARTMENTS,1)}
        employee_db = data["employees"].assign(department_id=lambda x: x.department.map(dept_ids)).drop(columns="department")
        employee_db.to_sql("employees", conn, if_exists="append", index=False)
        for name in ["recruitment", "attendance", "payroll", "performance", "promotions", "resignations"]:
            frame = data[name].copy()
            if "department" in frame: frame["department_id"] = frame.department.map(dept_ids); frame = frame.drop(columns="department")
            frame.to_sql(name, conn, if_exists="append", index=False)
    print(f"Seeded {db} with {n:,} employees")


if __name__ == "__main__": seed_database()
