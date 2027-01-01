"""Score the self-collected Amharic check set with the saved Amharic model.

This is a separate check only. The collected rows are never used for training.
Rows labeled 'check' (unconfirmed labels) are scored but left out of the match
count.

Label map for this check:
  collected safe  -> safe
  collected spam  -> spam
  collected scam  -> scam

Input : data/processed/collected/amharic_self_collected.csv
Output: data/processed/collected/amharic_self_collected_scored.csv
        reports/collected_check_amharic.md
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.inference.models import ModelStore  # noqa: E402
from verity.inference.predictor import predict_label  # noqa: E402
from verity.inference.preprocessing import normalize_message  # noqa: E402

SHEET = Path("data/processed/collected/amharic_self_collected.csv")
SCORED = Path("data/processed/collected/amharic_self_collected_scored.csv")
REPORT = Path("reports/collected_check_amharic.md")
MODEL_KEY = "am_naive_bayes"
LABEL_MAP = {"safe": "safe", "spam": "spam", "scam": "scam"}


def main() -> None:
    with SHEET.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    bundle = ModelStore().get(MODEL_KEY)
    labels = bundle.spec.expected_labels

    scored = []
    for row in rows:
        normalized = normalize_message(row["text"], "am")
        predicted = predict_label(bundle.pipeline, normalized, labels)
        proposed = row["label"]
        mapped = LABEL_MAP.get(proposed)
        scored.append({
            **row,
            "model_label": predicted,
            "mapped_label": mapped or "",
            "match": "" if mapped is None else ("yes" if predicted == mapped else "no"),
        })

    fields = list(rows[0].keys()) + ["model_label", "mapped_label", "match"]
    with SCORED.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(scored)

    checked = [r for r in scored if r["match"] in ("yes", "no")]
    unchecked = [r for r in scored if r["match"] == ""]
    matches = sum(1 for r in checked if r["match"] == "yes")
    total = len(checked)
    accuracy = matches / total if total else 0.0

    confusion = Counter((r["mapped_label"], r["model_label"]) for r in checked)
    true_counts = Counter(r["mapped_label"] for r in checked)
    per_class = {}
    for label in ("safe", "spam", "scam"):
        got = sum(1 for r in checked if r["mapped_label"] == label and r["match"] == "yes")
        per_class[label] = (got, true_counts.get(label, 0))

    lines = [
        "# Self-collected Amharic check set: saved model result",
        "",
        "This is a separate check only. The collected rows are not used for training.",
        "The test split and the training data were not loaded or changed.",
        "",
        f"- Model: saved Amharic Naive Bayes ({MODEL_KEY}), loaded from `models/amharic/amharic_naive_bayes.joblib`.",
        "- Text was normalized with the same Amharic cleanup as the app (`normalize_message`).",
        "- Links, names, phone numbers, and codes were already replaced with placeholders in the sheet.",
        "- Mapping for this check: collected safe -> safe; spam -> spam; scam -> scam.",
        f"- Rows scored: {len(scored)} unique messages.",
        f"- Rows with a confirmed label (safe/spam/scam): {total}.",
        f"- Rows with label `check` (unconfirmed): {len(unchecked)}. These are scored but not counted.",
        "",
        "## Result",
        "",
        f"**{matches} of {total} labels match ({accuracy * 100:.1f}%).**",
        "",
        "| Collected label -> model label | Messages | Correct |",
        "|---|---:|---:|",
        f"| safe -> safe | {per_class['safe'][1]} | {per_class['safe'][0]} |",
        f"| spam -> spam | {per_class['spam'][1]} | {per_class['spam'][0]} |",
        f"| scam -> scam | {per_class['scam'][1]} | {per_class['scam'][0]} |",
        "",
        "### Counts (rows = collected label, columns = model label)",
        "",
        "| Collected -> model | safe | spam | scam |",
        "|---|---:|---:|---:|",
        f"| safe | {confusion.get(('safe', 'safe'), 0)} | {confusion.get(('safe', 'spam'), 0)} | {confusion.get(('safe', 'scam'), 0)} |",
        f"| spam | {confusion.get(('spam', 'safe'), 0)} | {confusion.get(('spam', 'spam'), 0)} | {confusion.get(('spam', 'scam'), 0)} |",
        f"| scam | {confusion.get(('scam', 'safe'), 0)} | {confusion.get(('scam', 'spam'), 0)} | {confusion.get(('scam', 'scam'), 0)} |",
        "",
        "## Limits",
        "",
        "- The set is small and mostly ads (spam). It has few confirmed scams and few safe service messages.",
        "- The Amharic model was trained on the public Zenodo file, which is template-heavy and has only 38 safe training rows after cleanup.",
        "- The spam and scam labels in training come from keyword rules, so this check is not a test of human scam labels.",
        "- The labels in the sheet are proposed labels. They are not confirmed by a native speaker yet.",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")

    print(f"rows={len(scored)} checked={total} unchecked={len(unchecked)}")
    print(f"match={matches}/{total} ({accuracy * 100:.1f}%)")
    for label in ("safe", "spam", "scam"):
        print(f"  {label}: {per_class[label][0]}/{per_class[label][1]}")
    print(f"confusion: {dict(confusion)}")


if __name__ == "__main__":
    main()
