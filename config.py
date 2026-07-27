"""Central application configuration."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    database_url: str = f"sqlite:///{BASE_DIR / 'database' / 'hr.db'}"
    data_dir: Path = BASE_DIR / "data"
    raw_dir: Path = data_dir / "raw"
    processed_dir: Path = data_dir / "processed"
    reports_dir: Path = BASE_DIR / "reports"
    charts_dir: Path = reports_dir / "charts"
    excel_dir: Path = reports_dir / "excel"
    pdf_dir: Path = reports_dir / "pdf"
    company_name: str = "Northstar Capital"
    fiscal_year: int = 2025
    environment: str = os.getenv("HCA_ENV", "development")
    log_level: str = os.getenv("HCA_LOG_LEVEL", "INFO")
    max_upload_mb: int = int(os.getenv("HCA_MAX_UPLOAD_MB", "50"))
    pii_masking_enabled: bool = os.getenv("HCA_MASK_PII", "true").lower() == "true"


SETTINGS = Settings()
for directory in (SETTINGS.raw_dir, SETTINGS.processed_dir, SETTINGS.charts_dir,
                  SETTINGS.excel_dir, SETTINGS.pdf_dir):
    directory.mkdir(parents=True, exist_ok=True)
