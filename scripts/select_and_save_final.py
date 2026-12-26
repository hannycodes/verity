"""Select Day 3 final models using validation results only and save them.

Inputs:
  reports/day3/feature_experiments.json  (features x class weight)
  reports/day3/origin_experiment.json    (training origin)

Selection rule (per view, 3-class and binary):
  1. Best feature configuration and class weight: highest validation macro F1
     (tie-break: validation scam F1, then shorter fit time).
  2. Training origin: best validation macro F1 in the origin experiment
     (tie-break: validation scam F1, then more rows).
  3. Refit the chosen configuration on the chosen training rows, evaluate on
     validation, and save the pipeline.

The official test split is never loaded.

Usage:
    python scripts/select_and_save_final.py
"""

from __future__ import annotations

import json
import sys
import time
from datetime import date
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.config import MODELS_DIR, REPORTS_DIR  # noqa: E402
from verity.data.loading import load_development_splits  # noqa: E402
from verity.evaluation.metrics import compute_metrics  # noqa: E402
from verity.models.baseline import (  # noqa: E402
    BINARY_LABELS,
    LABEL_ORDER,
    SELECTED_3CLASS,
    SELECTED_BINARY,
    assemble_pipeline,
    make_classifier,
    make_vectorizer,
    to_binary_labels,
)
from verity.preprocessing.text import normalize_text  # noqa: E402

OUT_DIR = REPORTS_DIR / "day3"
FINAL_DIR = MODELS_DIR / "final"


def main() -> int:
    started = time.perf_counter()
    features = json.loads((OUT_DIR / "feature_experiments.json").read_text(encoding="utf-8"))
    origins = json.loads((OUT_DIR / "origin_experiment.json").read_text(encoding="utf-8"))
    configs = {c["id"]: c for c in features["feature_configs"]}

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

    decisions = {}
    for view, y_tr_all, y_va, labels in (
        ("3class", y3_train, y3_val, LABEL_ORDER),
        ("binary", yb_train, yb_val, BINARY_LABELS),
    ):
        candidates = [r for r in features["results"] if r["view"] == view]
        best_feat = max(candidates, key=lambda r: (r["macro_f1"], r["scam_f1"], -r["fit_seconds"]))
        config = configs[best_feat["config_id"]]
        class_weight = None if best_feat["class_weight"] == "none" else best_feat["class_weight"]

        origin_rows = [r for r in origins["results"] if r["view"] == view]
        best_origin = max(origin_rows, key=lambda r: (r["macro_f1"], r["scam_f1"], r["rows"]))
        origin_name = best_origin["training_data"]

        kind, value = SELECTED_3CLASS if view == "3class" else SELECTED_BINARY
        print(f"[{view}] config={config['id']} class_weight={class_weight} origin={origin_name}", flush=True)
        t0 = time.perf_counter()
        vectorizer = make_vectorizer(**{
            k: (tuple(v) if isinstance(v, list) else v) for k, v in config["vectorizer"].items()
        })
        x_train = vectorizer.fit_transform(list(train_text[origin_masks[origin_name]]))
        clf = make_classifier(kind, value, class_weight=class_weight).fit(x_train, y_tr_all[origin_masks[origin_name]])
        fit_seconds = round(time.perf_counter() - t0, 1)
        metrics = compute_metrics(y_va, clf.predict(vectorizer.transform(val_text)), labels)
        pipeline = assemble_pipeline(vectorizer, clf)
        FINAL_DIR.mkdir(parents=True, exist_ok=True)
        model_path = FINAL_DIR / f"final_{view}.joblib"
        joblib.dump(pipeline, model_path)

        decisions[view] = {
            "feature_config_id": config["id"],
            "description": config["description"],
            "vectorizer": config["vectorizer"],
            "class_weight": class_weight if class_weight else "none",
            "classifier": f"{kind}({value:g})",
            "training_origin": origin_name,
            "training_rows": int(origin_masks[origin_name].sum()),
            "training_origin_counts": {
                k: int(v) for k, v in train_df.loc[origin_masks[origin_name], "origin"].value_counts().items()
            },
            "fit_seconds": fit_seconds,
            "model_path": str(model_path.relative_to(ROOT)),
            "validation_metrics": metrics,
        }
        scam = next(c for c in metrics["per_class"] if c["label"] == "scam")
        print(
            f"  saved {model_path.name} | fit={fit_seconds}s | val acc={metrics['accuracy']:.4f} "
            f"macro_f1={metrics['macro_f1']:.4f} macro_P={metrics['macro_precision']:.4f} "
            f"macro_R={metrics['macro_recall']:.4f} scam P/R/F1={scam['precision']:.3f}/{scam['recall']:.3f}/{scam['f1']:.3f}",
            flush=True,
        )

    payload = {
        "generated_on": str(date.today()),
        "split_policy": "Selection and evaluation on validation only. Official test split not loaded. Day 2 test results stay as historical, unchanged.",
        "decision_rule": {
            "features_and_weight": "Highest validation macro F1 (tie-break: validation scam F1, then shorter fit time) from feature_experiments.json.",
            "training_origin": "Highest validation macro F1 (tie-break: validation scam F1, then more rows) from origin_experiment.json.",
        },
        "feature_experiment_candidates": {
            view: {
                r["config_id"]: {
                    "class_weight": r["class_weight"], "macro_f1": r["macro_f1"], "scam_f1": r["scam_f1"],
                }
                for r in features["results"] if r["view"] == view
            }
            for view in ("3class", "binary")
        },
        "origin_experiment_candidates": {
            view: {
                r["training_data"]: {"macro_f1": r["macro_f1"], "scam_f1": r["scam_f1"]}
                for r in origins["results"] if r["view"] == view
            }
            for view in ("3class", "binary")
        },
        "final_models": decisions,
    }
    (OUT_DIR / "final_model_selection.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Done in {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
