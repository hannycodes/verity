"""Day 4: audit, clean, group, and split the Amharic Zenodo dataset.

Steps:
  1. Read the untouched raw CSV (data/raw/amharic_zenodo/).
  2. Normalize text, remove exact duplicates, check label conflicts.
  3. Group related messages (template key + char n-gram similarity >= 0.65).
  4. Split whole groups into train/val/test, stratified by label (seed 42).
  5. Check that no duplicate, template, group, or near-duplicate crosses splits.
  6. Save the cleaned dataset and split, plus audit JSON to reports/day4/.

No English data is loaded. No model is trained here.

Usage (from the project root):
    python scripts/run_amharic_dataset.py
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.amharic.cleaning import (  # noqa: E402
    CLEANED_COLUMNS,
    SIMILARITY_THRESHOLD,
    SPLIT_FRACTIONS,
    SPLIT_SEED,
    assign_groups,
    canonicalize_raw,
    data_profile,
    grouped_stratified_split,
    leakage_audit,
    near_duplicate_pairs_table,
    raw_profile,
    split_manifest,
    threshold_sensitivity,
)
from verity.amharic.dataset import (  # noqa: E402
    DATASET_ID,
    DOI,
    LICENSE,
    MANIFEST_NAME,
    TITLE,
    cleaned_csv_path,
    load_raw_amharic,
    raw_dir,
    split_csv_path,
    splits_dir,
)
from verity.config import REPORTS_DIR  # noqa: E402

OUT_DIR = REPORTS_DIR / "day4"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main() -> int:
    raw_df = load_raw_amharic()
    manifest_path = raw_dir() / MANIFEST_NAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}

    raw_facts = raw_profile(raw_df)
    cleaned, cleaning_stats = canonicalize_raw(raw_df)
    grouped, sim = assign_groups(cleaned, threshold=SIMILARITY_THRESHOLD)

    sensitivity = threshold_sensitivity(sim, grouped["label"])
    split_df = grouped_stratified_split(grouped, seed=SPLIT_SEED, fractions=SPLIT_FRACTIONS)
    manifest_splits = split_manifest(split_df)
    leakage = leakage_audit(split_df, sim, SIMILARITY_THRESHOLD)
    profile = data_profile(split_df)

    template_counts = split_df["template_key"].value_counts()
    group_counts = split_df["group_id"].value_counts()
    group_labels = split_df.groupby("group_id")["label"].nunique()
    groups = {
        "group_count": int(group_counts.size),
        "largest_group": int(group_counts.max()),
        "mean_group_size": round(float(group_counts.mean()), 3),
        "size_distribution": {str(k): int(v) for k, v in group_counts.value_counts().sort_index().items()},
        "rows_in_multi_message_groups": int(group_counts[group_counts > 1].sum()),
        "mixed_label_groups": int((group_labels > 1).sum()),
        "template_keys_repeated_across_messages": int((template_counts > 1).sum()),
        "rows_with_repeated_template_key": int(template_counts[template_counts > 1].sum()),
        "grouping_rule": (
            f"Same masked template key (links -> <url>, digits -> <num>), or char_wb 3-5 "
            f"TF-IDF cosine similarity >= {SIMILARITY_THRESHOLD}, joined transitively. "
            "Text only; labels were not used for grouping."
        ),
    }

    # Save the cleaned dataset (git-ignored) and the split membership.
    out_cleaned = cleaned_csv_path()
    out_cleaned.parent.mkdir(parents=True, exist_ok=True)
    split_df[CLEANED_COLUMNS].to_csv(out_cleaned, index=False, encoding="utf-8")

    out_split = split_csv_path()
    splits_dir().mkdir(parents=True, exist_ok=True)
    split_df[["message_id", "label", "group_id", "split"]].to_csv(out_split, index=False, encoding="utf-8")

    pairs = near_duplicate_pairs_table(split_df, sim, SIMILARITY_THRESHOLD)
    pairs.to_csv(OUT_DIR / "near_duplicate_pairs.csv", index=False, encoding="utf-8")

    payload = {
        "generated_on": str(date.today()),
        "dataset": {
            "dataset_id": DATASET_ID,
            "title": TITLE,
            "doi": DOI,
            "license": LICENSE,
            "raw_file": manifest.get("file", {}),
            "raw_file_status": manifest.get("file", {}).get("status"),
            "note": "Raw file is stored unchanged under data/raw/amharic_zenodo/.",
        },
        "raw_profile": raw_facts,
        "cleaning_stats": cleaning_stats,
        "groups": groups,
        "similarity_threshold": SIMILARITY_THRESHOLD,
        "threshold_sensitivity": sensitivity,
        "split_manifest": manifest_splits,
        "split_seed": SPLIT_SEED,
        "grouped_near_duplicate_pairs_at_threshold": int(len(pairs)),
        "leakage_audit": leakage,
        "data_profile_after_cleaning": profile,
        "outputs": {
            "cleaned_dataset": out_cleaned.relative_to(ROOT).as_posix(),
            "split_file": out_split.relative_to(ROOT).as_posix(),
            "near_duplicate_pairs": "reports/day4/near_duplicate_pairs.csv",
        },
    }
    (OUT_DIR / "dataset_audit.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"Raw rows: {raw_facts['rows']} | labels: {raw_facts['label_counts']}")
    print(
        f"After cleaning: {cleaning_stats['cleaned_rows']} messages | labels: "
        f"{cleaning_stats['cleaned_label_counts']} | duplicate rows removed: "
        f"{cleaning_stats['duplicate_rows_removed']}"
    )
    print(
        f"Groups at threshold {SIMILARITY_THRESHOLD}: {groups['group_count']} "
        f"(largest {groups['largest_group']}; multi-message groups hold "
        f"{groups['rows_in_multi_message_groups']} rows; mixed-label groups: {groups['mixed_label_groups']})"
    )
    for name, info in manifest_splits["splits"].items():
        print(f"  {name}: {info['messages']} messages | {info['label_counts']} | {info['groups']} groups")
    print(
        "Leakage audit: duplicate/template/group overlaps all zero =",
        leakage["check_zero_for_duplicates_templates_groups"],
        "| cross-split pairs at/above threshold =",
        leakage["cross_split_near_duplicate_pairs"][f"{SIMILARITY_THRESHOLD:.2f}"],
        "| max cross-split similarity =",
        leakage["max_cross_split_similarity"],
    )
    print(f"Saved {out_cleaned}")
    print(f"Saved {out_split}")
    print(f"Saved {OUT_DIR / 'dataset_audit.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
