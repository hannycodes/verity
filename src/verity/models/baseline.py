"""TF-IDF baselines and linear models for English scam detection.

Baseline: scikit-learn, no neural models. One pipeline contains the vectorizer
and the classifier, so training and inference share the same feature
extraction. Fit happens on training rows only.

Note on scikit-learn 1.10: LogisticRegression uses `alpha` (inverse
regularization strength) instead of the old `C`. alpha = 1 / C.

Day 3 change: make_vectorizer() and make_classifier() accept configuration
arguments for the validation-only experiments. Defaults are identical to the
Day 2 baseline.
"""

from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

LABEL_ORDER = ["safe", "spam", "scam"]
BINARY_LABELS = ["not_scam", "scam"]

# Day 2 classification settings tried on the validation split.
# ("model kind", parameter value); for logreg the value is alpha, for linear_svc it is C.
CANDIDATES: list[tuple[str, float]] = [
    ("logreg", 1.0),
    ("logreg", 0.25),
    ("linear_svc", 1.0),
    ("linear_svc", 0.25),
]

# Day 2 selected classifiers (chosen on validation only). Reused by Day 3 experiments.
SELECTED_3CLASS = ("linear_svc", 1.0)
SELECTED_BINARY = ("linear_svc", 0.25)


def param_name(kind: str) -> str:
    if kind == "logreg":
        return "alpha"
    if kind == "linear_svc":
        return "C"
    raise ValueError(f"Unknown classifier kind: {kind!r}")


def candidate_key(kind: str, value: float) -> str:
    return f"{kind}_{param_name(kind)}{value:g}"


def make_vectorizer(
    *,
    word_ngram: tuple[int, int] | None = (1, 2),
    char_ngram: tuple[int, int] | None = (3, 5),
    word_max_features: int | None = 30_000,
    char_max_features: int | None = 150_000,
    min_df: int = 2,
) -> FeatureUnion:
    """TF-IDF word and character features. Fit on training rows only.

    word_ngram=None removes the word block; char_ngram=None removes the
    character block. Defaults match the Day 2 baseline.
    """
    blocks = []
    if word_ngram is not None:
        blocks.append((
            "word",
            TfidfVectorizer(
                ngram_range=word_ngram,
                sublinear_tf=True,
                min_df=min_df,
                max_features=word_max_features,
                dtype=np.float32,
            ),
        ))
    if char_ngram is not None:
        blocks.append((
            "char",
            TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=char_ngram,
                sublinear_tf=True,
                min_df=min_df,
                max_features=char_max_features,
                dtype=np.float32,
            ),
        ))
    if not blocks:
        raise ValueError("At least one of word_ngram or char_ngram must be set.")
    return FeatureUnion(blocks)


def make_classifier(kind: str, value: float, class_weight: str | None = None):
    if kind == "logreg":
        return LogisticRegression(alpha=value, max_iter=2000, class_weight=class_weight)
    if kind == "linear_svc":
        return LinearSVC(C=value, class_weight=class_weight)
    raise ValueError(f"Unknown classifier kind: {kind!r}")


def make_pipeline(kind: str, value: float, class_weight: str | None = None) -> Pipeline:
    return Pipeline([
        ("features", make_vectorizer()),
        ("clf", make_classifier(kind, value, class_weight)),
    ])


def assemble_pipeline(vectorizer, classifier) -> Pipeline:
    """Build an inference pipeline from an already fitted vectorizer and classifier."""
    return Pipeline([("features", vectorizer), ("clf", classifier)])


def to_binary_labels(labels) -> np.ndarray:
    """Map safe and spam to not_scam, and scam to scam."""
    return np.where(np.asarray(labels) == "scam", "scam", "not_scam")
