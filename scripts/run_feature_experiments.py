"""Day 3 feature and class-weight experiments (validation split only).

Fits and compares a small fixed set of TF-IDF feature configurations with the
Day 2 selected linear SVM settings (3-class: C=1.0; binary: C=0.25), with and
without balanced class weights. Train is used for fitting. Validation is used
for comparison. The official test split is never loaded.

Usage:
    python scripts/run_feature_experiments.py
"""

from __future__ import annotations

import gc
import json
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.config import REPORTS_DIR  # noqa: E402
from verity.data.loading import load_development_splits  # noqa: E402
from verity.evaluation.metrics import compute_metrics  # noqa: E402
from verity.experiments.feature_configs import CLASS_WEIGHTS, FEATURE_CONFIGS  # noqa: E402
from verity.models.baseline import (  # noqa: E402
    BINARY_LABELS,
    LABEL_ORDER,
    SELECTED_3CLASS,
    SELECTED_BINARY,
    make_classifier,
    make_vectorizer,
    to_binary_labels,
)
from verity.preprocessing.text import normalize_text  # noqa: E402

OUT_DIR = REPORTS_DIR / "day3"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def metric_summary(m: dict) -> dict:
    scam = next(c for c in m["per_class"] if c["label"] == "scam")
    return {
        "accuracy": m["accuracy"],
        "macro_precision": m["macro_precision"],
        "macro_recall": m["macro_recall"],
        "macro_f1": m["macro_f1"],
        "weighted_f1": m["weighted_f1"],
        "scam_precision": scam["precision"],
        "scam_recall": scam["recall"],
        "scam_f1": scam["f1"],
    }


def main() -> int:
    started = time.perf_counter()
    splits = load_development_splits()  # train + val only; test is never loaded
    train_df, val_df = splits["train"], splits["val"]
    assert "test" not in splits
    x_text_train = [normalize_text(t, "en") for t in train_df["text"]]
    x_text_val = [normalize_text(t, "en") for t in val_df["text"]]
    y3_train, y3_val = train_df["label"].to_numpy(), val_df["label"].to_numpy()
    yb_train = to_binary_labels(y3_train)
    yb_val = to_binary_labels(y3_val)

    view_settings = {
        "3class": (y3_train, y3_val, LABEL_ORDER, SELECTED_3CLASS),
        "binary": (yb_train, yb_val, BINARY_LABELS, SELECTED_BINARY),
    }

    results = []
    partial_path = OUT_DIR / "feature_experiments_partial.jsonl"
    partial_path.write_text("", encoding="utf-8")
    for config in FEATURE_CONFIGS:
        cid = config["id"]
        print(f"[config {cid}] {config['description']}", flush=True)
        t0 = time.perf_counter()
        vectorizer = make_vectorizer(**config["vectorizer"])
        x_train = vectorizer.fit_transform(x_text_train)
        x_val = vectorizer.transform(x_text_val)
        vec_seconds = round(time.perf_counter() - t0, 1)
        feature_count = int(x_train.shape[1])
        print(f"  vectorized in {vec_seconds}s | features={feature_count:,} | nnz train={x_train.nnz:,}", flush=True)

        for class_weight in CLASS_WEIGHTS:
            for view, (y_tr, y_va, labels, (kind, value)) in view_settings.items():
                t0 = time.perf_counter()
                clf = make_classifier(kind, value, class_weight=class_weight)
                clf.fit(x_train, y_tr)
                fit_seconds = round(time.perf_counter() - t0, 1)
                metrics = compute_metrics(y_va, clf.predict(x_val), labels)
                summary = metric_summary(metrics)
                row = {
                    "config_id": cid,
                    "description": config["description"],
                    "vectorizer": {k: (list(v) if isinstance(v, tuple) else v) for k, v in config["vectorizer"].items()},
                    "feature_count": feature_count,
                    "vectorize_seconds": vec_seconds,
                    "view": view,
                    "classifier": f"{kind}({value:g})",
                    "class_weight": class_weight if class_weight else "none",
                    "fit_seconds": fit_seconds,
                    **summary,
                    "per_class": metrics["per_class"],
                    "confusion_matrix": metrics["confusion_matrix"],
                }
                results.append(row)
                with partial_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(row) + "\n")
                spam = next((c for c in metrics["per_class"] if c["label"] == "spam"), None)
                spam_text = f"spam R={spam['recall']:.3f}" if spam else ""
                print(
                    f"  {view:>6} cw={str(class_weight):<8} fit={fit_seconds:>5.1f}s "
                    f"acc={summary['accuracy']:.4f} macro_f1={summary['macro_f1']:.4f} "
                    f"scam P/R/F1={summary['scam_precision']:.3f}/{summary['scam_recall']:.3f}/{summary['scam_f1']:.3f} "
                    f"{spam_text}",
                    flush=True,
                )

        del x_train, x_val, vectorizer
        gc.collect()

    payload = {
        "generated_on": str(date.today()),
        "split_policy": "Official test split frozen. Train used for fitting; validation used for comparison only.",
        "validation_rows": int(len(val_df)),
        "validation_label_counts": {k: int(v) for k, v in val_df["label"].value_counts().items()},
        "fixed_classifiers": {"3class": f"linear_svc C={SELECTED_3CLASS[1]:g}", "binary": f"linear_svc C={SELECTED_BINARY[1]:g}"},
        "feature_configs": FEATURE_CONFIGS,
        "class_weights": [w if w else "none" for w in CLASS_WEIGHTS],
        "results": results,
    }
    (OUT_DIR / "feature_experiments.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    flat = pd.DataFrame([
        {k: v for k, v in r.items() if k not in ("per_class", "confusion_matrix", "vectorizer", "description")}
        for r in results
    ])
    flat.to_csv(OUT_DIR / "feature_experiments.csv", index=False)

    for view in ("3class", "binary"):
        rows = [r for r in results if r["view"] == view]
        best = max(rows, key=lambda r: (r["macro_f1"], r["scam_f1"]))
        print(f"\nBest validation {view}: {best['config_id']} | class_weight={best['class_weight']} | macro F1={best['macro_f1']:.4f}", flush=True)

    print(f"Done in {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
