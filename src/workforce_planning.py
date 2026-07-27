"""Workforce planning scenario engine, persistence, and exports."""
from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from config import SETTINGS
from src.utils import ensure_parent, get_logger

LOGGER = get_logger(__name__)


@dataclass(frozen=True)
class PlanningInputs:
    current_headcount: int
    planned_hiring: int
    monthly_attrition_rate: float
    average_salary: float
    hiring_cost_per_employee: float
    annual_salary_increment: float
    projection_months: int


@dataclass(frozen=True)
class SimulationSummary:
    scenario_name: str
    projected_headcount: float
    projected_salary_cost: float
    hiring_cost: float
    expected_attrition: float
    projected_payroll: float
    budget_utilization: float
    growth_percent: float


def validate_inputs(inputs: PlanningInputs) -> None:
    if inputs.current_headcount < 0 or inputs.planned_hiring < 0:
        raise ValueError("Headcount and planned hiring cannot be negative.")
    if not 0 <= inputs.monthly_attrition_rate <= 1:
        raise ValueError("Monthly attrition rate must be between 0 and 100%.")
    if inputs.average_salary < 0 or inputs.hiring_cost_per_employee < 0:
        raise ValueError("Salary and hiring costs cannot be negative.")
    if not -1 <= inputs.annual_salary_increment <= 1:
        raise ValueError("Annual salary increment must be between -100% and 100%.")
    if not 1 <= inputs.projection_months <= 120:
        raise ValueError("Projection period must be between 1 and 120 months.")


def simulate_workforce(inputs: PlanningInputs, scenario_name: str = "Scenario A") -> tuple[pd.DataFrame, SimulationSummary]:
    """Forecast monthly workforce, compensation, attrition, and budget pressure."""
    validate_inputs(inputs)
    monthly_hires = inputs.planned_hiring / inputs.projection_months
    headcount = float(inputs.current_headcount)
    payroll_total = 0.0
    records: list[dict[str, float | int]] = []
    for month in range(1, inputs.projection_months + 1):
        attrition = headcount * inputs.monthly_attrition_rate
        headcount = max(0.0, headcount - attrition + monthly_hires)
        salary = inputs.average_salary * (1 + inputs.annual_salary_increment) ** (month / 12)
        salary_cost = headcount * salary / 12
        hiring_cost = monthly_hires * inputs.hiring_cost_per_employee
        payroll = salary_cost + hiring_cost
        payroll_total += payroll
        records.append({"month": month, "projected_headcount": round(headcount, 2), "expected_attrition": round(attrition, 2), "average_salary": round(salary, 2), "projected_salary_cost": round(salary_cost, 2), "hiring_cost": round(hiring_cost, 2), "projected_payroll": round(payroll, 2), "cumulative_payroll": round(payroll_total, 2)})
    forecast = pd.DataFrame(records)
    baseline_budget = inputs.current_headcount * inputs.average_salary / 12 * inputs.projection_months
    final = forecast.iloc[-1]
    summary = SimulationSummary(scenario_name=scenario_name, projected_headcount=float(final.projected_headcount), projected_salary_cost=float(final.projected_salary_cost), hiring_cost=float(forecast.hiring_cost.sum()), expected_attrition=float(forecast.expected_attrition.sum()), projected_payroll=float(forecast.projected_payroll.sum()), budget_utilization=round(float(forecast.projected_payroll.sum()) / baseline_budget * 100, 2) if baseline_budget else 0.0, growth_percent=round((float(final.projected_headcount) / inputs.current_headcount - 1) * 100, 2) if inputs.current_headcount else 0.0)
    return forecast, summary


def _ensure_simulation_table(connection: sqlite3.Connection) -> None:
    connection.execute("""CREATE TABLE IF NOT EXISTS workforce_simulations (simulation_id INTEGER PRIMARY KEY AUTOINCREMENT, scenario_name TEXT NOT NULL, created_at TEXT NOT NULL, current_headcount INTEGER NOT NULL, planned_hiring INTEGER NOT NULL, monthly_attrition_rate REAL NOT NULL, average_salary REAL NOT NULL, hiring_cost_per_employee REAL NOT NULL, annual_salary_increment REAL NOT NULL, projection_months INTEGER NOT NULL, projected_headcount REAL NOT NULL, projected_salary_cost REAL NOT NULL, hiring_cost REAL NOT NULL, expected_attrition REAL NOT NULL, projected_payroll REAL NOT NULL, budget_utilization REAL NOT NULL, growth_percent REAL NOT NULL)""")
    existing = {row[1] for row in connection.execute("PRAGMA table_info(workforce_simulations)")}
    for column in ("projected_salary_cost", "expected_attrition"):
        if column not in existing:
            connection.execute(f"ALTER TABLE workforce_simulations ADD COLUMN {column} REAL NOT NULL DEFAULT 0")


def save_simulation(inputs: PlanningInputs, summary: SimulationSummary, database_path: Path | None = None) -> int:
    database_path = database_path or SETTINGS.data_dir.parent / "database" / "hr.db"
    values = {**asdict(inputs), **asdict(summary), "created_at": datetime.now(timezone.utc).isoformat()}
    try:
        with sqlite3.connect(database_path) as connection:
            _ensure_simulation_table(connection)
            columns = list(values); cursor = connection.execute(f"INSERT INTO workforce_simulations ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})", [values[column] for column in columns])
            return int(cursor.lastrowid)
    except sqlite3.Error as exc:
        LOGGER.exception("Failed to save workforce simulation")
        raise RuntimeError(f"Could not save simulation: {exc}") from exc


def scenario_comparison(scenarios: dict[str, PlanningInputs]) -> pd.DataFrame:
    return pd.DataFrame([asdict(simulate_workforce(inputs, name)[1]) for name, inputs in scenarios.items()])


def export_projection_excel(forecast: pd.DataFrame, comparison: pd.DataFrame, output: Path) -> Path:
    ensure_parent(output)
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        forecast.to_excel(writer, sheet_name="Monthly Forecast", index=False)
        comparison.to_excel(writer, sheet_name="Scenario Comparison", index=False)
        header = writer.book.add_format({"bold": True, "bg_color": "#102A43", "font_color": "#FFFFFF"})
        money = writer.book.add_format({"num_format": "$#,##0"})
        for worksheet in writer.sheets.values():
            worksheet.set_row(0, None, header); worksheet.freeze_panes(1, 0); worksheet.autofilter(0, 0, worksheet.dim_rowmax, worksheet.dim_colmax); worksheet.set_column(0, worksheet.dim_colmax, 21)
        writer.sheets["Monthly Forecast"].set_column(4, 7, 19, money)
    return output


def export_projection_pdf(summary: SimulationSummary, comparison: pd.DataFrame, output: Path) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer, Table,
                                   TableStyle)
    ensure_parent(output); styles = getSampleStyleSheet()
    story = [Paragraph("Workforce Planning Simulation", styles["Title"]), Spacer(1, 12), Paragraph(f"Scenario: {summary.scenario_name}", styles["Heading2"])]
    for key, value in asdict(summary).items():
        story.append(Paragraph(f"<b>{key.replace('_', ' ').title()}:</b> {value:,.2f}" if isinstance(value, float) else f"<b>{key.replace('_', ' ').title()}:</b> {value}", styles["BodyText"]))
    data = [list(comparison.columns)] + comparison.round(2).astype(str).values.tolist()
    table = Table(data, repeatRows=1); table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#102A43")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.25,colors.grey),("FONTSIZE",(0,0),(-1,-1),7)]))
    story.extend([Spacer(1, 15), Paragraph("Scenario Comparison", styles["Heading2"]), table])
    SimpleDocTemplate(str(output), pagesize=letter).build(story); return output
