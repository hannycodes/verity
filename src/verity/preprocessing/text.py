"""Shared text normalization for Verity.

The same function is used for training, evaluation, and inference.
Decisions are recorded in docs/preprocessing_decisions.md.
"""

from __future__ import annotations

import re
import unicodedata

SUPPORTED_LANGUAGES = ("en", "am")

_WHITESPACE_RE = re.compile(r"\s+")
_ZERO_WIDTH = {"\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"}

# Tokens that the Scam Shield dataset uses in place of personal data.
MASK_TOKENS = ("<url>", "<phone_number>", "<email_address>", "<number>")


def normalize_text(text: object, language: str = "en") -> str:
    """Normalize message text for the linear baseline.

    Steps:
      1. Convert to string (None becomes an empty string).
      2. Unicode NFKC normalization (compatibility forms to one form).
      3. Remove zero-width characters.
      4. Lowercase for English. Amharic keeps its form for now.
      5. Collapse whitespace and strip.

    Mask tokens such as <URL> are kept. They become lowercase (<url>).
    """
    if language not in SUPPORTED_LANGUAGES:
        raise ValueError(
            f"Unsupported language {language!r}. In scope: {', '.join(SUPPORTED_LANGUAGES)}."
        )
    if text is None:
        result = ""
    else:
        result = text if isinstance(text, str) else str(text)

    result = unicodedata.normalize("NFKC", result)
    for char in _ZERO_WIDTH:
        result = result.replace(char, " ")
    if language == "en":
        result = result.lower()
    return _WHITESPACE_RE.sub(" ", result).strip()
