"""Day 4: shortcut baselines and TF-IDF + Linear SVM for the Amharic experiment.

Runs, on the leakage-safe grouped split built by run_amharic_dataset.py:
  1. Majority-class baseline.
  2. Message-length-only baseline (threshold chosen on train only).
  3. URL-presence-only baseline.
  4. TF-IDF (word 1-2 + char 3-5) + Linear SVM. Settings chosen on validation only;
     the test split is used once for the selected model.
  5. Diagnostics: top word weights, slice accuracy, URL-masked/removed ablation.

No English data is loaded or evaluated. No transformer is trained.

Usage (from the project root):
    python scripts/run_amharic_baselines.py
"""

from __future__ import annotations

import json
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.amharic.baselines import (  # noqa: E402
    ML_GRID,
    VECTORIZER_SETTINGS,
    evaluate,
    fit_length_threshold,
    fit_selected_classifier,
    majority_label,
    model_diagnostics,
    predict_constant,
    predict_length,
    predict_url,
    run_ml_grid,
)
from verity.amharic.cleaning import (  # noqa: E402
    LABEL_ORDER,
    SPLIT_NAMES,
    load_cleaned_amharic,
    split_manifest,
)
from verity.config import REPORTS_DIR  # noqa: E402

OUT_DIR = REPORTS_DIR / "day4"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _summary(metrics: dict) -> dict:
    return {
        "accuracy": metrics["accuracy"],
        "macro_precision": metrics["macro_precision"],
        "macro_recall": metrics["macro_recall"],
        "macro_f1": metrics["macro_f1"],
        "weighted_f1": metrics["weighted_f1"],
        "per_class": metrics["per_class"],
        "confusion_matrix": metrics["confusion_matrix"],
        "n": metrics["n"],
    }


def main() -> int:
    started = time.perf_counter()
    df = load_cleaned_amharic()
    splits = {name: df[df["split"] == name].reset_index(drop=True) for name in SPLIT_NAMES}
    train, val, test = splits["train"], splits["val"], splits["test"]

    # Hard safety checks before any model is fit.
    for name, part in splits.items():
        if set(part["label"]) != set(LABEL_ORDER):
            raise RuntimeError(f"Split {name!r} does not contain both labels.")
    for a in SPLIT_NAMES:
        for b in SPLIT_NAMES:
            if a < b:
                if set(splits[a]["message"]) & set(splits[b]["message"]):
                    raise RuntimeError(f"Duplicate message across {a} and {b}.")
                if set(splits[a]["group_id"]) & set(splits[b]["group_id"]):
                    raise RuntimeError(f"Related-message group crosses {a} and {b}.")

    y_train = train["label"].to_numpy()
    y_val = val["label"].to_numpy()
    y_test = test["label"].to_numpy()
    train_texts = train["message"].tolist()
    val_texts = val["message"].tolist()
    test_texts = test["message"].tolist()

    # --- Heuristic baselines ---
    majority = majority_label(y_train)
    heuristic_results = {
        "majority": {
            "rule": "Predict the most frequent label in train.",
            "selected_label": majority,
            "validation": _summary(evaluate(y_val, predict_constant(len(val), majority))),
            "test": _summary(evaluate(y_test, predict_constant(len(test), majority))),
        }
    }

    length_threshold = fit_length_threshold(train_texts, y_train)
    heuristic_results["length_only"] = {
        "rule": "Predict spam when the normalized message has at least `threshold` characters; otherwise ham.",
        "threshold": length_threshold,
        "threshold_selection": "Chosen on train only (max train macro F1; ties to smaller threshold).",
        "validation": _summary(evaluate(y_val, predict_length(val_texts, length_threshold))),
        "test": _summary(evaluate(y_test, predict_length(test_texts, length_threshold))),
    }

    heuristic_results["url_only"] = {
        "rule": "Predict spam when the message contains a link or domain-like string; otherwise ham.",
        "validation": _summary(evaluate(y_val, predict_url(val_texts))),
        "test": _summary(evaluate(y_test, predict_url(test_texts))),
    }

    # --- ML baseline: TF-IDF + Linear SVM ---
    ml = run_ml_grid(train, val)
    vectorizer = ml["vectorizer"]
    clf = fit_selected_classifier(ml["x_train"], ml["y_train"], ml["selected"])
    val_pred = clf.predict(ml["x_val"])
    x_test = vectorizer.transform(test_texts)
    test_pred = clf.predict(x_test)
    val_metrics = evaluate(y_val, val_pred)
    test_metrics = evaluate(y_test, test_pred)

    diagnostics = model_diagnostics(
        vectorizer=vectorizer,
        clf=clf,
        selected=ml["selected"],
        train_df=train,
        val_df=val,
        test_df=test,
        val_pred=val_pred,
        test_pred=test_pred,
        length_threshold=length_threshold,
    )

    ml_block = {
        "vectorizer_settings": VECTORIZER_SETTINGS,
        "vectorize_seconds": ml["vectorize_seconds"],
        "grid": ml["grid"],
        "selection_rule": ml["selection_rule"],
        "selected": ml["selected"],
        "validation": _summary(val_metrics),
        "test": _summary(test_metrics),
        "fit_seconds_reported": "see grid rows",
    }

    payload = {
        "generated_on": str(date.today()),
        "dataset": "amharic_zenodo",
        "protocol": {
            "split": "Grouped, label-stratified split from run_amharic_dataset.py (seed 42).",
            "fitting": "Vectorizer and classifier fit on train only.",
            "model_selection": "Validation split only.",
            "test": "Used once for the selected ML model and for the fixed heuristic baselines.",
            "warning": (
                "Small dataset from one unknown-methodology source. Results are experimental "
                "and do not show real-world Amharic scam detection performance."
            ),
        },
        "split_counts": split_manifest(df)["splits"],
        "classifier": {"type": "LinearSVC", "grid": [f"C={c}, class_weight={w}" for c, w in ML_GRID]},
        "heuristic_baselines": heuristic_results,
        "ml_baseline": ml_block,
        "diagnostics": diagnostics,
    }
    (OUT_DIR / "baseline_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Flat CSV summaries for quick reading.
    grid_rows = pd.DataFrame(ml["grid"])
    grid_rows.to_csv(OUT_DIR / "ml_grid.csv", index=False, encoding="utf-8")

    summary_rows = []
    for name, block in heuristic_results.items():
        for split_name in ("validation", "test"):
            row = {"system": name, "split": split_name}
            row.update({k: v for k, v in block[split_name].items() if k not in ("per_class", "confusion_matrix")})
            summary_rows.append(row)
    for split_name, metrics in (("validation", val_metrics), ("test", test_metrics)):
        row = {"system": "tfidf_linear_svc", "split": split_name}
        row.update({k: v for k, v in _summary(metrics).items() if k not in ("per_class", "confusion_matrix")})
        summary_rows.append(row)
    pd.DataFrame(summary_rows).to_csv(OUT_DIR / "baseline_summary.csv", index=False, encoding="utf-8")

    print("=== Heuristic baselines (validation / test) ===")
    for name in ("majority", "length_only", "url_only"):
        b = heuristic_results[name]
        print(
            f"{name:>11}: val acc={b['validation']['accuracy']:.4f} macroF1={b['validation']['macro_f1']:.4f} | "
            f"test acc={b['test']['accuracy']:.4f} macroF1={b['test']['macro_f1']:.4f}"
        )
    print(f"  length threshold (train): {length_threshold} chars")
    print("=== ML grid (validation only) ===")
    for r in ml["grid"]:
        print(
            f"  C={r['C']:<4} class_weight={r['class_weight']:<8} acc={r['accuracy']:.4f} "
            f"macroF1={r['macro_f1']:.4f} spamF1={r['spam_f1']:.4f}"
        )
    print(f"Selected: {ml['selected']}")
    print(
        f"ML validation: acc={val_metrics['accuracy']:.4f} macroF1={val_metrics['macro_f1']:.4f} | "
        f"test: acc={test_metrics['accuracy']:.4f} macroF1={test_metrics['macro_f1']:.4f}"
    )
    print(f"Done in {time.perf_counter() - started:.1f}s")
    print(f"Saved {OUT_DIR / 'baseline_results.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
