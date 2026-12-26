"""Rebuild reports/baseline_report.md from reports/baseline/baseline_results.json.

Usage:
    python scripts/build_baseline_report.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.config import REPORTS_DIR  # noqa: E402
from verity.evaluation.report import build_baseline_report  # noqa: E402


def main() -> int:
    results_path = REPORTS_DIR / "baseline" / "baseline_results.json"
    if not results_path.exists():
        print(f"Missing {results_path}. Run scripts/train_baseline.py first.")
        return 1
    summary = json.loads(results_path.read_text(encoding="utf-8"))
    report_path = REPORTS_DIR / "baseline_report.md"
    report_path.write_text(build_baseline_report(summary), encoding="utf-8")
    print(f"Wrote {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
