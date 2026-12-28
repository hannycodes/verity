"""Readable word evidence for the Naive Bayes word-count models.

For each word in the message, the score is the word count multiplied by the
difference between the word's log-probability in the predicted class and its
average log-probability in the other classes. Positive scores support the
prediction; negative scores support another class.

These scores are not probabilities. They are only a simple way to show which
words had the most effect on the result.
"""

from __future__ import annotations

import numpy as np

from verity.inference.errors import InferenceError

EVIDENCE_NOTE = (
    "Word scores from the Naive Bayes word-count model. Positive scores support the "
    "predicted class; negative scores support another class. These are not probabilities "
    "and they do not prove fraud."
)


def build_model_evidence(
    pipeline,
    normalized_text: str,
    language: str,
    predicted_label: str,
    top_k: int = 6,
) -> dict:
    """Return readable word-level evidence for the predicted class."""
    try:
        features = pipeline.named_steps["features"]
        classifier = pipeline.named_steps["clf"]
        names = np.asarray(features.get_feature_names_out(), dtype=object)
        classes = [str(label) for label in classifier.classes_]
        target = classes.index(str(predicted_label))
        log_prob = np.asarray(classifier.feature_log_prob_, dtype=float)
        row = features.transform([normalized_text]).tocsr()

        if log_prob.shape[0] > 2:
            others = [i for i in range(len(classes)) if i != target]
            difference = log_prob[target] - log_prob[others].mean(axis=0)
        else:
            other = 1 - target
            difference = log_prob[target] - log_prob[other]

        cols = row.indices
        contributions = row.data * difference[cols]
        order = np.argsort(contributions)

        def words(positions: list[int]) -> list[dict]:
            return [
                {
                    "word": str(names[int(cols[p])]),
                    "contribution": round(float(contributions[p]), 3),
                }
                for p in positions[:top_k]
            ]

        positive = [int(p) for p in order[::-1] if contributions[p] > 0]
        negative = [int(p) for p in order if contributions[p] < 0]
    except Exception as exc:  # noqa: BLE001
        raise InferenceError(f"Explainability failed: {type(exc).__name__}: {exc}") from exc

    return {
        "toward_prediction": words(positive),
        "against_prediction": words(negative),
        "note": EVIDENCE_NOTE,
    }
