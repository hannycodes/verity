"""Download the Day 1 English dataset and verify its checksums.

Usage (from the project root):
    python scripts/download_datasets.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.data.download import download_dataset  # noqa: E402


def main() -> int:
    manifest = download_dataset()
    print(f"Dataset: {manifest['repo_id']} @ {manifest['revision'][:12]}")
    for item in manifest["files"]:
        print(f"  {item['file']:<12} {item['status']:<24} sha256={item['sha256'][:16]}...")
    print("All files verified against the pinned SHA-256 hashes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
