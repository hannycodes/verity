"""Download and verify the Scam Shield English dataset.

Source: https://huggingface.co/datasets/rasheq/scam-shield-sms
License: CC BY 4.0 (see data/raw/scam_shield_sms/README.md after download)
Revision is pinned to a commit hash so the data cannot change silently.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

from verity.config import RAW_DIR

DATASET_ID = "scam_shield_sms"
REPO_ID = "rasheq/scam-shield-sms"
REVISION = "596ea9aab799041e8629e77b22e43909c008bc36"
BASE_URL = f"https://huggingface.co/datasets/{REPO_ID}/resolve/{REVISION}"

# SHA-256 hashes recorded after the first verified download on 2026-12-26.
FILES: dict[str, dict[str, str]] = {
    "train.csv": {
        "sha256": "d4e2600013d8d42539c31329484891d4c598fb4c5c2e648bfa7a7402d9240250",
    },
    "val.csv": {
        "sha256": "87aa542c8bc1f487788c75821c18c2ca13c5751c5906e2891772d0d1b45c4af9",
    },
    "test.csv": {
        "sha256": "6cd0f4c8720e75f48ca3abbccd03237d33d9490665838c4dc8b6b81aafabd903",
    },
    "README.md": {
        "sha256": "fea33b9d7a12b7c49c5daa3ccb8f7d44e973a2ba6814ecf05a73f34a484fdf79",
    },
}

MANIFEST_NAME = "download_manifest.json"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(filename: str, expected_sha256: str, dest_dir: Path) -> dict:
    """Download one file if needed, then verify its SHA-256 hash."""
    target = dest_dir / filename
    if target.exists() and sha256_of(target) == expected_sha256:
        return {"file": filename, "status": "verified_existing", "sha256": expected_sha256}

    url = f"{BASE_URL}/{filename}"
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_target = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, tmp_target.open("wb") as out:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)

    actual = sha256_of(tmp_target)
    if actual != expected_sha256:
        tmp_target.unlink(missing_ok=True)
        raise RuntimeError(
            f"Hash mismatch for {filename}: expected {expected_sha256}, got {actual}. "
            "The file was not kept."
        )
    tmp_target.replace(target)
    return {"file": filename, "status": "downloaded_and_verified", "sha256": actual}


def download_dataset(dest_dir: Path | None = None) -> dict:
    """Download all dataset files into data/raw/scam_shield_sms and verify them."""
    dest = dest_dir or (RAW_DIR / DATASET_ID)
    dest.mkdir(parents=True, exist_ok=True)
    results = [download_file(name, info["sha256"], dest) for name, info in FILES.items()]
    manifest = {
        "dataset_id": DATASET_ID,
        "repo_id": REPO_ID,
        "revision": REVISION,
        "source_url": f"https://huggingface.co/datasets/{REPO_ID}",
        "license": "CC BY 4.0",
        "downloaded_on": "2026-12-26",
        "files": results,
    }
    (dest / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
