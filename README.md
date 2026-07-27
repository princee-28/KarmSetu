# Human Capital Analytics & Executive Reporting Platform

An enterprise-style HR analytics platform that turns workforce, recruitment, payroll, attendance, performance, promotion, and resignation data into governed executive reporting. It is designed as a portfolio demonstration of Python data engineering, SQLite analytics, executive automation, Power BI semantic modeling, and Streamlit delivery.

## Architecture

```mermaid
flowchart LR
  A[CSV / Excel HR sources] --> B[Validation & cleaning]
  B --> C[Transform & enrich]
  C --> D[(SQLite HR warehouse)]
  D --> E[SQL analytics / Power BI views]
  E --> F[Streamlit executive dashboard]
  E --> G[Excel and PDF reporting]
  E --> H[Automated insights]
```

## What is included

- **15,500 synthetic employees** with realistic workforce, recruitment, payroll, attendance, performance, promotion, and exit records.
- An ingest → validate → clean → enrich → store → analyze → report pipeline, with typed modular services and centralized logging.
- 55 SQLite analytics queries spanning joins, views, CTEs, `LEAD`, `LAG`, `RANK`, `DENSE_RANK`, partitions, running totals, and rolling averages.
- Streamlit pages for Dashboard, Employee Search, Recruitment Analytics, Headcount Planning, Salary Analytics, Department Analytics, Executive Insights, and Report Center.
- A **Workforce Planning Simulator** with monthly headcount, attrition, payroll and salary forecasts; A/B/C scenario comparison; Excel/PDF export; and persistent SQLite simulation history.
- An **Executive Decision Intelligence Engine** that evaluates 25 rule-based workforce signals, assigns Critical/Warning/Healthy severity, and exports evidence-backed recommendations to Excel and PDF.
- Styled Excel automation, executive PDF generation, Plotly/Matplotlib charts, Power BI views and build guide.

## Repository layout

```
Human-Capital-Analytics/
├── app.py                  # Streamlit UI + one-click refresh
├── config.py               # Central paths/settings
├── data/                   # raw, processed, synthetic source files
├── database/               # schema, ORM models, seeding, SQLite DB
├── src/                    # reusable pipeline and analytics services
├── reports/                # generated Excel, PDF, and chart outputs
├── powerbi/                # SQL views, guide, mockup/data model assets
└── tests/                  # unit tests
```

## Quick start

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
python database/seed.py
streamlit run app.py
pytest
```

For engineering-quality checks, install `requirements-dev.txt` and run `ruff check .`, `mypy src`, and `pytest --cov=src`. Configuration is maintained in `pyproject.toml`.

To run the complete reporting refresh outside the browser, start Streamlit and select **Run end-to-end refresh**. The generated files appear under `reports/excel`, `reports/pdf`, and `reports/charts`; cleaned data and validation results appear in `data/processed`.

## Database schema

The model includes `employees`, `departments`, `managers`, `recruitment`, `attendance`, `payroll`, `performance`, `promotions`, and `resignations`. Employee is the reporting hub, joined to department and manager dimensions plus event/fact tables. See `database/schema.sql` for constraints and indexes.

## Power BI

Use `powerbi/SQL Views.sql` to materialize a governed semantic layer, then follow `powerbi/Dashboard_Guide.md`. The recommended dashboard offers executive KPI cards; headcount, attrition, promotion, hiring, salary, experience, diversity, tenure, recruitment funnel, and monthly trend analysis with Department, Manager, Gender, Location, and Year filters.

## Screenshots / visual assets

Place platform screenshots here after running the dashboard. The included `powerbi/Data_Model.png` and `powerbi/Dashboard_Mockup.png` are presentation-ready layout references.

## Future improvements

- Replace synthetic extracts with secure warehouse connectors and SSO/RBAC.
- Add incremental loads, data contracts, orchestration, and CI quality gates.
- Introduce row-level security and certified Power BI datasets.
- Add predictive attrition and hiring-capacity models with monitored fairness controls.

## Production readiness and governance

The repository contains synthetic data only. The application masks employee identifiers in executive tables by default, keeps raw extracts and generated reports out of source control, and documents HR metric ownership. Read the [production readiness review](docs/PRODUCTION_READINESS.md) and [data governance contract](docs/DATA_GOVERNANCE.md) before adapting this project to any non-synthetic data.

## Resume bullet points

- Built an enterprise Human Capital Analytics platform integrating 15K+ employee records across workforce, recruiting, payroll, attendance, performance, and attrition domains.
- Engineered a modular Python/SQLite analytics pipeline with automated validation, 55 advanced SQL metrics, Power BI views, and executive Excel/PDF reporting.
- Delivered a Streamlit executive dashboard for workforce planning, compensation analysis, recruiting funnels, and automated retention recommendations.
