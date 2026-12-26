"""Language selection and model routing.

Supported languages: English ('en') and Amharic ('am'). Afaan Oromo is out of scope.
'auto' uses a simple script heuristic (Ethiopic vs Latin letters). It is not a
trained language detector, and callers should pass the language explicitly when
they know it.
"""

from __future__ import annotations

import re

from verity.inference.errors import InvalidInputError, UnsupportedLanguageError, UnsupportedModeError

SUPPORTED_LANGUAGES = ("en", "am")
LANGUAGE_NAMES = {"en": "English", "am": "Amharic"}
ALLOWED_MODES = ("primary", "three_class", "binary")

_ETHIOPIC_RE = re.compile(r"[\u1200-\u137F]")
_LATIN_RE = re.compile(r"[A-Za-z]")


def detect_language(text: str) -> str:
    """Heuristic script check for language='auto'.

    Returns 'am' when the text has Ethiopic characters and they are at least
    10% of the Latin letter count (or at least one when there are no Latin
    letters). Otherwise returns 'en'. This keeps short Amharic messages with
    Latin links or brand names routed to Amharic.
    """
    if not isinstance(text, str):
        raise InvalidInputError("Message must be a text string.")
    ethiopic = len(_ETHIOPIC_RE.findall(text))
    latin = len(_LATIN_RE.findall(text))
    if ethiopic > 0 and ethiopic >= max(1.0, 0.10 * latin):
        return "am"
    return "en"


def resolve_language(text: str, language: str = "auto") -> str:
    """Return 'en' or 'am' for an explicit code or 'auto'."""
    if not isinstance(language, str):
        raise UnsupportedLanguageError("Language must be a string such as 'auto', 'en', or 'am'.")
    code = language.strip().lower()
    if code in SUPPORTED_LANGUAGES:
        return code
    if code == "auto":
        return detect_language(text)
    if code == "om":
        raise UnsupportedLanguageError(
            "Afaan Oromo is not supported. Supported languages are English ('en') and Amharic ('am')."
        )
    raise UnsupportedLanguageError(
        f"Unsupported language {language!r}. Use 'auto', 'en', or 'am'."
    )


def resolve_route(language: str, mode: str = "primary") -> tuple[str, str]:
    """Map (language, requested mode) to (result mode, model key).

    English:
      primary or three_class -> three_class / en_three_class (primary mode)
      binary                 -> binary / en_binary
    Amharic:
      primary or binary      -> experimental_binary / am_experimental
      three_class            -> UnsupportedModeError (not available)
    """
    if language not in SUPPORTED_LANGUAGES:
        raise UnsupportedLanguageError(
            f"Unsupported language {language!r}. Supported: {', '.join(SUPPORTED_LANGUAGES)}."
        )
    if not isinstance(mode, str):
        raise UnsupportedModeError("Mode must be 'primary', 'three_class', or 'binary'.")
    requested = mode.strip().lower()
    if requested not in ALLOWED_MODES:
        raise UnsupportedModeError(
            f"Unknown mode {mode!r}. Use 'primary', 'three_class', or 'binary'."
        )

    if language == "en":
        if requested == "binary":
            return "binary", "en_binary"
        return "three_class", "en_three_class"

    if requested == "three_class":
        raise UnsupportedModeError(
            "Amharic supports only the experimental binary ham/spam model. "
            "Use mode 'primary' or 'binary'."
        )
    return "experimental_binary", "am_experimental"
