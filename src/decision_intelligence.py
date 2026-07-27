"""Rule-based executive decision intelligence for workforce actions."""
from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from config import SETTINGS
from src.utils import ensure_parent


@dataclass(frozen=True)
class DecisionInsight:
    rule_id: str
    category: str
    severity: str
    finding: str
    recommendation: str
    metric_value: float


def _severity(value: float, critical: float, warning: float, high_is_bad: bool = True) -> str:
    if high_is_bad:
        return "Critical" if value >= critical else "Warning" if value >= warning else "Healthy"
    return "Critical" if value <= critical else "Warning" if value <= warning else "Healthy"


def _database_metrics(database_path: Path) -> dict[str, pd.DataFrame]:
    empty = {"promotions": pd.DataFrame(), "performance": pd.DataFrame(), "attendance": pd.DataFrame(), "recruitment": pd.DataFrame()}
    if not database_path.exists():
        return empty
    try:
        with sqlite3.connect(database_path) as connection:
            return {"promotions": pd.read_sql_query("SELECT e.department_id, p.employee_id FROM promotions p JOIN employees e ON e.employee_id=p.employee_id", connection), "performance": pd.read_sql_query("SELECT e.department_id, p.rating FROM performance p JOIN employees e ON e.employee_id=p.employee_id", connection), "attendance": pd.read_sql_query("SELECT e.department_id, a.attendance_rate, a.absence_days FROM attendance a JOIN employees e ON e.employee_id=a.employee_id", connection), "recruitment": pd.read_sql_query("SELECT source, stage, department_id FROM recruitment", connection)}
    except (sqlite3.Error, pd.errors.DatabaseError):
        return empty


def evaluate_decisions(employees: pd.DataFrame, database_path: Path | None = None) -> pd.DataFrame:
    """Evaluate 25 workforce rules and return decision-ready recommendations."""
    required = {"employee_id", "department", "salary", "employment_status", "gender", "tenure_years", "experience_years", "manager_id", "hire_date"}
    missing = required - set(employees.columns)
    if missing:
        raise ValueError(f"Employee data missing decision fields: {sorted(missing)}")
    database_path = database_path or SETTINGS.data_dir.parent / "database" / "hr.db"
    extra = _database_metrics(database_path)
    total = len(employees); active = employees[employees.employment_status.eq("Active")]
    dept = employees.groupby("department").agg(total=("employee_id", "size"), active=("employment_status", lambda x: x.eq("Active").sum()), salary=("salary", "mean"), tenure=("tenure_years", "mean"), experience=("experience_years", "mean"))
    dept["attrition"] = (1 - dept.active / dept.total) * 100
    highest_attrition = dept.attrition.idxmax(); lowest_attrition = dept.attrition.idxmin(); highest_salary = dept.salary.idxmax(); lowest_tenure = dept.tenure.idxmin(); highest_tenure = dept.tenure.idxmax()
    company_attrition = (1 - len(active) / total) * 100 if total else 0
    salary_mean = float(employees.salary.mean()); salary_gap = (employees.groupby("gender").salary.mean().max() / employees.groupby("gender").salary.mean().min() - 1) * 100 if employees.gender.nunique() > 1 else 0
    managers = employees.groupby("manager_id").size(); max_span = float(managers.max()) if len(managers) else 0
    female_share = float((active.gender.eq("Female").mean()) * 100) if len(active) else 0
    recent_hires = float((pd.to_datetime(employees.hire_date) >= pd.Timestamp("2025-01-01")).sum())
    recruitment = extra["recruitment"]; conversion = float((recruitment.stage.eq("Hired").mean()) * 100) if not recruitment.empty else 0
    source_conversion = recruitment.assign(hired=recruitment.stage.eq("Hired")).groupby("source").hired.mean() * 100 if not recruitment.empty else pd.Series(dtype=float)
    attendance = extra["attendance"]; absence = float(attendance.absence_days.mean()) if not attendance.empty else 0
    perf = extra["performance"]; low_performance = float((perf.rating < 2.5).mean() * 100) if not perf.empty else 0; high_performance = float((perf.rating >= 4.5).mean() * 100) if not perf.empty else 0
    promotions = extra["promotions"]; promotion_rate = float(promotions.employee_id.nunique() / total * 100) if total else 0
    salary_share = dept.salary * dept.total / (dept.salary * dept.total).sum() * 100
    records = [
        ("DI-01", "Attrition", _severity(float(dept.loc[highest_attrition,"attrition"]), 22, 14), f"{highest_attrition} has the highest attrition at {dept.loc[highest_attrition,'attrition']:.1f}%.", f"Prioritize retention actions and increase replacement hiring capacity in {highest_attrition}."),
        ("DI-02", "Attrition", _severity(company_attrition, 20, 12), f"Company attrition is {company_attrition:.1f}%.", "Launch enterprise retention reviews if attrition remains above target."),
        ("DI-03", "Retention", _severity(float(dept.loc[lowest_attrition,"attrition"]), 5, 10, False), f"{lowest_attrition} has the strongest retention at {100-dept.loc[lowest_attrition,'attrition']:.1f}%.", f"Document {lowest_attrition} retention practices and scale them to higher-risk teams."),
        ("DI-04", "Compensation", _severity(float((dept.loc[highest_salary,'salary']/salary_mean-1)*100), 20, 10), f"{highest_salary} pay is {(dept.loc[highest_salary,'salary']/salary_mean-1)*100:.1f}% above the company average.", f"Benchmark {highest_salary} pay and require business approval for incremental hiring."),
        ("DI-05", "Compensation", _severity(salary_gap, 15, 8), f"The largest gender average-salary gap is {salary_gap:.1f}%.", "Run a controlled pay-equity review and correct unexplained disparities."),
        ("DI-06", "Workforce", _severity(float(dept.loc[lowest_tenure,'tenure']), 1.5, 2.5, False), f"{lowest_tenure} has the lowest average tenure at {dept.loc[lowest_tenure,'tenure']:.1f} years.", f"Strengthen onboarding, manager coaching, and 90-day retention plans in {lowest_tenure}."),
        ("DI-07", "Workforce", _severity(float(dept.loc[highest_tenure,'tenure']), 8, 6), f"{highest_tenure} has the most tenured workforce at {dept.loc[highest_tenure,'tenure']:.1f} years.", f"Build succession plans to protect institutional knowledge in {highest_tenure}."),
        ("DI-08", "Leadership", _severity(max_span, 30, 20), f"The largest manager span is {max_span:.0f} employees.", "Review manager capacity and add leadership coverage where spans exceed operating norms."),
        ("DI-09", "Diversity", _severity(female_share, 35, 42, False), f"Female representation in active headcount is {female_share:.1f}%.", "Set balanced sourcing and inclusive promotion targets for underrepresented groups."),
        ("DI-10", "Hiring", _severity(recent_hires / total * 100 if total else 0, 3, 7, False), f"Recent hires represent {recent_hires / total * 100 if total else 0:.1f}% of the workforce.", "Review workforce demand plans and accelerate approved requisitions where capacity is constrained."),
        ("DI-11", "Recruitment", _severity(conversion, 20, 30, False), f"Recruitment conversion is {conversion:.1f}%.", "Improve screening calibration and candidate communication to lift conversion."),
        ("DI-12", "Recruitment", _severity(float(source_conversion.max()) if not source_conversion.empty else 0, 20, 35, False), f"Best recruitment-source conversion is {float(source_conversion.max()) if not source_conversion.empty else 0:.1f}%.", "Shift a measured share of sourcing budget to the highest-converting channel."),
        ("DI-13", "Recruitment", _severity(float(source_conversion.min()) if not source_conversion.empty else 0, 8, 15, False), f"Lowest recruitment-source conversion is {float(source_conversion.min()) if not source_conversion.empty else 0:.1f}%.", "Review or pause low-yield sources before renewing spend."),
        ("DI-14", "Attendance", _severity(absence, 4, 2.5), f"Average absence is {absence:.1f} days per employee.", "Investigate workload, wellbeing, and local policy drivers behind elevated absence."),
        ("DI-15", "Performance", _severity(low_performance, 12, 7), f"Low performance ratings account for {low_performance:.1f}% of reviews.", "Target performance improvement plans and manager coaching to affected teams."),
        ("DI-16", "Performance", _severity(high_performance, 8, 4, False), f"Top performance ratings account for {high_performance:.1f}% of reviews.", "Protect high performers with succession, recognition, and retention plans."),
        ("DI-17", "Mobility", _severity(promotion_rate, 8, 12, False), f"Promotion rate is {promotion_rate:.1f}%.", "Review promotion eligibility, career paths, and internal mobility policy."),
        ("DI-18", "Workforce", _severity(float(dept.experience.min()), 3, 4, False), f"Lowest department experience level is {dept.experience.min():.1f} years.", "Pair early-career teams with senior mentors and targeted capability development."),
        ("DI-19", "Budget", _severity(float(salary_share.max()), 30, 23), f"The largest department consumes {salary_share.max():.1f}% of estimated salary spend.", "Apply portfolio-level hiring governance to the highest-cost workforce segment."),
        ("DI-20", "Budget", _severity(float(dept.salary.min() / salary_mean * 100), 75, 85, False), f"The lowest department pay index is {dept.salary.min() / salary_mean * 100:.1f} versus company average.", "Benchmark pay bands to reduce avoidable compression and retention risk."),
        ("DI-21", "Attrition", _severity(float(dept.attrition.std()), 8, 5), f"Department attrition variability is {dept.attrition.std():.1f} percentage points.", "Use department-specific retention plans instead of a single enterprise intervention."),
        ("DI-22", "Workforce", _severity(float((active.tenure_years < 1).mean() * 100) if len(active) else 0, 20, 12), f"Employees with under one year tenure represent {(active.tenure_years < 1).mean()*100 if len(active) else 0:.1f}% of active headcount.", "Fund onboarding and new-hire manager support to reduce early-tenure loss."),
        ("DI-23", "Diversity", _severity(float(active.gender.value_counts(normalize=True).min() * 100) if len(active) else 0, 8, 15, False), f"Smallest represented gender group is {active.gender.value_counts(normalize=True).min()*100 if len(active) else 0:.1f}% of active headcount.", "Expand inclusive sourcing partnerships and track representation through hiring stages."),
        ("DI-24", "Planning", _severity(float((dept.active / dept.active.sum()).max() * 100), 35, 25), f"The largest department holds {(dept.active / dept.active.sum()).max()*100:.1f}% of active headcount.", "Stress-test concentration risk and maintain cross-training for the largest business unit."),
        ("DI-25", "Capability", _severity(float(active.experience_years.mean()) if len(active) else 0, 3.5, 4.5, False), f"Average active workforce experience is {active.experience_years.mean() if len(active) else 0:.1f} years.", "Balance experienced lateral hiring with graduate programs and structured upskilling."),
    ]
    return pd.DataFrame([asdict(DecisionInsight(rule, category, status, finding, action, round(metric, 2))) for (rule, category, status, finding, action), metric in zip(records, [dept.loc[highest_attrition,"attrition"], company_attrition, dept.loc[lowest_attrition,"attrition"], (dept.loc[highest_salary,"salary"]/salary_mean-1)*100, salary_gap, dept.loc[lowest_tenure,"tenure"], dept.loc[highest_tenure,"tenure"], max_span, female_share, recent_hires / total * 100 if total else 0, conversion, float(source_conversion.max()) if not source_conversion.empty else 0, float(source_conversion.min()) if not source_conversion.empty else 0, absence, low_performance, high_performance, promotion_rate, dept.experience.min(), salary_share.max(), dept.salary.min()/salary_mean*100, dept.attrition.std(), float((active.tenure_years<1).mean()*100) if len(active) else 0, float(active.gender.value_counts(normalize=True).min()*100) if len(active) else 0, float((dept.active/dept.active.sum()).max()*100), float(active.experience_years.mean()) if len(active) else 0])])


def export_decisions_excel(insights: pd.DataFrame, output: Path) -> Path:
    ensure_parent(output)
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        insights.to_excel(writer, sheet_name="Recommendations", index=False)
        sheet = writer.sheets["Recommendations"]; sheet.set_column("A:A", 11); sheet.set_column("B:C", 15); sheet.set_column("D:E", 65); sheet.set_column("F:F", 15); sheet.freeze_panes(1, 0); sheet.autofilter(0, 0, len(insights), len(insights.columns)-1)
    return output


def export_decisions_pdf(insights: pd.DataFrame, output: Path) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    ensure_parent(output); styles = getSampleStyleSheet(); story = [Paragraph("Executive Decision Intelligence Report", styles["Title"]), Spacer(1, 10)]
    for row in insights.itertuples():
        color = {"Critical": "#B42318", "Warning": "#B54708", "Healthy": "#027A48"}[row.severity]
        story.extend([Paragraph(f"<font color='{color}'><b>{row.severity.upper()}</b></font> | {row.category} | {row.rule_id}", styles["Heading3"]), Paragraph(row.finding, styles["BodyText"]), Paragraph(f"<b>Recommendation:</b> {row.recommendation}", styles["BodyText"]), Spacer(1, 7)])
    SimpleDocTemplate(str(output), pagesize=letter).build(story); return output
