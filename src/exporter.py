"""Portable dataset exports."""
from __future__ import annotations
from pathlib import Path
import pandas as pd

def export_csv(frame: pd.DataFrame, path: Path) -> Path:
    frame.to_csv(path, index=False); return path
