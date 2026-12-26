"""Classification metrics for Verity."""

from __future__ import annotations

from typing import Sequence

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support


def compute_metrics(
    y_true: Sequence,
    y_pred: Sequence,
    labels: Sequence,
) -> dict:
    """Return accuracy, macro and weighted F1, per-class scores, and a confusion matrix."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=list(labels), average=None, zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=list(labels))
    per_class = [
        {
            "label": str(label),
            "precision": round(float(p), 4),
            "recall": round(float(r), 4),
            "f1": round(float(f), 4),
            "support": int(s),
        }
        for label, p, r, f, s in zip(labels, precision, recall, f1, support)
    ]
    return {
        "n": int(len(y_true)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_precision": round(float(precision.mean()), 4),
        "macro_recall": round(float(recall.mean()), 4),
        "macro_f1": round(float(f1.mean()), 4),
        "weighted_f1": round(float(np.average(f1, weights=support)), 4),
        "per_class": per_class,
        "confusion_matrix": {"labels": [str(label) for label in labels], "matrix": cm.tolist()},
    }
