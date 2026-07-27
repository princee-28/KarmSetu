from pathlib import Path

from src.workforce_planning import (PlanningInputs, save_simulation,
                                    scenario_comparison, simulate_workforce)


def inputs() -> PlanningInputs:
    return PlanningInputs(100, 24, 0.01, 100_000, 10_000, 0.04, 12)


def test_simulation_returns_one_row_per_month():
    forecast, summary = simulate_workforce(inputs())
    assert len(forecast) == 12
    assert summary.projected_headcount > 0
    assert summary.projected_payroll > 0


def test_scenario_comparison_contains_all_scenarios():
    comparison = scenario_comparison({"Scenario A": inputs(), "Scenario B": PlanningInputs(100, 50, .02, 100_000, 10_000, .04, 12)})
    assert set(comparison.scenario_name) == {"Scenario A", "Scenario B"}


def test_simulation_is_saved_to_sqlite(tmp_path: Path):
    _, summary = simulate_workforce(inputs(), "Test")
    simulation_id = save_simulation(inputs(), summary, tmp_path / "simulation.db")
    assert simulation_id == 1
