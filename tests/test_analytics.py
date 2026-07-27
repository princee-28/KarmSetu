import pandas as pd
from src.analytics import calculate_kpis
from src.cleaner import clean_employees
from src.validator import validate_employees


def sample() -> pd.DataFrame:
    return pd.DataFrame({"employee_id":["E1","E2"],"department":["engineering","Sales"],"salary":[100000,80000],"hire_date":["2020-01-01","2021-01-01"],"experience_years":[4,3],"manager_id":["M1","M2"],"employment_status":["Active","Exited"]})


def test_cleaner_normalizes_department():
    assert clean_employees(sample()).iloc[0].department == "Engineering"


def test_cleaner_preserves_full_technology_department_name():
    data = sample()
    data.loc[0, "department"] = "Technology"
    assert clean_employees(data).iloc[0].department == "Technology"


def test_validator_detects_duplicate_ids():
    report = validate_employees(pd.concat([sample(), sample().iloc[:1]], ignore_index=True))
    assert report.duplicate_employee_ids == 1


def test_kpis_calculate_attrition():
    data = clean_employees(sample()); data["tenure_years"] = [4,3]
    assert calculate_kpis(data)["attrition_rate"] == 50.0
