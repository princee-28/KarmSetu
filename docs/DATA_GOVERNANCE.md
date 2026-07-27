# Data Governance and Metric Contract

## Data classification

This repository contains synthetic data only. In a real deployment, employee identifiers, names, compensation, performance, absence, and resignation details are confidential HR data. Do not commit real exports, attach them to issues, or use them in public demos.

## Metric definitions

| Metric | Definition | Owner / validation expectation |
|---|---|---|
| Active headcount | Count of employees where `employment_status = Active`. | HRIS owner validates each reporting cycle. |
| Attrition rate | Exited employees divided by workforce population for the agreed period. | People Analytics owns denominator policy. |
| Promotion rate | Distinct promoted employees divided by eligible employee population. | Talent Management defines eligibility. |
| Hiring rate | Hired employees divided by reporting population. | Recruiting validates hire event timing. |
| Average salary | Mean active base salary, excluding invalid records. | Compensation validates pay-band logic. |

## Controls implemented

- Data validation before transformation.
- SQLite constraints and indexes for core relational entities.
- PII masking in executive UI (`HCA_MASK_PII=true` by default).
- Explicit report generation instead of automatic file creation during dashboard read operations.
- `.gitignore` rules for raw extracts, generated artifacts, local database, and secrets.

## Required production controls

- SSO, RBAC, and manager-scoped authorization.
- Encryption, key management, audited access logs, and retention schedules.
- HR/legal approval for use of performance, compensation, and protected-characteristic data.
- Human review and documented ownership before acting on any automated recommendation.
