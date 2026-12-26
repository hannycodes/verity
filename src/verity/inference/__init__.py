"""Unified Verity prediction engine (Day 5)."""

from verity.inference.engine import VerityEngine, predict_message
from verity.inference.errors import (
    InferenceError,
    InvalidInputError,
    ModelError,
    ModelLoadError,
    ModelNotFoundError,
    UnsupportedLanguageError,
    UnsupportedModeError,
)
from verity.inference.preprocessing import MAX_INPUT_CHARS

__all__ = [
    "MAX_INPUT_CHARS",
    "InferenceError",
    "InvalidInputError",
    "ModelError",
    "ModelLoadError",
    "ModelNotFoundError",
    "UnsupportedLanguageError",
    "UnsupportedModeError",
    "VerityEngine",
    "predict_message",
]
