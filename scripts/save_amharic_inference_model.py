"""Save the approved Day 4 experimental Amharic model as a joblib artifact.

Why this script exists:
Day 4 selected and evaluated the Amharic TF-IDF + Linear SVM model in memory,
but it did not save the fitted pipeline. Day 5 needs a saved artifact so
inference uses saved models only. This script reconstructs that exact model:

  - same approved settings: word 1-2 (30k) + char_wb 3-5 (150k), min_df=2,
    LinearSVC(C=1.0, class_weight=None);
  - fit on the saved Day 4 train split only (1,069 rows);
  - checked against the stored Day 4 validation metrics only;
  - the frozen test split is never predicted or scored here.

No setting is tuned here. No English model, split, or result is touched.

Usage (from the project root):
    python scripts/save_amharic_inference_model.py
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.amharic.baselines import VECTORIZER_SETTINGS  # noqa: E402
from verity.amharic.cleaning import LABEL_ORDER  # noqa: E402
from verity.amharic.dataset import cleaned_csv_path  # noqa: E402
from verity.config import MODELS_DIR, REPORTS_DIR  # noqa: E402
from verity.evaluation.metrics import compute_metrics  # noqa: E402
from verity.models.baseline import make_vectorizer  # noqa: E402
from sklearn.svm import LinearSVC  # noqa: E402

OUT_DIR = MODELS_DIR / "amharic"
MODEL_PATH = OUT_DIR / "final_amharic.joblib"
MANIFEST_PATH = OUT_DIR / "model_manifest.json"


def _load_train_val_only(path: Path) -> pd.DataFrame:
    """Read only train and validation rows. Test rows are dropped before use."""
    chunks = pd.read_csv(
        path,
        usecols=["label", "message", "split"],
        keep_default_na=False,
        dtype=str,
        chunksize=256,
    )
    kept = []
    for chunk in chunks:
        part = chunk[chunk["split"].isin(["train", "val"])]
        if not part.empty:
            kept.append(part)
    rows = pd.concat(kept, ignore_index=True)
    if "test" in set(rows["split"]):
        raise RuntimeError("Test rows must not be kept for the model build.")
    return rows


def main() -> int:
    rows = _load_train_val_only(cleaned_csv_path())
    train = rows[rows["split"] == "train"].reset_index(drop=True)
    val = rows[rows["split"] == "val"].reset_index(drop=True)
    if len(train) != 1069 or len(val) != 233:
        raise RuntimeError(f"Unexpected Day 4 split sizes: train={len(train)}, val={len(val)}")

    vectorizer = make_vectorizer(**VECTORIZER_SETTINGS)
    x_train = vectorizer.fit_transform(train["message"].tolist())
    clf = LinearSVC(C=1.0, class_weight=None).fit(x_train, train["label"].to_numpy())
    pipeline = Pipeline([("features", vectorizer), ("clf", clf)])

    # Validation-only reproduction check against the stored Day 4 results.
    val_pred = pipeline.predict(val["message"].tolist())
    val_metrics = compute_metrics(val["label"].to_numpy(), val_pred, LABEL_ORDER)
    stored = json.loads((REPORTS_DIR / "day4" / "baseline_results.json").read_text(encoding="utf-8"))
    expected = stored["ml_baseline"]["validation"]
    checks = {
        "accuracy": val_metrics["accuracy"] == expected["accuracy"],
        "macro_precision": val_metrics["macro_precision"] == expected["macro_precision"],
        "macro_recall": val_metrics["macro_recall"] == expected["macro_recall"],
        "macro_f1": val_metrics["macro_f1"] == expected["macro_f1"],
        "confusion_matrix": val_metrics["confusion_matrix"]["matrix"] == expected["confusion_matrix"]["matrix"],
    }
    if not all(checks.values()):
        raise RuntimeError(f"Reconstructed model does not match stored Day 4 validation metrics: {checks}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)
    manifest = {
        "built_on": str(date.today()),
        "purpose": "Day 5 inference artifact for the approved experimental Amharic model.",
        "dataset": "amharic_zenodo (DOI 10.5281/zenodo.15300349)",
        "training_split": "train only",
        "training_rows": int(len(train)),
        "validation_rows_checked": int(len(val)),
        "test_split_used": False,
        "feature_settings": VECTORIZER_SETTINGS,
        "classifier": {"type": "LinearSVC", "C": 1.0, "class_weight": None},
        "classes": [str(c) for c in clf.classes_],
        "validation_metrics_checked": val_metrics,
        "matches_stored_day4_validation": checks,
        "model_file": MODEL_PATH.name,
        "note": (
            "Reconstructed with the exact approved Day 4 configuration because no joblib "
            "artifact was saved on Day 4. No tuning, no test evaluation, no change to "
            "English models, splits, or experiment results."
        ),
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(f"Saved {MODEL_PATH} ({MODEL_PATH.stat().st_size} bytes)")
    print(f"Classes: {manifest['classes']}")
    print(
        "Validation check: "
        f"acc={val_metrics['accuracy']:.4f} macro_f1={val_metrics['macro_f1']:.4f} "
        f"matches stored Day 4 validation={all(checks.values())}"
    )
    print("Test split was not predicted or scored.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
