"""Errors raised by the Verity prediction engine."""

from __future__ import annotations


class InferenceError(Exception):
    """Base error for inference problems."""


class InvalidInputError(InferenceError):
    """The message or input value is empty, malformed, or too long."""


class UnsupportedLanguageError(InferenceError):
    """The requested language is not supported or not in scope."""


class UnsupportedModeError(InferenceError):
    """The requested prediction mode is not available for the language."""


class ModelError(InferenceError):
    """Base error for saved-model problems."""


class ModelNotFoundError(ModelError):
    """A required saved model file does not exist."""


class ModelLoadError(ModelError):
    """A saved model file cannot be loaded or is not a valid model pipeline."""
