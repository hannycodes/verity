"""Clean the English data and train one simple model for each language.

Model: CountVectorizer (bag of words) + MultinomialNB (Naive Bayes).

English:
  - Read train and validation only. Never load or touch test.
  - Remove ordinary chat / short greeting rows (normal conversation) from the
    Safe class.
  - Save the cleaned rows to data/processed/scam_shield_sms/english_clean.csv.
  - Fit on train and check accuracy on validation.

Amharic:
  - Read train and validation only from the cleaned Amharic file.
  - Remove personal chat rows from ham (only service notices stay as ham).
  - Map ham to safe and split spam into spam and scam with a keyword rule
    (see src/verity/amharic/weak_labels.py).
  - Fit on train and check accuracy on validation.

Outputs:
  models/final/english_naive_bayes.joblib
  models/amharic/amharic_naive_bayes.joblib
  reports/model_report.json
  reports/model_report.md

Usage:
    python scripts/train_simple_models.py
"""

from __future__ import annotations

import json
import sys
import time
from datetime import date
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.amharic.dataset import cleaned_csv_path  # noqa: E402
from verity.amharic.weak_labels import three_class_label  # noqa: E402
from verity.config import MODELS_DIR, PROCESSED_DIR, RAW_DIR, REPORTS_DIR  # noqa: E402
from verity.preprocessing.smalltalk import (  # noqa: E402
    is_amharic_normal_conversation,
    is_normal_conversation,
)
from verity.preprocessing.text import normalize_text  # noqa: E402

EN_RAW = RAW_DIR / "scam_shield_sms"
EN_CLEAN = PROCESSED_DIR / "scam_shield_sms" / "english_clean.csv"
AM_CLEAN = PROCESSED_DIR / "amharic_zenodo" / "amharic_clean_train_val.csv"
EN_MODEL = MODELS_DIR / "final" / "english_naive_bayes.joblib"
AM_MODEL = MODELS_DIR / "amharic" / "amharic_naive_bayes.joblib"

LABELS_EN = ["safe", "spam", "scam"]
LABELS_AM = ["safe", "spam", "scam"]


def make_model() -> Pipeline:
    """Return the simple bag-of-words + Naive Bayes pipeline."""
    vectorizer = CountVectorizer(
        lowercase=True,
        ngram_range=(1, 1),
        min_df=2,
        max_features=30_000,
        dtype="float32",
    )
    return Pipeline([("features", vectorizer), ("clf", MultinomialNB(alpha=1.0))])


def score(y_true, y_pred, labels: list[str]) -> dict:
    """Return accuracy, per-class scores, and a confusion matrix."""
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average=None, zero_division=0
    )
    per_class = [
        {
            "label": label,
            "precision": round(float(p), 3),
            "recall": round(float(r), 3),
            "f1": round(float(f), 3),
            "support": int(s),
        }
        for label, p, r, f, s in zip(labels, precision, recall, f1, support)
    ]
    return {
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "per_class": per_class,
        "confusion_matrix": {
            "labels": labels,
            "matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
        },
    }


def clean_english() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Load train and val, remove normal conversation rows, and save a clean copy."""
    parts = {}
    removed = {}
    counts = {}
    for split in ("train", "val"):
        frame = pd.read_csv(EN_RAW / f"{split}.csv", keep_default_na=False)
        mask = [
            is_normal_conversation(label, family, text)
            for label, family, text in zip(frame["label"], frame["family"], frame["text"])
        ]
        keep = [not value for value in mask]
        removed[split] = int(sum(mask))
        counts[split] = {
            "before": int(len(frame)),
            "removed_normal_conversation": removed[split],
            "after": int(sum(keep)),
            "labels_after": {
                str(k): int(v) for k, v in frame.loc[keep, "label"].value_counts().items()
            },
        }
        parts[split] = frame.loc[keep].copy()
        parts[split]["split"] = split

    EN_CLEAN.parent.mkdir(parents=True, exist_ok=True)
    pd.concat([parts["train"], parts["val"]], ignore_index=True).to_csv(
        EN_CLEAN, index=False
    )
    return parts["train"], parts["val"], {"counts": counts, "removed": removed}


def clean_amharic() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Read train and val, remove personal chat rows from ham, and save a clean copy."""
    chunks = pd.read_csv(
        cleaned_csv_path(),
        usecols=["label", "message", "split"],
        keep_default_na=False,
        dtype=str,
        chunksize=256,
    )
    kept = [part[part["split"].isin(["train", "val"])] for part in chunks]
    rows = pd.concat([part for part in kept if not part.empty], ignore_index=True)
    if "test" in set(rows["split"]):
        raise RuntimeError("Test rows must not be kept for the model build.")

    mask = [
        is_amharic_normal_conversation(label, message)
        for label, message in zip(rows["label"], rows["message"])
    ]
    keep = [not value for value in mask]
    counts = {}
    for split in ("train", "val"):
        in_split = rows["split"] == split
        counts[split] = {
            "before": int(in_split.sum()),
            "removed_normal_conversation": int((in_split & pd.Series(mask)).sum()),
            "after": int((in_split & pd.Series(keep)).sum()),
            "labels_after": {
                str(k): int(v)
                for k, v in rows.loc[in_split & pd.Series(keep), "label"].value_counts().items()
            },
        }

    clean = rows.loc[keep].reset_index(drop=True)
    clean["label"] = [
        three_class_label(label, message)
        for label, message in zip(clean["label"], clean["message"])
    ]
    label_counts = {
        split: {
            str(k): int(v)
            for k, v in clean.loc[clean["split"] == split, "label"].value_counts().items()
        }
        for split in ("train", "val")
    }
    AM_CLEAN.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(AM_CLEAN, index=False)
    return (
        clean[clean["split"] == "train"].reset_index(drop=True),
        clean[clean["split"] == "val"].reset_index(drop=True),
        {
            "counts": counts,
            "label_counts": label_counts,
            "removed": {s: counts[s]["removed_normal_conversation"] for s in counts},
        },
    )


def main() -> int:
    started = time.perf_counter()
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    train_en, val_en, clean_info = clean_english()
    x_train_en = [normalize_text(text, "en") for text in train_en["text"]]
    x_val_en = [normalize_text(text, "en") for text in val_en["text"]]
    model_en = make_model().fit(x_train_en, train_en["label"].to_numpy())
    en_metrics = score(val_en["label"], model_en.predict(x_val_en), LABELS_EN)
    EN_MODEL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model_en, EN_MODEL)

    train_am, val_am, am_clean_info = clean_amharic()
    x_train_am = [normalize_text(text, "am") for text in train_am["message"]]
    x_val_am = [normalize_text(text, "am") for text in val_am["message"]]
    model_am = make_model().fit(x_train_am, train_am["label"].to_numpy())
    am_metrics = score(val_am["label"], model_am.predict(x_val_am), LABELS_AM)
    AM_MODEL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model_am, AM_MODEL)

    report = {
        "generated_on": str(date.today()),
        "model": "CountVectorizer (bag of words, single words) + MultinomialNB (Naive Bayes)",
        "training_split": "train only",
        "test_split_used": False,
        "english": {
            "dataset": "Scam Shield 2.0.0 (CC BY 4.0)",
            "cleaning": clean_info["counts"],
            "clean_file": str(EN_CLEAN.relative_to(ROOT)),
            "training_rows": int(len(train_en)),
            "validation_rows": int(len(val_en)),
            "validation": en_metrics,
            "model_file": str(EN_MODEL.relative_to(ROOT)),
        },
        "amharic": {
            "dataset": "Amharic Phishing Dataset for Ethiopian Fintech Context (CC BY 4.0, Zenodo 10.5281/zenodo.15300349)",
            "cleaning": am_clean_info["counts"],
            "clean_file": str(AM_CLEAN.relative_to(ROOT)),
            "training_rows": int(len(train_am)),
            "validation_rows": int(len(val_am)),
            "validation": am_metrics,
            "model_file": str(AM_MODEL.relative_to(ROOT)),
            "label_note": (
                "ham -> safe. The original spam label was split into spam and scam "
                "with the keyword rule in src/verity/amharic/weak_labels.py. "
                "Prize, lottery, and donation wording alone stays spam. "
                "These are rule-based weak labels, not human scam labels."
            ),
        },
    }
    (REPORTS_DIR / "model_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    def table(metrics: dict) -> str:
        rows = "\n".join(
            f"| {c['label']} | {c['precision']:.3f} | {c['recall']:.3f} | {c['f1']:.3f} | {c['support']} |"
            for c in metrics["per_class"]
        )
        return (
            "| Label | Precision | Recall | F1 | Messages |\n|---|---|---|---|---|\n"
            + rows
        )

    en_scam = next(c for c in en_metrics["per_class"] if c["label"] == "scam")
    markdown = f"""# Verity model report

Generated on {report['generated_on']}.

## What the model is

A simple **Naive Bayes** spam filter on **word counts** (bag of words).
It counts each word in a message. Then it compares the word counts with the
words seen for each label during training and picks the most likely label.
No TF-IDF and no support vector machine are used.

## Label meanings

| Label | Meaning |
|---|---|
| Safe | A normal or legitimate message (receipts, OTP codes, bank alerts, work mail, personal mail). |
| Spam | An unwanted promotion or advertisement. Not always fraud. |
| Scam | A message that tries to trick you for money, passwords, or personal details. |

For Amharic, the dataset calls normal messages **ham**. Training maps ham to
**Safe** and splits the original **spam** label into **Spam** and **Scam** with
a keyword rule (see `src/verity/amharic/weak_labels.py`). These are rule-based
weak labels, not human scam labels.

## English data cleanup (normal conversation removed)

Rows labelled Safe that are ordinary chat or short greeting/small-talk messages
(for example "how are you") were removed from training and validation. Service
messages and work/personal mail stay as Safe examples.

| Split | Before | Removed (normal conversation) | After |
|---|---:|---:|---:|
| Train | {clean_info['counts']['train']['before']:,} | {clean_info['counts']['train']['removed_normal_conversation']:,} | {clean_info['counts']['train']['after']:,} |
| Validation | {clean_info['counts']['val']['before']:,} | {clean_info['counts']['val']['removed_normal_conversation']:,} | {clean_info['counts']['val']['after']:,} |

The clean copy is saved at `{report['english']['clean_file']}`. The test split is
never loaded, changed, or scored by this script.

## English validation result

Messages: {en_metrics['n']:,}. Accuracy: **{en_metrics['accuracy']:.1%}**.

{table(en_metrics)}

The model caught **{en_scam['recall']:.1%}** of scam messages in validation.

## Amharic data cleanup (personal chat removed)

Rows labelled ham that are personal chat (for example greetings, lunch plans,
family talk) were removed from training and validation. Service notices (bank
alerts, delivery orders, reminders, receipts) stay as ham examples. The test
split is never loaded or changed by this script.

| Split | Before | Removed (personal chat) | After |
|---|---:|---:|---:|
| Train | {am_clean_info['counts']['train']['before']:,} | {am_clean_info['counts']['train']['removed_normal_conversation']:,} | {am_clean_info['counts']['train']['after']:,} |
| Validation | {am_clean_info['counts']['val']['before']:,} | {am_clean_info['counts']['val']['removed_normal_conversation']:,} | {am_clean_info['counts']['val']['after']:,} |

The clean copy is saved at `{report['amharic']['clean_file']}`.

## Amharic validation result

Messages: {am_metrics['n']:,}. Accuracy: **{am_metrics['accuracy']:.1%}**.

{table(am_metrics)}

Amharic training labels: train {am_clean_info['label_counts']['train']};
validation {am_clean_info['label_counts']['val']}.

The Zenodo dataset has two labels only. The scam and spam labels are split from
the original spam label with a keyword rule, so validation is scored against
these weak labels, not human scam labels. Prize, lottery, and donation wording
alone stays Spam, because many real promotions use those words. After the
cleanup, validation has only {am_metrics['per_class'][0]['support']} safe
messages. The score is not meaningful with so few safe rows.

## Limits

- A label is a warning sign, not proof of fraud.
- The app never shows confidence percentages or probabilities.
- A legitimate message with links can be marked as spam or scam.
- A scam with few common words can be missed.
- Normal greetings in English and Amharic are handled by a small readable small-talk rule.
"""
    (REPORTS_DIR / "model_report.md").write_text(markdown, encoding="utf-8")

    print(f"English: train={len(train_en):,} val={len(val_en):,} acc={en_metrics['accuracy']:.4f}")
    print(f"Amharic: train={len(train_am):,} val={len(val_am):,} acc={am_metrics['accuracy']:.4f}")
    print(f"Saved {EN_MODEL} and {AM_MODEL}")
    print(f"Done in {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
