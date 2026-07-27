"""Professional Excel and PDF executive report generation."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from src.analytics import department_metrics
from src.insights import generate_insights
from src.visualization import save_executive_charts


def generate_excel_report(employees: pd.DataFrame, kpis: dict[str, float], output: Path) -> Path:
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        workbook = writer.book; header = workbook.add_format({"bold": True, "bg_color": "#102A43", "font_color": "#FFFFFF"}); money = workbook.add_format({"num_format":"$#,##0"})
        pd.DataFrame(kpis.items(), columns=["KPI", "Value"]).to_excel(writer, sheet_name="Executive Summary", index=False)
        department_metrics(employees).to_excel(writer, sheet_name="Department Analysis", index=False)
        employees[["employee_id","department","job_title","salary","tenure_years","employment_status"]].to_excel(writer, sheet_name="Employee Detail", index=False)
        for sheet in writer.sheets.values(): sheet.set_row(0, None, header); sheet.freeze_panes(1, 0); sheet.autofilter(0, 0, sheet.dim_rowmax, sheet.dim_colmax); sheet.set_column(0, sheet.dim_colmax, 19)
        writer.sheets["Employee Detail"].set_column(3, 3, 15, money)
    return output


def generate_pdf_report(employees: pd.DataFrame, kpis: dict[str, float], output: Path, charts_dir: Path) -> Path:
    charts = save_executive_charts(employees, charts_dir); styles = getSampleStyleSheet(); story = [Paragraph("Northstar Capital | Human Capital Executive Report", styles["Title"]), Spacer(1, 18), Paragraph("Company Branding Placeholder", styles["Heading2"]), Paragraph("Executive Summary", styles["Heading1"])]
    for key, value in kpis.items(): story.append(Paragraph(f"<b>{key.replace('_',' ').title()}:</b> {value:,.2f}" if isinstance(value,float) else f"<b>{key.replace('_',' ').title()}:</b> {value:,}", styles["BodyText"]))
    insights, recommendations = generate_insights(employees); story += [Spacer(1, 12), Paragraph("Executive Insights", styles["Heading1"])]
    for insight in insights: story.append(Paragraph("• " + insight, styles["BodyText"]))
    story += [Spacer(1, 12), Paragraph("Recommendations", styles["Heading1"])]
    for recommendation in recommendations: story.append(Paragraph("• " + recommendation, styles["BodyText"]))
    for chart in charts: story += [Spacer(1, 14), Image(str(chart), width=440, height=245)]
    story += [Spacer(1, 12), Paragraph("Appendix: metrics are generated from the controlled SQLite HR analytics model.", styles["BodyText"])]
    SimpleDocTemplate(str(output), pagesize=letter).build(story); return output
