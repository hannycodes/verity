"""Day 3 training-origin investigation (validation split only).

Revisits the Day 2 finding (real-only training beat all-train) using validation
data only, with the Day 2 selected linear SVM settings and the Day 2 baseline
features. Each variant fits its own vectorizer and classifiers on its own
training rows. The official test split is never loaded.

Usage:
    python scripts/run_origin_experiment.py
"""

from __future__ import annotations

import json
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.config import REPORTS_DIR  # noqa: E402
from verity.data.loading import load_development_splits  # noqa: E402
from verity.evaluation.metrics import compute_metrics  # noqa: E402
from verity.experiments.feature_configs import FEATURE_CONFIGS  # noqa: E402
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


def main() -> int:
    started = time.perf_counter()
    splits = load_development_splits()  # train + val only
    assert "test" not in splits
    train_df, val_df = splits["train"], splits["val"]

    train_text = np.asarray([normalize_text(t, "en") for t in train_df["text"]], dtype=object)
    val_text = [normalize_text(t, "en") for t in val_df["text"]]
    y3_train = train_df["label"].to_numpy()
    yb_train = to_binary_labels(y3_train)
    y3_val = val_df["label"].to_numpy()
    yb_val = to_binary_labels(y3_val)

    origin_masks = {
        "all_train": np.ones(len(train_df), dtype=bool),
        "real_only": (train_df["origin"] == "real").to_numpy(),
        "written_or_translated": (train_df["origin"] != "real").to_numpy(),
    }
    config = FEATURE_CONFIGS[0]  # baseline features; change controlled separately
    rows = []
    for name, mask in origin_masks.items():
        print(f"[origin {name}] rows={int(mask.sum())}", flush=True)
        t0 = time.perf_counter()
        vectorizer = make_vectorizer(**config["vectorizer"])
        x_train = vectorizer.fit_transform(list(train_text[mask]))
        x_val = vectorizer.transform(val_text)
        vec_seconds = round(time.perf_counter() - t0, 1)
        for view, y_tr, y_va, labels, (kind, value) in (
            ("3class", y3_train[mask], y3_val, LABEL_ORDER, SELECTED_3CLASS),
            ("binary", yb_train[mask], yb_val, BINARY_LABELS, SELECTED_BINARY),
        ):
            t0 = time.perf_counter()
            clf = make_classifier(kind, value, class_weight=None).fit(x_train, y_tr)
            fit_seconds = round(time.perf_counter() - t0, 1)
            metrics = compute_metrics(y_va, clf.predict(x_val), labels)
            scam = next(c for c in metrics["per_class"] if c["label"] == "scam")
            row = {
                "training_data": name,
                "rows": int(mask.sum()),
                "origin_counts": {k: int(v) for k, v in train_df.loc[mask, "origin"].value_counts().items()},
                "feature_config": config["id"],
                "classifier": f"{kind}({value:g})",
                "view": view,
                "vectorize_seconds": vec_seconds,
                "fit_seconds": fit_seconds,
                "accuracy": metrics["accuracy"],
                "macro_precision": metrics["macro_precision"],
                "macro_recall": metrics["macro_recall"],
                "macro_f1": metrics["macro_f1"],
                "weighted_f1": metrics["weighted_f1"],
                "scam_precision": scam["precision"],
                "scam_recall": scam["recall"],
                "scam_f1": scam["f1"],
                "per_class": metrics["per_class"],
                "confusion_matrix": metrics["confusion_matrix"],
            }
            rows.append(row)
            print(
                f"  {view:>6} vec={vec_seconds:>5.1f}s fit={fit_seconds:>5.1f}s acc={metrics['accuracy']:.4f} "
                f"macro_f1={metrics['macro_f1']:.4f} macro_P={metrics['macro_precision']:.4f} "
                f"macro_R={metrics['macro_recall']:.4f} scam P/R/F1={scam['precision']:.3f}/{scam['recall']:.3f}/{scam['f1']:.3f}",
                flush=True,
            )

    selected = {}
    for view in ("3class", "binary"):
        view_rows = [r for r in rows if r["view"] == view]
        best = max(view_rows, key=lambda r: (r["macro_f1"], r["scam_f1"], r["rows"]))
        selected[view] = {
            "training_data": best["training_data"],
            "validation_macro_f1": best["macro_f1"],
            "validation_scam_f1": best["scam_f1"],
        }
        print(f"Best validation origin for {view}: {best['training_data']} (macro F1={best['macro_f1']:.4f})", flush=True)

    payload = {
        "generated_on": str(date.today()),
        "split_policy": "Official test split frozen. Train used for fitting; validation used for comparison only.",
        "feature_config": config,
        "class_weight": "none",
        "classifiers": {"3class": f"linear_svc C={SELECTED_3CLASS[1]:g}", "binary": f"linear_svc C={SELECTED_BINARY[1]:g}"},
        "validation_rows": int(len(val_df)),
        "decision_rule": "Highest validation macro F1 (tie-break: validation scam F1, then more training rows).",
        "selected_by_validation": selected,
        "results": rows,
    }
    (OUT_DIR / "origin_experiment.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    pd.DataFrame([
        {k: v for k, v in r.items() if k not in ("per_class", "confusion_matrix", "origin_counts")}
        for r in rows
    ]).to_csv(OUT_DIR / "origin_experiment.csv", index=False)
    print(f"Done in {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
