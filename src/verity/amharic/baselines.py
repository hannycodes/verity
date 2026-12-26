"""Shortcut baselines and TF-IDF + Linear SVM for the Amharic experiment (Day 4).

Evaluation protocol:
  - Fit vectorizers and classifiers on the train split only.
  - Choose model settings and the length threshold on train/validation only.
  - Use the test split once for the final numbers.

Metric helpers are shared with the English code; Amharic numbers are stored and
reported separately.
"""

from __future__ import annotations

import time
from collections import Counter

import numpy as np
from sklearn.metrics import accuracy_score, f1_score
from sklearn.svm import LinearSVC

from verity.amharic.cleaning import LABEL_ORDER, has_url, mask_urls
from verity.evaluation.metrics import compute_metrics
from verity.models.baseline import make_vectorizer

ML_GRID: list[tuple[float, str | None]] = [
    (0.25, None),
    (0.25, "balanced"),
    (1.0, None),
    (1.0, "balanced"),
    (4.0, None),
    (4.0, "balanced"),
]
VECTORIZER_SETTINGS = {
    "word_ngram": (1, 2),
    "char_ngram": (3, 5),
    "word_max_features": 30_000,
    "char_max_features": 150_000,
    "min_df": 2,
}


def _summary(metrics: dict) -> dict:
    spam = next(c for c in metrics["per_class"] if c["label"] == "spam")
    ham = next(c for c in metrics["per_class"] if c["label"] == "ham")
    return {
        "accuracy": metrics["accuracy"],
        "macro_precision": metrics["macro_precision"],
        "macro_recall": metrics["macro_recall"],
        "macro_f1": metrics["macro_f1"],
        "weighted_f1": metrics["weighted_f1"],
        "spam_precision": spam["precision"],
        "spam_recall": spam["recall"],
        "spam_f1": spam["f1"],
        "ham_precision": ham["precision"],
        "ham_recall": ham["recall"],
        "ham_f1": ham["f1"],
    }


def majority_label(train_labels) -> str:
    counts = Counter(np.asarray(train_labels).tolist())
    return sorted(counts, key=lambda label: (-counts[label], label))[0]


def predict_constant(n: int, label: str) -> np.ndarray:
    return np.array([label] * n, dtype=object)


def fit_length_threshold(train_texts, train_labels) -> int:
    """Pick a character-length threshold on the train split only.

    Rule: predict spam when length >= threshold. Maximize train macro F1.
    Ties go to the smaller threshold.
    """
    lengths = np.array([len(t) for t in train_texts])
    y = np.asarray(train_labels)
    best_key = None
    best_threshold = int(lengths.max()) + 1
    for threshold in sorted(set(lengths.tolist())):
        pred = np.where(lengths >= threshold, "spam", "ham")
        key = (
            f1_score(y, pred, labels=LABEL_ORDER, average="macro", zero_division=0),
            accuracy_score(y, pred),
        )
        if best_key is None or key > best_key or (key == best_key and threshold < best_threshold):
            best_key = key
            best_threshold = int(threshold)
    return best_threshold


def predict_length(texts, threshold: int) -> np.ndarray:
    lengths = np.array([len(t) for t in texts])
    return np.where(lengths >= threshold, "spam", "ham")


def predict_url(texts) -> np.ndarray:
    return np.where([has_url(t) for t in texts], "spam", "ham")


def evaluate(y_true, y_pred) -> dict:
    return compute_metrics(y_true, y_pred, LABEL_ORDER)


def run_ml_grid(train_df, val_df) -> dict:
    """Fit one vectorizer on train; compare C and class weights on validation."""
    t0 = time.perf_counter()
    vectorizer = make_vectorizer(**VECTORIZER_SETTINGS)
    x_train = vectorizer.fit_transform(train_df["message"].tolist())
    x_val = vectorizer.transform(val_df["message"].tolist())
    vectorize_seconds = round(time.perf_counter() - t0, 1)
    y_train = train_df["label"].to_numpy()
    y_val = val_df["label"].to_numpy()

    rows = []
    for c_value, class_weight in ML_GRID:
        t0 = time.perf_counter()
        clf = LinearSVC(C=c_value, class_weight=class_weight).fit(x_train, y_train)
        fit_seconds = round(time.perf_counter() - t0, 1)
        val_metrics = evaluate(y_val, clf.predict(x_val))
        row = {
            "C": c_value,
            "class_weight": class_weight if class_weight is not None else "none",
            "vectorize_seconds": vectorize_seconds,
            "fit_seconds": fit_seconds,
        }
        row.update(_summary(val_metrics))
        rows.append(row)

    # Selection rule: highest validation macro F1; then higher spam F1, smaller C,
    # then no class weight. Fixed before looking at test.
    best_row = max(
        rows,
        key=lambda r: (
            r["macro_f1"],
            r["spam_f1"],
            -r["C"],
            r["class_weight"] == "none",
        ),
    )
    selected = {"C": best_row["C"], "class_weight": None if best_row["class_weight"] == "none" else best_row["class_weight"]}
    return {
        "vectorizer_settings": VECTORIZER_SETTINGS,
        "vectorize_seconds": vectorize_seconds,
        "grid": rows,
        "selection_rule": "Highest validation macro F1; ties: higher spam F1, then smaller C, then no class weight.",
        "selected": selected,
        "x_train": x_train,
        "x_val": x_val,
        "vectorizer": vectorizer,
        "y_train": y_train,
        "y_val": y_val,
    }


def fit_selected_classifier(x_train, y_train, selected: dict) -> LinearSVC:
    return LinearSVC(C=selected["C"], class_weight=selected["class_weight"]).fit(x_train, y_train)


def model_diagnostics(
    vectorizer,
    clf: LinearSVC,
    selected: dict,
    train_df,
    val_df,
    test_df,
    val_pred,
    test_pred,
    length_threshold: int,
    top_k: int = 15,
) -> dict:
    """Evidence about shortcuts: top word weights, slice accuracy, URL ablation."""
    # --- 1. Top word features for the spam class and the ham class ---
    word_block = dict(vectorizer.transformer_list)["word"]
    keywords = np.asarray(word_block.get_feature_names_out(), dtype=object)
    word_count = len(keywords)
    coef = np.asarray(clf.coef_).ravel()[:word_count]
    order_desc = np.argsort(-coef)[:top_k]
    order_asc = np.argsort(coef)[:top_k]
    top_words = {
        "spam": [
            {"feature": str(keywords[i]), "weight": round(float(coef[i]), 4)}
            for i in order_desc
        ],
        "ham": [
            {"feature": str(keywords[i]), "weight": round(float(coef[i]), 4)}
            for i in order_asc
        ],
    }

    # --- 2. Slice accuracy on validation and test ---
    slices = []
    for split_name, part, pred in (("val", val_df, val_pred), ("test", test_df, test_pred)):
        if len(part) != len(pred):
            part = part.reset_index(drop=True)
        labels = part["label"].to_numpy()
        lengths = np.array([len(t) for t in part["message"].tolist()])
        url_pred = predict_url(part["message"].tolist())
        length_pred = predict_length(part["message"].tolist(), length_threshold)
        has_link = part["has_url"].astype(int).to_numpy().astype(bool)
        definitions = {
            "all": np.ones(len(part), dtype=bool),
            "has_url": has_link,
            "no_url": ~has_link,
            "short": lengths < length_threshold,
            "long": lengths >= length_threshold,
            "length_wrong": length_pred != labels,
            "url_wrong": url_pred != labels,
            "both_shortcuts_wrong": (length_pred != labels) & (url_pred != labels),
        }
        for name, mask in definitions.items():
            n = int(mask.sum())
            slices.append({
                "split": split_name,
                "slice": name,
                "n": n,
                "ham": int((labels[mask] == "ham").sum()),
                "spam": int((labels[mask] == "spam").sum()),
                "model_accuracy": round(float((pred[mask] == labels[mask]).mean()), 4) if n else None,
                "errors": int((pred[mask] != labels[mask]).sum()),
            })

    # --- 3. URL ablation: retrain the same settings without link text ---
    ablation = []
    for mode, replacement in (("url_masked", "<url>"), ("url_removed", "")):
        tr_text = [mask_urls(t, replacement) for t in train_df["message"].tolist()]
        va_text = [mask_urls(t, replacement) for t in val_df["message"].tolist()]
        te_text = [mask_urls(t, replacement) for t in test_df["message"].tolist()]
        ab_vec = make_vectorizer(**VECTORIZER_SETTINGS)
        x_tr = ab_vec.fit_transform(tr_text)
        ab_clf = fit_selected_classifier(x_tr, train_df["label"].to_numpy(), selected)
        va_metrics = evaluate(val_df["label"].to_numpy(), ab_clf.predict(ab_vec.transform(va_text)))
        te_metrics = evaluate(test_df["label"].to_numpy(), ab_clf.predict(ab_vec.transform(te_text)))
        ablation.append({
            "mode": mode,
            "description": (
                "Every link replaced by <url> (link presence kept, domain identity removed)"
                if mode == "url_masked"
                else "Every link deleted from the text"
            ),
            "validation": _summary(va_metrics),
            "test": _summary(te_metrics),
        })

    return {
        "top_word_features": top_words,
        "slice_accuracy": slices,
        "url_ablation": ablation,
    }
