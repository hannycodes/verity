"""Model evidence for a prediction (wrapper around Day 3 linear explanations).

The Day 3 tool explains a linear TF-IDF model exactly: the decision score is
the intercept plus the sum of feature value x coefficient. This module keeps
only the readable word-level evidence and drops raw decision scores so they
cannot be shown or read as probabilities.
"""

from __future__ import annotations

from verity.explanation.linear import explain_prediction
from verity.inference.errors import InferenceError

EVIDENCE_NOTE = (
    "Word-level evidence from the linear model. Positive contributions pushed the score "
    "toward the predicted class; negative contributions pushed it away. These are linear "
    "contributions, not probabilities, and they do not prove fraud."
)


def build_model_evidence(
    pipeline,
    normalized_text: str,
    language: str,
    predicted_label: str,
    top_k: int = 6,
) -> dict:
    """Return readable word-level model evidence for the predicted class."""
    try:
        explanation = explain_prediction(pipeline, normalized_text, language, top_k=top_k)
    except Exception as exc:  # noqa: BLE001
        raise InferenceError(f"Explainability failed: {type(exc).__name__}: {exc}") from exc

    explanation_label = str(explanation["predicted_label"])
    if explanation_label != str(predicted_label):
        raise InferenceError(
            "Explanation prediction does not match the model prediction "
            f"({explanation_label!r} vs {predicted_label!r})."
        )

    def words(items: list[dict]) -> list[dict]:
        return [
            {"word": str(item["feature"]), "contribution": round(float(item["contribution"]), 6)}
            for item in items[:top_k]
        ]

    return {
        "toward_prediction": words(explanation["top_word_positive"]),
        "against_prediction": words(explanation["top_word_negative"]),
        "note": EVIDENCE_NOTE,
    }
