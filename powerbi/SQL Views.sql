-- Power BI semantic layer for Human Capital Analytics.
-- Execute this script against database/hr.db after running database/seed.py.

DROP VIEW IF EXISTS vw_Headcount;
CREATE VIEW vw_Headcount AS
SELECT e.employee_id, e.first_name || ' ' || e.last_name AS employee_name,
       d.department_name AS department, m.manager_name AS manager,
       e.gender, e.location, e.job_title, e.hire_date, e.tenure_years,
       e.experience_years, e.employment_status,
       CASE WHEN e.employment_status = 'Active' THEN 1 ELSE 0 END AS active_headcount
FROM employees e
JOIN departments d ON d.department_id = e.department_id
LEFT JOIN managers m ON m.manager_id = e.manager_id;

DROP VIEW IF EXISTS vw_Attrition;
CREATE VIEW vw_Attrition AS
SELECT r.resignation_id, r.employee_id, r.resignation_date, r.reason,
       r.regrettable, d.department_name AS department, m.manager_name AS manager,
       e.gender, e.location, e.job_title, e.tenure_years, e.salary,
       1 AS exited_headcount
FROM resignations r
JOIN employees e ON e.employee_id = r.employee_id
JOIN departments d ON d.department_id = e.department_id
LEFT JOIN managers m ON m.manager_id = e.manager_id;

DROP VIEW IF EXISTS vw_Salary;
CREATE VIEW vw_Salary AS
SELECT p.payroll_id, p.employee_id, p.pay_month, d.department_name AS department,
       m.manager_name AS manager, e.gender, e.location, e.job_title,
       p.base_salary, p.bonus, p.total_compensation,
       NTILE(4) OVER (ORDER BY p.base_salary) AS salary_quartile
FROM payroll p
JOIN employees e ON e.employee_id = p.employee_id
JOIN departments d ON d.department_id = e.department_id
LEFT JOIN managers m ON m.manager_id = e.manager_id;

DROP VIEW IF EXISTS vw_Hiring;
CREATE VIEW vw_Hiring AS
SELECT e.employee_id, e.hire_date, strftime('%Y-%m', e.hire_date) AS hire_month,
       strftime('%Y', e.hire_date) AS hire_year, d.department_name AS department,
       m.manager_name AS manager, e.gender, e.location, e.job_title,
       1 AS hires
FROM employees e
JOIN departments d ON d.department_id = e.department_id
LEFT JOIN managers m ON m.manager_id = e.manager_id;

DROP VIEW IF EXISTS vw_Promotions;
CREATE VIEW vw_Promotions AS
SELECT p.promotion_id, p.employee_id, p.promotion_date,
       strftime('%Y-%m', p.promotion_date) AS promotion_month,
       p.old_title, p.new_title, d.department_name AS department,
       m.manager_name AS manager, e.gender, e.location, e.tenure_years,
       1 AS promotions
FROM promotions p
JOIN employees e ON e.employee_id = p.employee_id
JOIN departments d ON d.department_id = e.department_id
LEFT JOIN managers m ON m.manager_id = e.manager_id;

DROP VIEW IF EXISTS vw_Recruitment;
CREATE VIEW vw_Recruitment AS
SELECT r.candidate_id, r.employee_id, r.requisition_date, r.application_date,
       r.hire_date, r.source, r.stage, r.recruiter,
       d.department_name AS department,
       CASE WHEN r.stage = 'Hired' THEN 1 ELSE 0 END AS hired_candidate,
       julianday(r.hire_date) - julianday(r.application_date) AS time_to_hire_days
FROM recruitment r
LEFT JOIN departments d ON d.department_id = r.department_id;

DROP VIEW IF EXISTS vw_Workforce_Health;
CREATE VIEW vw_Workforce_Health AS
SELECT d.department_name AS department,
       COUNT(e.employee_id) AS workforce_count,
       SUM(CASE WHEN e.employment_status = 'Active' THEN 1 ELSE 0 END) AS active_headcount,
       ROUND(100.0 * SUM(CASE WHEN e.employment_status <> 'Active' THEN 1 ELSE 0 END) / COUNT(e.employee_id), 2) AS attrition_rate,
       ROUND(AVG(e.salary), 2) AS average_salary,
       ROUND(AVG(e.tenure_years), 2) AS average_tenure_years,
       ROUND(AVG(e.experience_years), 2) AS average_experience_years,
       COUNT(DISTINCT p.employee_id) AS promoted_employees
FROM departments d
LEFT JOIN employees e ON e.department_id = d.department_id
LEFT JOIN promotions p ON p.employee_id = e.employee_id
GROUP BY d.department_name;

-- Compatibility views retained for existing reports.
DROP VIEW IF EXISTS vw_powerbi_employee_fact;
CREATE VIEW vw_powerbi_employee_fact AS
SELECT e.employee_id, e.gender, e.job_title, e.location, e.hire_date, e.salary,
       e.experience_years, e.tenure_years, e.employment_status,
       d.department_name, m.manager_name, p.rating, p.potential_rating,
       a.attendance_rate, a.absence_days
FROM employees e
JOIN departments d ON d.department_id = e.department_id
LEFT JOIN managers m ON m.manager_id = e.manager_id
LEFT JOIN performance p ON p.employee_id = e.employee_id
LEFT JOIN attendance a ON a.employee_id = e.employee_id;
DROP VIEW IF EXISTS vw_powerbi_recruitment_funnel;
CREATE VIEW vw_powerbi_recruitment_funnel AS SELECT * FROM vw_Recruitment;
DROP VIEW IF EXISTS vw_powerbi_attrition;
CREATE VIEW vw_powerbi_attrition AS SELECT * FROM vw_Attrition;
DROP VIEW IF EXISTS vw_powerbi_monthly_hiring;
CREATE VIEW vw_powerbi_monthly_hiring AS SELECT hire_month AS month, department, COUNT(*) AS hires FROM vw_Hiring GROUP BY 1, 2;
