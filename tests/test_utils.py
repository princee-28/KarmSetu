from src.utils import mask_employee_identifier


def test_employee_identifier_is_masked_for_executive_display():
    assert mask_employee_identifier("E001234") == "•••1234"
    assert mask_employee_identifier("E1") == "••••"
