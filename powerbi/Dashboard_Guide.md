# Power BI Dashboard Implementation Guide

## 1. Prepare the SQLite semantic layer

Run the following from the project root after seeding the data:

```powershell
sqlite3 database/hr.db ".read powerbi/SQL Views.sql"
```

If the SQLite CLI is unavailable, run the script with DB Browser for SQLite or execute it through any SQLite client. The six curated Power BI views are `vw_Headcount`, `vw_Attrition`, `vw_Salary`, `vw_Hiring`, `vw_Promotions`, and `vw_Recruitment`.

## 2. Connect Power BI Desktop to SQLite

1. Install the official/matching-bitness **SQLite ODBC Driver**.
2. Open **ODBC Data Sources (64-bit)** and create a System DSN pointing to `database/hr.db`.
3. In Power BI Desktop, select **Get data → ODBC** and select the DSN.
4. Select the six `vw_*` views and choose **Load**. Use Import mode for this portfolio dataset.
5. In Power Query, set all date fields to Date and all money fields to Fixed decimal number.

## 3. Model relationships

Create a `DimDate` table and relate it to the relevant date fields. Treat `vw_Headcount` as the workforce dimension/fact hybrid; it supplies Department, Manager, Gender, Location, and Employee filters. Keep filter direction single from `vw_Headcount` to transaction views where practical.

Suggested measures:

```DAX
Active Headcount = SUM(vw_Headcount[active_headcount])
Exits = SUM(vw_Attrition[exited_headcount])
Attrition Rate = DIVIDE([Exits], [Active Headcount] + [Exits])
Average Salary = AVERAGE(vw_Salary[base_salary])
Promotions = SUM(vw_Promotions[promotions])
Hiring Rate = DIVIDE(SUM(vw_Hiring[hires]), [Active Headcount])
```

## 4. Dashboard pages

| Page | Visuals | Primary slicers |
|---|---|---|
| Executive overview | KPI cards, monthly hiring/exits, department headcount | Date, department, location |
| Workforce & diversity | headcount by department, gender mix, tenure distribution | Department, manager, gender |
| Recruitment funnel | stage funnel, source conversion, time-to-hire | Recruiter, source, department |
| Compensation | salary distribution, salary quartile, total compensation | Department, location, gender |
| Attrition & mobility | attrition heatmap, exits by reason, promotion trend | Department, manager, year |

## 5. Refresh data

For local refresh, regenerate source data when required, run `python database/seed.py`, execute `SQL Views.sql`, then select **Refresh** in Power BI Desktop. For a static demo, do not reseed: simply refresh the imported model.

SQLite is a file-based source. Scheduled refresh in the Power BI Service requires an on-premises data gateway installed on a machine that can access the `hr.db` path and ODBC DSN. Configure the gateway data source with the same driver architecture and credentials, map it to the semantic model, then set the refresh schedule.

## 6. Publish and share

1. Save the `.pbix` file and choose **Publish** in Power BI Desktop.
2. Select an approved workspace; use a dedicated portfolio/demo workspace for this synthetic dataset.
3. In the Power BI Service, open the semantic model settings, configure gateway and scheduled refresh if applicable.
4. Pin the executive page visuals to a dashboard, then use **Share** or publish as an app for approved users.
5. For enterprise deployments, apply Row-Level Security by department/manager, certify the semantic model, and document data ownership.

## Screenshot placeholders

Replace these placeholders after building the PBIX report:

- `screenshots/01-executive-overview.png` — KPI cards, monthly workforce trend, filters.
- `screenshots/02-recruitment-funnel.png` — funnel, source conversion, time-to-hire.
- `screenshots/03-attrition-mobility.png` — attrition heatmap and promotion trend.
