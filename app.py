"""Corporate Streamlit experience for Human Capital Analytics."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from config import SETTINGS
from src.analytics import calculate_kpis, department_metrics
from src.cleaner import clean_employees
from src.decision_intelligence import (evaluate_decisions, export_decisions_excel,
                                       export_decisions_pdf)
from src.loader import load_all
from src.report_generator import generate_excel_report, generate_pdf_report
from src.transformer import enrich_employees
from src.utils import mask_employee_identifier
from src.validator import validate_employees
from src.workforce_planning import (PlanningInputs, export_projection_excel,
                                    export_projection_pdf, save_simulation,
                                    scenario_comparison, simulate_workforce)

PAGE_NAMES = ["Dashboard", "Employee Search", "Recruitment Analytics", "Headcount Planning", "Workforce Planning", "Salary Analytics", "Department Analytics", "Executive Insights", "Report Center"]


def run_pipeline(generate_reports: bool = False) -> tuple[pd.DataFrame, dict[str, float]]:
    """Run quality-controlled ingestion; generate reports only on explicit request."""
    datasets = load_all(SETTINGS.data_dir)
    employees = enrich_employees(clean_employees(datasets["sample_hr_data"]))
    validate_employees(employees).to_frame().to_csv(SETTINGS.processed_dir / "validation_report.csv")
    employees.to_csv(SETTINGS.processed_dir / "employees_clean.csv", index=False)
    kpis = calculate_kpis(employees, datasets.get("promotions"), datasets.get("recruitment_data"))
    if generate_reports:
        generate_excel_report(employees, kpis, SETTINGS.excel_dir / "human_capital_report.xlsx")
        generate_pdf_report(employees, kpis, SETTINGS.pdf_dir / "executive_report.pdf", SETTINGS.charts_dir)
    return employees, kpis


@st.cache_data
def get_data() -> tuple[pd.DataFrame, dict[str, float]]:
    return run_pipeline()


def apply_corporate_theme() -> None:
    st.markdown("""<style>
    .stApp { background: radial-gradient(circle at 15% 0%, #172b4d 0%, #0b1220 36%, #070d18 100%); color: #e8eff8; }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #111f35, #0a1220); border-right: 1px solid #263b56; }
    [data-testid="stSidebar"] .stRadio label { border-radius: 8px; padding: 5px 8px; }
    .block-container { padding-top: 1.4rem; max-width: 1600px; }
    .hero { padding: 8px 0 18px; } .hero h1 { margin: 0; color: #f5f9ff; font-size: 2rem; }
    .hero p { color: #9db2cc; margin: 5px 0 0; }
    .kpi-card { padding: 15px 17px; border-radius: 12px; min-height: 105px; background: linear-gradient(135deg, rgba(29,78,216,.85), rgba(14,165,233,.55)); border: 1px solid rgba(148,198,255,.28); box-shadow: 0 12px 28px rgba(0,0,0,.19); }
    .kpi-card.alt { background: linear-gradient(135deg, rgba(8,145,178,.82), rgba(20,184,166,.46)); }
    .kpi-card.warn { background: linear-gradient(135deg, rgba(180,83,9,.88), rgba(234,179,8,.45)); }
    .kpi-card .label { color: #d4e5fb; font-size: .78rem; text-transform: uppercase; letter-spacing: .07em; }.kpi-card .value { font-size: 1.7rem; font-weight: 700; color: white; margin-top: 8px; }
    div[data-testid="stDataFrame"] { border: 1px solid #29415f; border-radius: 10px; overflow: hidden; }
    .decision { border-radius: 9px; padding: 12px 15px; margin: 9px 0; background: rgba(21, 34, 54, .86); border: 1px solid #2b415d; }
    </style>""", unsafe_allow_html=True)


def kpi_card(container: st.delta_generator.DeltaGenerator, label: str, value: str, style: str = "") -> None:
    container.markdown(f"<div class='kpi-card {style}'><div class='label'>{label}</div><div class='value'>{value}</div></div>", unsafe_allow_html=True)


def chart(frame: pd.DataFrame, **kwargs: object):
    figure = px.line(frame, template="plotly_dark", markers=True, **kwargs)
    figure.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(17,31,53,.6)", margin=dict(l=15, r=15, t=50, b=15), transition={"duration": 500, "easing": "cubic-in-out"})
    return figure


def sidebar_filters(data: pd.DataFrame) -> tuple[str, pd.DataFrame]:
    with st.sidebar:
        st.markdown("## ◈ NORTHSTAR")
        st.caption("HUMAN CAPITAL ANALYTICS")
        page = st.radio("Workspace", PAGE_NAMES, label_visibility="collapsed")
        st.divider(); st.markdown("**Workforce filters**")
        departments = st.multiselect("Department", sorted(data.department.unique()))
        managers = st.multiselect("Manager", sorted(data.manager_id.dropna().astype(str).unique()))
        locations = st.multiselect("Location", sorted(data.location.dropna().unique()))
        hire_dates = pd.to_datetime(data.hire_date)
        date_range = st.date_input("Hire date range", value=(hire_dates.min().date(), hire_dates.max().date()), min_value=hire_dates.min().date(), max_value=hire_dates.max().date())
        st.caption(f"Filtered workforce: {len(data):,} records available")
        if st.button("↻ Refresh data", use_container_width=True): get_data.clear(); st.rerun()
    filtered = data.copy()
    if departments: filtered = filtered[filtered.department.isin(departments)]
    if managers: filtered = filtered[filtered.manager_id.astype(str).isin(managers)]
    if locations: filtered = filtered[filtered.location.isin(locations)]
    if isinstance(date_range, tuple) and len(date_range) == 2:
        dates = pd.to_datetime(filtered.hire_date); filtered = filtered[(dates.dt.date >= date_range[0]) & (dates.dt.date <= date_range[1])]
    return page, filtered


def employee_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a display-safe employee view; raw values remain in the secured model."""
    columns = ["employee_id", "first_name", "last_name", "department", "manager_id", "location", "job_title", "salary", "tenure_years", "employment_status"]
    result = frame[[column for column in columns if column in frame.columns]].copy()
    if SETTINGS.pii_masking_enabled:
        result["employee_id"] = result.employee_id.map(mask_employee_identifier)
        if {"first_name", "last_name"}.issubset(result.columns):
            result["employee"] = result.first_name.str[0].fillna("") + ". " + result.last_name.str[0].fillna("") + "."
            result = result.drop(columns=["first_name", "last_name"])
    return result


def workforce_planning_page(employees: pd.DataFrame) -> None:
    st.header("Workforce Planning Simulator")
    defaults = {"Scenario A": (len(employees), 300, 1.2, float(employees.salary.mean()), 8500.0, 4.0, 12), "Scenario B": (len(employees), 500, .9, float(employees.salary.mean()), 8500.0, 4.5, 12), "Scenario C": (len(employees), 150, 1.7, float(employees.salary.mean()), 8500.0, 3.0, 12)}
    tabs = st.tabs(list(defaults)); scenarios: dict[str, PlanningInputs] = {}
    for tab, (name, values) in zip(tabs, defaults.items()):
        with tab:
            cols = st.columns(4)
            current = cols[0].number_input("Current Headcount", 0, value=values[0], key=f"{name}h")
            hires = cols[1].number_input("Planned Hiring", 0, value=values[1], key=f"{name}p")
            attrition = cols[2].number_input("Monthly Attrition %", 0.0, 100.0, values[2], .1, key=f"{name}a")
            months = cols[3].slider("Months", 1, 60, values[6], key=f"{name}m")
            cols = st.columns(3)
            salary = cols[0].number_input("Average Salary ($)", 0.0, value=values[3], step=1000.0, key=f"{name}s")
            cost = cols[1].number_input("Hiring Cost / Employee ($)", 0.0, value=values[4], step=500.0, key=f"{name}c")
            increment = cols[2].number_input("Annual Salary Increment %", -100.0, 100.0, values[5], .5, key=f"{name}i")
            scenarios[name] = PlanningInputs(int(current), int(hires), attrition/100, salary, cost, increment/100, months)
    forecasts = {name: simulate_workforce(values, name)[0] for name, values in scenarios.items()}; comparison = scenario_comparison(scenarios)
    selected = st.selectbox("Primary Scenario", list(scenarios)); forecast, summary = simulate_workforce(scenarios[selected], selected)
    cols = st.columns(4); kpi_card(cols[0], "Projected headcount", f"{summary.projected_headcount:,.0f}"); kpi_card(cols[1], "Projected payroll", f"${summary.projected_payroll/1e6:,.2f}M", "alt"); kpi_card(cols[2], "Expected attrition", f"{summary.expected_attrition:,.0f}", "warn"); kpi_card(cols[3], "Budget utilization", f"{summary.budget_utilization:,.1f}%")
    st.plotly_chart(chart(forecast, x="month", y="projected_headcount", title="Headcount forecast"), use_container_width=True)
    c1, c2 = st.columns(2); c1.plotly_chart(chart(forecast, x="month", y="projected_salary_cost", title="Salary forecast"), use_container_width=True); c2.plotly_chart(chart(forecast, x="month", y="expected_attrition", title="Attrition forecast"), use_container_width=True)
    st.subheader("Scenario comparison"); st.dataframe(comparison, use_container_width=True, hide_index=True)
    out_xlsx, out_pdf = SETTINGS.excel_dir / "workforce_planning_projection.xlsx", SETTINGS.pdf_dir / "workforce_planning_projection.pdf"; export_projection_excel(forecast, comparison, out_xlsx); export_projection_pdf(summary, comparison, out_pdf)
    b1, b2, b3 = st.columns(3)
    if b1.button("Save selected simulation", use_container_width=True): st.success(f"Saved simulation #{save_simulation(scenarios[selected], summary)}")
    b2.download_button("Download Excel", out_xlsx.read_bytes(), out_xlsx.name, use_container_width=True); b3.download_button("Download PDF", out_pdf.read_bytes(), out_pdf.name, use_container_width=True)


def main() -> None:
    st.set_page_config(page_title="Human Capital Analytics", page_icon="📊", layout="wide")
    apply_corporate_theme(); all_employees, _ = get_data(); page, employees = sidebar_filters(all_employees)
    departments = department_metrics(employees); kpis = calculate_kpis(employees)
    st.markdown("<div class='hero'><h1>Human Capital Analytics</h1><p>Executive reporting, workforce intelligence, and planning decisions</p></div>", unsafe_allow_html=True)
    if page == "Dashboard":
        overview, comparison = st.tabs(["Executive overview", "Department comparison"])
        with overview:
            cols = st.columns(4); kpi_card(cols[0], "Active headcount", f"{kpis['headcount']:,}"); kpi_card(cols[1], "Attrition rate", f"{kpis['attrition_rate']:.1f}%", "warn"); kpi_card(cols[2], "Average salary", f"${kpis['average_salary']/1000:,.0f}K", "alt"); kpi_card(cols[3], "Average tenure", f"{kpis['average_tenure']:.1f} yrs")
            left, right = st.columns((3, 2)); left.plotly_chart(px.bar(departments, x="department", y="headcount", color="average_salary", template="plotly_dark", title="Headcount by Department").update_layout(transition={"duration":500}), use_container_width=True); right.plotly_chart(px.pie(employees, names="gender", title="Workforce Diversity", template="plotly_dark", hole=.55).update_layout(transition={"duration":500}), use_container_width=True)
            st.subheader("Interactive department detail"); st.dataframe(departments.round(2), use_container_width=True, hide_index=True)
        with comparison:
            comparison_metric = st.selectbox("Comparison metric", ["headcount", "average_salary", "average_experience", "average_tenure"])
            st.plotly_chart(px.bar(departments, x="department", y=comparison_metric, color="department", template="plotly_dark", title=f"Department comparison: {comparison_metric.replace('_',' ').title()}").update_layout(showlegend=False, transition={"duration":500}), use_container_width=True)
            st.dataframe(employee_table(employees), use_container_width=True, hide_index=True)
    elif page == "Employee Search":
        st.header("Employee Search"); query = st.text_input("Search employee name, ID, job title, or location", placeholder="e.g. E000125 or Data Engineer")
        result = employees if not query else employees[employees.astype(str).apply(lambda value: value.str.contains(query, case=False, na=False)).any(axis=1)]
        st.caption(f"{len(result):,} employees returned · Employee identifiers are masked in the executive display."); st.dataframe(employee_table(result), use_container_width=True, hide_index=True)
    elif page == "Recruitment Analytics":
        st.header("Recruitment Analytics"); recruitment = pd.read_csv(SETTINGS.data_dir / "recruitment_data.csv")
        source_stage = recruitment.groupby(["source", "stage"]).size().reset_index(name="candidates")
        left, right = st.columns(2); left.plotly_chart(px.funnel(source_stage.groupby("stage", as_index=False).candidates.sum(), x="candidates", y="stage", template="plotly_dark", title="Hiring funnel").update_layout(transition={"duration":500}), use_container_width=True); right.plotly_chart(px.bar(source_stage.groupby("source", as_index=False).candidates.sum(), x="source", y="candidates", template="plotly_dark", title="Candidates by source").update_layout(transition={"duration":500}), use_container_width=True)
        st.dataframe(source_stage, use_container_width=True, hide_index=True)
    elif page == "Headcount Planning":
        st.header("Headcount Planning"); st.plotly_chart(px.bar(departments, x="department", y="headcount", template="plotly_dark", title="Current active workforce capacity").update_layout(transition={"duration":500}), use_container_width=True)
    elif page == "Workforce Planning": workforce_planning_page(employees)
    elif page == "Salary Analytics":
        st.header("Salary Analytics"); st.plotly_chart(px.histogram(employees, x="salary", color="department", nbins=35, template="plotly_dark", title="Salary distribution").update_layout(transition={"duration":500}), use_container_width=True)
    elif page == "Department Analytics":
        st.header("Department Analytics"); st.dataframe(departments.round(2), use_container_width=True, hide_index=True)
    elif page == "Executive Insights":
        st.header("Executive Decision Intelligence"); decisions = evaluate_decisions(employees); cols = st.columns(3)
        for col, level, css in zip(cols, ["Critical", "Warning", "Healthy"], ["warn", "warn", "alt"]): kpi_card(col, level, str(int(decisions.severity.eq(level).sum())), css)
        selected = st.multiselect("Severity", ["Critical", "Warning", "Healthy"], default=["Critical", "Warning", "Healthy"]); colors = {"Critical":"#ff6b6b", "Warning":"#fbbf24", "Healthy":"#4ade80"}
        for item in decisions[decisions.severity.isin(selected)].itertuples(): st.markdown(f"<div class='decision'><b style='color:{colors[item.severity]}'>{item.severity.upper()}</b> · {item.category}<br>{item.finding}<br><b>Recommendation:</b> {item.recommendation}</div>", unsafe_allow_html=True)
        xlsx, pdf = SETTINGS.excel_dir / "executive_decision_recommendations.xlsx", SETTINGS.pdf_dir / "executive_decision_recommendations.pdf"; export_decisions_excel(decisions, xlsx); export_decisions_pdf(decisions, pdf); c1,c2=st.columns(2); c1.download_button("Download Excel recommendations", xlsx.read_bytes(), xlsx.name); c2.download_button("Download PDF recommendations", pdf.read_bytes(), pdf.name)
    else:
        st.header("Report Center")
        if st.button("Build refreshed executive reports", type="primary"):
            current, current_kpis = run_pipeline(generate_reports=True)
            st.success(f"Generated reports for {len(current):,} workforce records.")
        for file in [SETTINGS.excel_dir / "human_capital_report.xlsx", SETTINGS.pdf_dir / "executive_report.pdf"]:
            if file.exists(): st.download_button(f"Download {file.name}", file.read_bytes(), file.name, use_container_width=True)


if __name__ == "__main__": main()
