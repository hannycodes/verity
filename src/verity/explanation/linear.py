"""Explanation of linear TF-IDF predictions.

For a linear classifier, the decision score is an exact sum:

    score(class) = intercept + sum_i (feature_value_i * coefficient_i)

So we can show which words and character fragments pushed the score toward or
away from a class. This is evidence from the model's weights, not proof that a
message is fraudulent. Rule-based observations live in verity.explanation.rules.

The saved pipeline does not contain text normalization. Callers must apply
normalize_text(text, language) before calling the pipeline, and this module
does the same.
"""

from __future__ import annotations

import numpy as np

from verity.preprocessing.text import normalize_text


def _feature_names(vectorizer) -> tuple[np.ndarray, list[str]]:
    names = np.asarray(vectorizer.get_feature_names_out(), dtype=object)
    kinds = ["word" if str(n).startswith("word__") else "char" for n in names]
    return names, kinds


def _display(name: str) -> str:
    text = str(name)
    for prefix in ("word__", "char__"):
        if text.startswith(prefix):
            return text[len(prefix):]
    return text


def _coef_rows(classifier) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (classes, coefficient matrix, intercept vector) for binary or multiclass."""
    classes = np.asarray(classifier.classes_)
    coef = np.asarray(classifier.coef_)
    intercept = np.asarray(classifier.intercept_, dtype=float)
    if coef.ndim == 1:
        coef = coef.reshape(1, -1)
    return classes, coef, intercept


def explain_prediction(
    pipeline,
    text: object,
    language: str = "en",
    top_k: int = 8,
) -> dict:
    """Explain one prediction from a fitted linear TF-IDF pipeline.

    Returns a dict with:
      predicted_label, scores (label -> decision score), margin (top score minus second),
      top_positive / top_negative: features with the largest positive / negative
      contribution to the predicted class, each with feature, kind (word/char),
      value (TF-IDF value), weight (coefficient), contribution.
      top_word_features: positive and negative word-only features (easy to read).
      score_check: sum of all contributions plus intercept, to verify the identity.
    """
    vectorizer = pipeline.named_steps["features"]
    classifier = pipeline.named_steps["clf"]
    if not hasattr(classifier, "coef_"):
        raise TypeError("explain_prediction needs a linear classifier with coef_.")

    normalized = normalize_text(text, language)
    x = vectorizer.transform([normalized])
    classes, coef, intercept = _coef_rows(classifier)
    row = x.tocsr()
    if len(classes) == 2:
        # LinearSVC binary: one coefficient row. Score > 0 means classes_[1].
        decision = float(np.ravel(row @ coef[0])[0] + intercept[0])
        positive_class = classes[1] if decision > 0 else classes[0]
        scores = {str(classes[0]): -decision, str(classes[1]): decision}
        coef_row = coef[0] if positive_class == classes[1] else -coef[0]
        signed_intercept = intercept[0] if positive_class == classes[1] else -intercept[0]
    else:
        raw_scores = np.asarray(row @ coef.T).ravel() + intercept
        scores = {str(c): float(s) for c, s in zip(classes, raw_scores)}
        positive_class = classes[int(np.argmax(raw_scores))]
        idx = int(list(classes).index(positive_class))
        coef_row = coef[idx]
        signed_intercept = float(intercept[idx])

    names, kinds = _feature_names(vectorizer)
    cols = row.indices
    vals = row.data
    contributions = vals * coef_row[cols]
    order = np.argsort(contributions)

    def item(position: int) -> dict:
        col = int(cols[position])
        return {
            "feature": _display(names[col]),
            "kind": kinds[col],
            "value": round(float(vals[position]), 6),
            "weight": round(float(coef_row[col]), 6),
            "contribution": round(float(contributions[position]), 6),
        }

    positive_idx = [int(p) for p in order[::-1] if contributions[p] > 0][:top_k]
    negative_idx = [int(p) for p in order if contributions[p] < 0][:top_k]
    top_positive = [item(p) for p in positive_idx]
    top_negative = [item(p) for p in negative_idx]

    sorted_scores = sorted(scores.values(), reverse=True)
    margin = float(sorted_scores[0] - sorted_scores[1]) if len(sorted_scores) > 1 else float(sorted_scores[0])
    score_check = float(signed_intercept + contributions.sum())
    predicted_score = scores[str(positive_class)]

    return {
        "predicted_label": str(positive_class),
        "scores": {k: round(float(v), 6) for k, v in scores.items()},
        "margin": round(margin, 6),
        "top_positive": top_positive,
        "top_negative": top_negative,
        "top_word_positive": [i for i in top_positive if i["kind"] == "word"][:top_k],
        "top_word_negative": [i for i in top_negative if i["kind"] == "word"][:top_k],
        "score_check": round(score_check, 6),
        "score_matches_signed_sum": bool(abs(score_check - predicted_score) < 1e-3),
    }


def top_model_features(pipeline, class_label: str, top_k: int = 20) -> dict:
    """Return the largest positive and negative word coefficients for one class."""
    vectorizer = pipeline.named_steps["features"]
    classifier = pipeline.named_steps["clf"]
    classes, coef, _ = _coef_rows(classifier)
    label = str(class_label)
    if label not in [str(c) for c in classes]:
        raise ValueError(f"Class {label!r} not in model classes {list(classes)}.")
    if len(classes) == 2:
        row = coef[0] if label == str(classes[1]) else -coef[0]
    else:
        row = coef[int(list(classes).index(label))]
    names, kinds = _feature_names(vectorizer)
    word_idx = np.array([i for i, k in enumerate(kinds) if k == "word"])
    word_weights = row[word_idx]
    order = np.argsort(word_weights)
    highest = word_idx[order[::-1][:top_k]]
    lowest = word_idx[order[:top_k]]
    return {
        "class": label,
        "positive_word_features": [
            {"feature": _display(names[i]), "weight": round(float(row[i]), 6)} for i in highest
        ],
        "negative_word_features": [
            {"feature": _display(names[i]), "weight": round(float(row[i]), 6)} for i in lowest
        ],
    }
