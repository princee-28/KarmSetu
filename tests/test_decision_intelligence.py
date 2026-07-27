import pandas as pd

from src.decision_intelligence import evaluate_decisions


def test_decision_engine_generates_25_rule_based_recommendations(tmp_path):
    employees = pd.DataFrame({
        "employee_id": ["E1", "E2", "E3", "E4"], "department": ["Engineering", "Sales", "Finance", "Sales"],
        "salary": [150000, 80000, 140000, 75000], "employment_status": ["Active", "Exited", "Active", "Exited"],
        "gender": ["Female", "Male", "Female", "Male"], "tenure_years": [4, 1, 6, .5], "experience_years": [7, 2, 8, 1],
        "manager_id": ["M1", "M2", "M3", "M2"], "hire_date": ["2020-01-01", "2025-01-01", "2019-01-01", "2025-06-01"],
    })
    insights = evaluate_decisions(employees, tmp_path / "missing.db")
    assert len(insights) == 25
    assert set(insights.severity) <= {"Critical", "Warning", "Healthy"}
    assert insights.recommendation.notna().all()
