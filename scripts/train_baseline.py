"""Train and evaluate the TF-IDF English baselines (Day 2).

Steps:
  1. Leakage audit of the author splits (kept unchanged) + split manifest.
  2. Normalize text with the shared preprocessing function.
  3. Fit the TF-IDF vectorizer once on the training split only.
  4. Tune a small grid on the validation split only.
  5. Evaluate the selected 3-class and binary (scam vs not_scam) models once on
     the real test split.
  6. Training-origin ablation with logistic regression (alpha=1.0): all train vs
     real-only vs written-or-translated-only. Each variant fits its own vectorizer
     and classifier on its training rows only.
  7. Save models, metrics, confusion matrices, errors, and a markdown report.

Usage:
    python scripts/train_baseline.py
"""

from __future__ import annotations

import json
import os
import platform
import sys
import time
from datetime import date
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.config import MODELS_DIR, REPORTS_DIR  # noqa: E402
from verity.data.audit import audit_splits, write_split_manifest  # noqa: E402
from verity.data.loading import DATASET_ID, load_all_splits  # noqa: E402
from verity.evaluation.metrics import compute_metrics  # noqa: E402
from verity.evaluation.report import build_baseline_report  # noqa: E402
from verity.models.baseline import (  # noqa: E402
    BINARY_LABELS,
    CANDIDATES,
    LABEL_ORDER,
    assemble_pipeline,
    candidate_key,
    make_classifier,
    make_vectorizer,
    param_name,
    to_binary_labels,
)
from verity.preprocessing.text import normalize_text  # noqa: E402

REPORT_DIR = REPORTS_DIR / "baseline"
MODEL_DIR = MODELS_DIR / "baseline"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def plot_confusion(cm: list[list[int]], labels: list[str], title: str, path: Path) -> None:
    cm_arr = np.asarray(cm)
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    im = ax.imshow(cm_arr, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels)
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("True label")
    ax.set_title(title)
    ax.grid(False)
    row_sums = cm_arr.sum(axis=1, keepdims=True)
    for i in range(cm_arr.shape[0]):
        for j in range(cm_arr.shape[1]):
            value = int(cm_arr[i, j])
            share = (value / float(row_sums[i, 0]) * 100) if row_sums[i, 0] else 0.0
            color = "white" if value > cm_arr.max() * 0.55 else "#111827"
            ax.text(j, i, f"{value:,}\n{share:.1f}%", ha="center", va="center", color=color, fontsize=9)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    started = time.perf_counter()
    splits = load_all_splits()
    train_df, val_df, test_df = splits["train"], splits["val"], splits["test"]

    text = {name: [normalize_text(t, "en") for t in df["text"]] for name, df in splits.items()}
    y3 = {name: df["label"].to_numpy() for name, df in splits.items()}
    yb = {name: to_binary_labels(df["label"]) for name, df in splits.items()}

    # 1. Leakage audit and split manifest
    print("[1/6] Auditing splits for leakage ...", flush=True)
    audit = audit_splits(splits)
    manifest = write_split_manifest(splits, DATASET_ID)
    (REPORT_DIR / "splits_audit.json").write_text(
        json.dumps({"audit": audit, "split_manifest": manifest}, indent=2), encoding="utf-8"
    )
    for pair, vals in audit["cross_split_overlap"].items():
        print(f"  overlap {pair}: exact={vals['exact']} normalized={vals['normalized']}", flush=True)
    for pair in ("val_vs_train", "test_vs_train"):
        info = audit["near_duplicate_check"][pair]
        print(f"  near-dup {pair}: max={info['max_similarity']} share>=0.90={info['share_at_or_above']['0.90']:.4f} ({info['count_at_or_above']['0.90']} rows)", flush=True)

    # 2. Fit the vectorizer once on train only, then transform val and test
    print("[2/6] Fitting TF-IDF vectorizer on the training split ...", flush=True)
    t0 = time.perf_counter()
    vectorizer = make_vectorizer()
    x_train = vectorizer.fit_transform(text["train"])
    x_val = vectorizer.transform(text["val"])
    x_test = vectorizer.transform(text["test"])
    vectorize_seconds = round(time.perf_counter() - t0, 1)
    print(f"  vectorized in {vectorize_seconds}s: train={x_train.shape}, val={x_val.shape}, test={x_test.shape}", flush=True)

    # 3. Tune on validation only. Classifiers are fit on train features only.
    print("[3/6] Tuning candidate baselines on the validation split ...", flush=True)
    grid_results = []
    fitted: dict[tuple[str, str], tuple[object, dict]] = {}
    for view, target, labels in (("3class", y3, LABEL_ORDER), ("binary", yb, BINARY_LABELS)):
        for kind, value in CANDIDATES:
            t0 = time.perf_counter()
            clf = make_classifier(kind, value)
            clf.fit(x_train, target["train"])
            fit_seconds = round(time.perf_counter() - t0, 1)
            val_metrics = compute_metrics(target["val"], clf.predict(x_val), labels)
            scam = next(c for c in val_metrics["per_class"] if c["label"] == "scam")
            key = candidate_key(kind, value)
            grid_results.append({
                "view": view,
                "model": kind,
                "param": f"{param_name(kind)}={value:g}",
                "param_value": value,
                "key": key,
                "fit_seconds": fit_seconds,
                "val_accuracy": val_metrics["accuracy"],
                "val_macro_f1": val_metrics["macro_f1"],
                "val_scam_precision": scam["precision"],
                "val_scam_recall": scam["recall"],
                "val_scam_f1": scam["f1"],
            })
            fitted[(view, key)] = (clf, val_metrics)
            print(f"  {view:>6} {key:<20} fit={fit_seconds:>5.1f}s  val macro_f1={val_metrics['macro_f1']:.4f}  scam recall={scam['recall']:.4f}  scam f1={scam['f1']:.4f}", flush=True)

    best = {}
    for view in ("3class", "binary"):
        rows = [r for r in grid_results if r["view"] == view]
        row = max(rows, key=lambda r: (r["val_macro_f1"], r["val_scam_f1"], -r["fit_seconds"]))
        clf, val_metrics = fitted[(view, row["key"])]
        best[view] = {"row": row, "clf": clf, "val_metrics": val_metrics}
        print(f"  selected {view}: {row['key']} (val macro_f1={row['val_macro_f1']:.4f})", flush=True)

    # 4. Final test evaluation (once, with the selected classifiers)
    print("[4/6] Evaluating selected models on the test split ...", flush=True)
    final = {}
    for view, labels in (("3class", LABEL_ORDER), ("binary", BINARY_LABELS)):
        clf = best[view]["clf"]
        key = best[view]["row"]["key"]
        target = y3 if view == "3class" else yb
        test_metrics = compute_metrics(target["test"], clf.predict(x_test), labels)
        final[view] = {"selected_key": key, "val": best[view]["val_metrics"], "test": test_metrics}
        print(f"  {view} test accuracy={test_metrics['accuracy']:.4f} macro_f1={test_metrics['macro_f1']:.4f}", flush=True)
        pipeline = assemble_pipeline(vectorizer, clf)
        joblib.dump(pipeline, MODEL_DIR / f"baseline_{view}_{key}.joblib")

    # 5. Training-origin ablation (3-class logistic regression, alpha=1.0)
    print("[5/6] Training-origin ablation (3-class, logreg alpha=1.0) ...", flush=True)
    train_text = np.asarray(text["train"], dtype=object)
    origin_masks = {
        "all_train": np.ones(len(train_df), dtype=bool),
        "real_only": (train_df["origin"] == "real").to_numpy(),
        "written_or_translated": (train_df["origin"] != "real").to_numpy(),
    }
    ablation = []
    for name, mask in origin_masks.items():
        t0 = time.perf_counter()
        if name == "all_train":
            vec_variant, x_tr_variant = vectorizer, x_train
            clf_variant, _ = fitted[("3class", "logreg_alpha1")]
        else:
            vec_variant = make_vectorizer()
            x_tr_variant = vec_variant.fit_transform(list(train_text[mask]))
            clf_variant = make_classifier("logreg", 1.0).fit(x_tr_variant, y3["train"][mask])
        fit_seconds = round(time.perf_counter() - t0, 1)
        x_val_variant = vec_variant.transform(text["val"])
        x_test_variant = vec_variant.transform(text["test"])
        val_m = compute_metrics(y3["val"], clf_variant.predict(x_val_variant), LABEL_ORDER)
        test_m = compute_metrics(y3["test"], clf_variant.predict(x_test_variant), LABEL_ORDER)
        scam_val = next(c for c in val_m["per_class"] if c["label"] == "scam")
        scam_test = next(c for c in test_m["per_class"] if c["label"] == "scam")
        ablation.append({
            "training_data": name,
            "rows": int(mask.sum()),
            "origin_counts": {k: int(v) for k, v in train_df.loc[mask, "origin"].value_counts().items()},
            "fit_seconds": fit_seconds,
            "val_accuracy": val_m["accuracy"],
            "val_macro_f1": val_m["macro_f1"],
            "val_scam_recall": scam_val["recall"],
            "test_accuracy": test_m["accuracy"],
            "test_macro_f1": test_m["macro_f1"],
            "test_scam_precision": scam_test["precision"],
            "test_scam_recall": scam_test["recall"],
            "test_scam_f1": scam_test["f1"],
            "test_per_class": test_m["per_class"],
        })
        print(f"  {name:<22} rows={mask.sum():>5} fit={fit_seconds:>5.1f}s  val macro_f1={val_m['macro_f1']:.4f}  test macro_f1={test_m['macro_f1']:.4f}  test scam recall={scam_test['recall']:.4f}", flush=True)

    # 6. Group breakdowns and errors for the selected 3-class model
    print("[6/6] Group breakdowns, error analysis, and reports ...", flush=True)
    test_pred = best["3class"]["clf"].predict(x_test)
    test_df = test_df.copy()
    test_df["predicted"] = test_pred
    test_df["correct"] = test_df["predicted"] == test_df["label"]
    test_df.to_csv(REPORT_DIR / "test_predictions_3class.csv", index=False)
    errors = test_df[~test_df["correct"]].copy()
    errors.to_csv(REPORT_DIR / "test_errors_3class.csv", index=False)

    per_source = {}
    for source in sorted(test_df["source"].unique()):
        sub = test_df[test_df["source"] == source]
        idx = sub.index
        m = compute_metrics(y3["test"][idx], test_pred[idx], LABEL_ORDER)
        per_source[str(source)] = {
            "n": m["n"], "accuracy": m["accuracy"], "macro_f1": m["macro_f1"],
            "label_counts": {k: int(v) for k, v in sub["label"].value_counts().items()},
        }
        print(f"  source {source:<12} n={m['n']:>4} accuracy={m['accuracy']:.4f} macro_f1={m['macro_f1']:.4f}", flush=True)

    per_channel = {}
    for channel in sorted(test_df["channel"].unique()):
        sub = test_df[test_df["channel"] == channel]
        idx = sub.index
        m = compute_metrics(y3["test"][idx], test_pred[idx], LABEL_ORDER)
        per_channel[str(channel)] = {"n": m["n"], "accuracy": m["accuracy"], "macro_f1": m["macro_f1"]}
        print(f"  channel {channel:<6} n={m['n']:>4} accuracy={m['accuracy']:.4f} macro_f1={m['macro_f1']:.4f}", flush=True)

    plot_confusion(
        final["3class"]["test"]["confusion_matrix"]["matrix"], LABEL_ORDER,
        f"TF-IDF baseline ({final['3class']['selected_key']}) - test, 3-class",
        REPORT_DIR / "confusion_matrix_test_3class.png",
    )
    plot_confusion(
        final["binary"]["test"]["confusion_matrix"]["matrix"], BINARY_LABELS,
        f"TF-IDF baseline ({final['binary']['selected_key']}) - test, binary",
        REPORT_DIR / "confusion_matrix_test_binary.png",
    )

    summary = {
        "generated_on": str(date.today()),
        "dataset": "scam_shield_sms",
        "dataset_revision": "596ea9aab799041e8629e77b22e43909c008bc36",
        "environment": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scikit_learn": sklearn.__version__,
            "cpu_count": os.cpu_count(),
            "device": "CPU only",
        },
        "setup": {
            "preprocessing": "normalize_text(en): NFKC, lowercase, collapse whitespace; mask tokens kept",
            "features": "TF-IDF word 1-2 grams (max 30,000) + char_wb 3-5 grams (max 150,000), min_df=2, sublinear_tf, fit on train only",
            "vectorize_seconds": vectorize_seconds,
            "selection": "Highest validation macro F1 (tie-break: validation scam F1, then faster fit)",
            "candidates": [{"model": k, "param": f"{param_name(k)}={v:g}"} for k, v in CANDIDATES],
            "test_used_for": "Post-selection uses only: final evaluation of the selected 3-class and binary models; diagnostic training-origin ablation (all_train, real_only, written_or_translated); error analysis and per-source/per-channel breakdowns for the selected 3-class model; and split leakage audit on text. No model selection used test metrics.",
        },
        "splits_audit": audit,
        "grid_results": grid_results,
        "final": final,
        "origin_ablation_test": ablation,
        "test_per_source": per_source,
        "test_per_channel": per_channel,
        "test_label_counts": {k: int(v) for k, v in test_df["label"].value_counts().items()},
        "test_origin_counts": {k: int(v) for k, v in test_df["origin"].value_counts().items()},
        "test_prediction_counts": {k: int(v) for k, v in pd.Series(test_pred).value_counts().items()},
        "n_test_errors": int(len(errors)),
    }
    (REPORT_DIR / "baseline_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    pd.DataFrame(grid_results).to_csv(REPORT_DIR / "validation_grid.csv", index=False)
    pd.DataFrame([{k: v for k, v in row.items() if k not in ("origin_counts", "test_per_class")} for row in ablation]).to_csv(
        REPORT_DIR / "origin_ablation.csv", index=False
    )

    # Markdown report (built from the saved summary; see src/verity/evaluation/report.py)
    report_md = build_baseline_report(summary)
    (REPORTS_DIR / "baseline_report.md").write_text(report_md, encoding="utf-8")

    print(f"Done in {time.perf_counter() - started:.1f}s")
    print("Report:", REPORTS_DIR / "baseline_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
