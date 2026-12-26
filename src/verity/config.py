"""Project paths and language configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CONFIGS_DIR = PROJECT_ROOT / "configs"
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SPLITS_DIR = DATA_DIR / "splits"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
DOCS_DIR = PROJECT_ROOT / "docs"


def load_languages() -> dict[str, Any]:
    """Load the language scope configuration (configs/languages.yaml)."""
    path = CONFIGS_DIR / "languages.yaml"
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def in_scope_language_codes() -> list[str]:
    """Return the language codes in the approved project scope."""
    return list(load_languages()["languages"].keys())
