"""Chart factory used by reports and Streamlit."""
from __future__ import annotations
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px


def department_headcount_chart(departments: pd.DataFrame):
    return px.bar(departments, x="department", y="headcount", color="average_salary", title="Active Headcount by Department", template="plotly_dark")


def save_executive_charts(employees: pd.DataFrame, destination: Path) -> list[Path]:
    destination.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    charts = [(employees.groupby("department").size().sort_values(), "department_headcount", "Headcount by Department"), (employees.groupby("gender").size().sort_values(), "gender_diversity", "Gender Diversity")]
    for series, name, title in charts:
        fig, ax = plt.subplots(figsize=(9, 5)); series.plot(kind="bar", ax=ax, color="#27a0b8")
        ax.set_title(title); ax.set_ylabel("Employees"); plt.xticks(rotation=30, ha="right"); fig.tight_layout()
        path = destination / f"{name}.png"; fig.savefig(path, dpi=180); plt.close(fig); paths.append(path)
    return paths
