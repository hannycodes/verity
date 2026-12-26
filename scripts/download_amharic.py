"""Download and verify the Amharic Zenodo dataset (Day 4).

The untouched raw file goes to data/raw/amharic_zenodo/ (git-ignored).

Usage (from the project root):
    python scripts/download_amharic.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.amharic.dataset import download_amharic_dataset  # noqa: E402


def main() -> int:
    manifest = download_amharic_dataset()
    print(f"Dataset: {manifest['title']}")
    print(f"DOI: {manifest['doi']} | License: {manifest['license']}")
    item = manifest["file"]
    print(f"File: {item['name']} | {item['status']} | bytes={item['bytes']}")
    print(f"SHA-256: {item['sha256']}")
    print(f"MD5: {item['md5']}")
    print("Verified against the pinned hashes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
