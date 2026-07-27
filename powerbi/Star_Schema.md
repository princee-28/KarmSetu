# Power BI Star Schema

The Power BI model uses a conformed workforce dimension with independent analytical fact views. This keeps executive measures consistent while allowing each fact to be refreshed and analyzed at its own grain.

```mermaid
erDiagram
    DimDate ||--o{ vw_Hiring : "hire date"
    DimDate ||--o{ vw_Attrition : "resignation date"
    DimDate ||--o{ vw_Promotions : "promotion date"
    DimDate ||--o{ vw_Salary : "pay month"
    vw_Headcount ||--o{ vw_Attrition : employee_id
    vw_Headcount ||--o{ vw_Hiring : employee_id
    vw_Headcount ||--o{ vw_Promotions : employee_id
    vw_Headcount ||--o{ vw_Salary : employee_id
    vw_Headcount ||--o{ vw_Recruitment : employee_id
```

| Table | Grain | Purpose |
|---|---|---|
| `vw_Headcount` | employee | Workforce profile, active indicator, conformed Department/Manager/Location/Gender filters. |
| `vw_Attrition` | resignation | Exit event, reason, regrettability, department context. |
| `vw_Salary` | employee/pay month | Base pay, bonus, total compensation, salary quartile. |
| `vw_Hiring` | employee hire event | Hiring trend, department/location hiring analysis. |
| `vw_Promotions` | promotion event | Internal mobility and promotion rate. |
| `vw_Recruitment` | candidate application | Funnel stage, source conversion, recruiter effectiveness. |
| `DimDate` | calendar day | Shared time intelligence dimension created in Power BI. |

Use single-direction relationships and inactive secondary date relationships where a visual needs an alternative event date. Do not create many-to-many relationships between event views.
