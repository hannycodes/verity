"""Load and validate the pinned English dataset splits."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from verity.config import RAW_DIR

DATASET_ID = "scam_shield_sms"
SPLIT_NAMES = ("train", "val", "test")
EXPECTED_COLUMNS = ["text", "label", "family", "channel", "origin", "source"]
VALID_LABELS = ("safe", "scam", "spam")


def dataset_dir(dataset_id: str = DATASET_ID) -> Path:
    return RAW_DIR / dataset_id


def load_split(split: str, dataset_id: str = DATASET_ID) -> pd.DataFrame:
    """Read one split with text kept as plain strings."""
    if split not in SPLIT_NAMES:
        raise ValueError(f"Unknown split {split!r}. Expected one of {SPLIT_NAMES}.")
    path = dataset_dir(dataset_id) / f"{split}.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {path}. Run: python scripts/download_datasets.py"
        )
    df = pd.read_csv(path, keep_default_na=False)
    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError(f"Unexpected columns in {path}: {list(df.columns)}")
    unknown = set(df["label"]) - set(VALID_LABELS)
    if unknown:
        raise ValueError(f"Unknown labels in {path}: {sorted(unknown)}")
    return df


def load_all_splits(dataset_id: str = DATASET_ID) -> dict[str, pd.DataFrame]:
    """Load train, validation, and test splits."""
    return {name: load_split(name, dataset_id) for name in SPLIT_NAMES}
