"""Utility helpers for loading local sample datasets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import List


def _sample_path() -> Path:
    return Path(__file__).resolve().parents[2] / "data" / "sample_items.json"


def load_sample_items() -> List[dict]:
    path = _sample_path()
    if not path.exists():
        raise FileNotFoundError(f"Sample dataset missing: {path}")
    with path.open("r", encoding="utf-8") as fp:
        return json.load(fp)
