"""TF-IDF baselines for English scam detection.

Baseline only: scikit-learn, no neural models. One pipeline contains the
vectorizer and the classifier, so training and inference share the exact same
feature extraction. Fit happens on the training split only.

Note on scikit-learn 1.10: LogisticRegression uses `alpha` (inverse
regularization strength) instead of the old `C`. alpha = 1 / C.
"""

from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

LABEL_ORDER = ["safe", "spam", "scam"]
BINARY_LABELS = ["not_scam", "scam"]

# Classification settings tried on the validation split.
# ("model kind", parameter value); for logreg the value is alpha, for linear_svc it is C.
CANDIDATES: list[tuple[str, float]] = [
    ("logreg", 1.0),
    ("logreg", 0.25),
    ("linear_svc", 1.0),
    ("linear_svc", 0.25),
]


def param_name(kind: str) -> str:
    if kind == "logreg":
        return "alpha"
    if kind == "linear_svc":
        return "C"
    raise ValueError(f"Unknown classifier kind: {kind!r}")


def candidate_key(kind: str, value: float) -> str:
    return f"{kind}_{param_name(kind)}{value:g}"


def make_vectorizer() -> FeatureUnion:
    """Word 1-2 grams plus character 3-5 grams, TF-IDF, fit on train only."""
    word = TfidfVectorizer(
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,
        max_features=30_000,
        dtype=np.float32,
    )
    char = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        sublinear_tf=True,
        min_df=2,
        max_features=150_000,
        dtype=np.float32,
    )
    return FeatureUnion([("word", word), ("char", char)])


def make_classifier(kind: str, value: float):
    if kind == "logreg":
        return LogisticRegression(alpha=value, max_iter=2000)
    if kind == "linear_svc":
        return LinearSVC(C=value)
    raise ValueError(f"Unknown classifier kind: {kind!r}")


def make_pipeline(kind: str, value: float) -> Pipeline:
    return Pipeline([("features", make_vectorizer()), ("clf", make_classifier(kind, value))])


def assemble_pipeline(vectorizer, classifier) -> Pipeline:
    """Build an inference pipeline from an already fitted vectorizer and classifier."""
    return Pipeline([("features", vectorizer), ("clf", classifier)])


def to_binary_labels(labels) -> np.ndarray:
    """Map safe and spam to not_scam, and scam to scam."""
    return np.where(np.asarray(labels) == "scam", "scam", "not_scam")
