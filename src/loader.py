"""Multi-format HR data ingestion."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from config import SETTINGS
from src.utils import get_logger

LOGGER = get_logger(__name__)


def read_dataset(path: Path) -> pd.DataFrame:
    """Read a CSV, XLSX, or XLS HR extract with explicit failure context."""
    try:
        if not path.is_file():
            raise FileNotFoundError(path)
        if path.stat().st_size > SETTINGS.max_upload_mb * 1024 * 1024:
            raise ValueError(f"Dataset exceeds {SETTINGS.max_upload_mb} MB safety limit")
        suffix = path.suffix.lower()
        if suffix == ".csv":
            return pd.read_csv(path)
        if suffix in {".xlsx", ".xls"}:
            return pd.read_excel(path)
        raise ValueError(f"Unsupported file extension: {suffix}")
    except Exception as exc:
        raise RuntimeError(f"Could not load {path.name}: {exc}") from exc


def load_all(data_dir: Path) -> dict[str, pd.DataFrame]:
    files: Iterable[Path] = list(data_dir.glob("*.csv")) + list(data_dir.glob("*.xlsx"))
    datasets = {file.stem: read_dataset(file) for file in files}
    if "sample_hr_data" not in datasets:
        raise RuntimeError("Required employee master dataset 'sample_hr_data' was not found")
    LOGGER.info("Loaded %s source datasets", len(datasets))
    return datasets


def merge_employee_context(datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    employees = datasets.get("sample_hr_data", pd.DataFrame()).copy()
    payroll = datasets.get("payroll")
    attendance = datasets.get("attendance")
    if payroll is not None and not payroll.empty:
        employees = employees.merge(payroll, on="employee_id", how="left", suffixes=("", "_payroll"))
    if attendance is not None and not attendance.empty:
        aggregate = attendance.groupby("employee_id", as_index=False).agg(
            attendance_rate=("attendance_rate", "mean"), absence_days=("absence_days", "sum"))
        employees = employees.merge(aggregate, on="employee_id", how="left")
    return employees
