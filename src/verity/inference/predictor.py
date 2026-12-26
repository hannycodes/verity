"""Prediction step: run a saved model on already-normalized text.

This module deliberately does NOT normalize. The engine must call
normalize_message() and pass the result here, so the model never receives raw
text. The model's returned label string is checked against the expected labels.
"""

from __future__ import annotations

from verity.inference.errors import InferenceError, InvalidInputError


def predict_label(pipeline, normalized_text: str, expected_labels: tuple[str, ...]) -> str:
    """Predict one class label for normalized text."""
    if not isinstance(normalized_text, str) or not normalized_text:
        raise InvalidInputError("Model input must be non-empty normalized text.")
    try:
        raw = pipeline.predict([normalized_text])
    except Exception as exc:  # noqa: BLE001 - surface a clear inference error
        raise InferenceError(f"Model prediction failed: {type(exc).__name__}: {exc}") from exc
    if len(raw) != 1:
        raise InferenceError("Model returned an unexpected number of predictions.")
    label = str(raw[0])
    if label not in tuple(expected_labels):
        raise InferenceError(
            f"Model returned label {label!r}, expected one of {list(expected_labels)}."
        )
    return label
