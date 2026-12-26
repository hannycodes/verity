"""Input validation and text normalization for inference.

Every prediction path uses validate_raw_input -> normalize_text(text, language)
before the model sees text. This is the same shared preprocessing that was used
to train the English and Amharic models (see docs/preprocessing_decisions.md).

Links and email addresses are preserved. English is lowercased and whitespace
is collapsed. Amharic keeps its form; only NFKC, zero-width removal, whitespace
collapse and stripping are applied.
"""

from __future__ import annotations

import re

from verity.inference.errors import InvalidInputError, UnsupportedLanguageError
from verity.preprocessing.text import SUPPORTED_LANGUAGES, normalize_text

# Maximum accepted message length in characters (before and after normalization).
MAX_INPUT_CHARS = 10_000

# Control characters other than whitespace (tab, newline, carriage return are allowed
# and then collapsed to spaces by normalize_text).
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def validate_raw_input(text: object) -> str:
    """Validate type, Unicode health, emptiness, and length. Return the raw string."""
    if not isinstance(text, str):
        raise InvalidInputError("Message must be a text string.")
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise InvalidInputError("Message contains malformed Unicode characters.") from exc
    if _CONTROL_RE.search(text):
        raise InvalidInputError("Message contains unsupported control characters.")
    if not text.strip():
        raise InvalidInputError("Message is empty. Enter a message to analyze.")
    if len(text) > MAX_INPUT_CHARS:
        raise InvalidInputError(
            f"Message is too long ({len(text)} characters). The limit is {MAX_INPUT_CHARS} characters."
        )
    return text


def normalize_message(text: object, language: str) -> str:
    """Validate and normalize one message for a supported language code ('en' or 'am')."""
    raw = validate_raw_input(text)
    if language not in SUPPORTED_LANGUAGES:
        raise UnsupportedLanguageError(
            f"Unsupported language {language!r}. Supported: {', '.join(SUPPORTED_LANGUAGES)}."
        )
    normalized = normalize_text(raw, language)
    if not normalized:
        raise InvalidInputError("Message is empty after normalization.")
    if len(normalized) > MAX_INPUT_CHARS:
        raise InvalidInputError(
            f"Message is too long after normalization ({len(normalized)} characters). "
            f"The limit is {MAX_INPUT_CHARS} characters."
        )
    return normalized
