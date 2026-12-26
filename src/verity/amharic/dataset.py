"""Download, verify, and load the Amharic Zenodo dataset.

Source: https://zenodo.org/records/15300349
Title: Amharic Phishing Dataset for Ethiopian Fintech Context
Creator: Murad Tadesse (Addis Ababa University), published 2025-04-29, v1.0
License: CC BY 4.0

The raw file is kept unchanged under data/raw/amharic_zenodo/ (git-ignored).
The cleaned dataset goes to data/processed/amharic_zenodo/.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

from verity.config import PROCESSED_DIR, RAW_DIR, SPLITS_DIR
from verity.preprocessing.text import normalize_text

DATASET_ID = "amharic_zenodo"
ZENODO_RECORD_ID = "15300349"
DOI = "10.5281/zenodo.15300349"
CONCEPT_DOI = "10.5281/zenodo.15300348"
TITLE = "Amharic Phishing Dataset for Ethiopian Fintech Context"
CREATOR = "Murad Tadesse"
PUBLISHED = "2025-04-29"
VERSION = "1.0"
LICENSE = "CC BY 4.0"
RECORD_URL = f"https://zenodo.org/records/{ZENODO_RECORD_ID}"
RECORD_API_URL = f"https://zenodo.org/api/records/{ZENODO_RECORD_ID}"
FILE_NAME = "amharic_phishing.csv"
FILE_URL = f"https://zenodo.org/api/records/{ZENODO_RECORD_ID}/files/{FILE_NAME}/content"
MANIFEST_NAME = "download_manifest.json"
RECORD_JSON_NAME = "zenodo_record.json"

# Verified against the Zenodo API on 2026-12-26 (read-only check).
EXPECTED_SIZE = 428_137
EXPECTED_SHA256 = "1999d954f206ac68f5f32f20c60a78a579cd35f173a29e28813939994085ac5a"
EXPECTED_MD5 = "62aa89d572eb9b7df8e0c329844c26fe"

EXPECTED_COLUMNS = ["label", "message"]
VALID_LABELS = ("ham", "spam")


def raw_dir() -> Path:
    return RAW_DIR / DATASET_ID


def raw_csv_path() -> Path:
    return raw_dir() / FILE_NAME


def processed_dir() -> Path:
    return PROCESSED_DIR / DATASET_ID


def cleaned_csv_path() -> Path:
    return processed_dir() / "amharic_cleaned.csv"


def splits_dir() -> Path:
    return SPLITS_DIR / DATASET_ID


def split_csv_path() -> Path:
    return splits_dir() / "amharic_split.csv"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def md5_of(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(url: str, target: Path, timeout: int = 120) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_target = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=timeout) as response, tmp_target.open("wb") as out:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
    tmp_target.replace(target)


def download_amharic_dataset(dest_dir: Path | None = None) -> dict:
    """Download the raw CSV and record metadata, then verify size and checksums.

    An existing raw file is never overwritten when it has the pinned SHA-256.
    A mismatching existing file raises an error and stays untouched.
    """
    dest = dest_dir or raw_dir()
    dest.mkdir(parents=True, exist_ok=True)
    csv_path = dest / FILE_NAME
    record_path = dest / RECORD_JSON_NAME

    if csv_path.exists():
        actual = sha256_of(csv_path)
        if actual != EXPECTED_SHA256:
            raise RuntimeError(
                f"Existing {csv_path} has SHA-256 {actual}, expected {EXPECTED_SHA256}. "
                "It was left unchanged. Move it away before downloading again."
            )
        file_status = "verified_existing"
    else:
        tmp_path = csv_path.with_suffix(csv_path.suffix + ".part")
        _download(FILE_URL, tmp_path)
        size = tmp_path.stat().st_size
        actual = sha256_of(tmp_path)
        if size != EXPECTED_SIZE or actual != EXPECTED_SHA256:
            tmp_path.unlink(missing_ok=True)
            raise RuntimeError(
                f"Download check failed for {FILE_NAME}: size={size}, sha256={actual}. "
                "The file was not kept."
            )
        tmp_path.replace(csv_path)
        file_status = "downloaded_and_verified"

    if not record_path.exists():
        _download(RECORD_API_URL, record_path)

    actual_sha = sha256_of(csv_path)
    actual_md5 = md5_of(csv_path)
    actual_size = csv_path.stat().st_size
    if actual_md5 != EXPECTED_MD5:
        raise RuntimeError(f"MD5 mismatch for {FILE_NAME}: {actual_md5}, expected {EXPECTED_MD5}.")

    record = json.loads(record_path.read_text(encoding="utf-8"))
    meta = record.get("metadata", {})
    manifest = {
        "dataset_id": DATASET_ID,
        "title": TITLE,
        "doi": DOI,
        "concept_doi": CONCEPT_DOI,
        "creator": CREATOR,
        "published": PUBLISHED,
        "version": VERSION,
        "license": LICENSE,
        "source_url": RECORD_URL,
        "record_api_url": RECORD_API_URL,
        "file_url": FILE_URL,
        "downloaded_on": str(date.today()),
        "record_checked": {
            "record_id": record.get("id"),
            "doi": record.get("doi"),
            "license_id": (meta.get("license") or {}).get("id"),
            "access_right": meta.get("access_right"),
        },
        "file": {
            "name": FILE_NAME,
            "status": file_status,
            "bytes": actual_size,
            "sha256": actual_sha,
            "md5": actual_md5,
        },
    }
    (dest / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def load_raw_amharic(path: Path | None = None) -> pd.DataFrame:
    """Read the untouched raw CSV. Text stays a plain string."""
    path = path or raw_csv_path()
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run: python scripts/download_amharic.py")
    df = pd.read_csv(path, keep_default_na=False, dtype=str)
    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError(f"Unexpected columns in {path}: {list(df.columns)}")
    unknown = set(df["label"].astype(str)) - set(VALID_LABELS)
    if unknown:
        raise ValueError(f"Unknown labels in {path}: {sorted(unknown)}")
    return df


def prepare_message(text: object) -> str:
    """Amharic text normalization used by the experimental track.

    Amharic script is not lowercased. Latin parts are lowercased later by the
    TF-IDF vectorizer. No stopwords are removed.
    """
    return normalize_text(text, "am")
