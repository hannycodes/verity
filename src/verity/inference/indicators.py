"""Risk indicators: wrapper around the Day 3 deterministic English rules.

These are simple readable pattern checks, not a trained model and not proof of
fraud. They are returned separately from the model's word evidence. Amharic
rule-based indicators are not implemented in this version; an empty list and a
clear note are returned instead.
"""

from __future__ import annotations

from verity.explanation.rules import detect_indicators

ENGLISH_NOTE = (
    "Rule-based indicators are simple pattern checks. They are separate from the model "
    "evidence and do not prove that a message is fraudulent."
)
AMHARIC_NOTE = (
    "Rule-based indicators are available for English only in this version. "
    "Rule checks do not prove that a message is fraudulent."
)


def collect_indicators(normalized_text: str, language: str) -> tuple[list[dict], str]:
    """Return (indicator list, explanatory note) for already-normalized text."""
    if language == "en":
        found = detect_indicators(normalized_text, "en")
        items = [
            {
                "rule_id": str(item["rule_id"]),
                "category": str(item["category"]),
                "description": str(item["description"]),
                "matches": [str(match) for match in item["matches"]],
            }
            for item in found
        ]
        return items, ENGLISH_NOTE
    if language == "am":
        return [], AMHARIC_NOTE
    raise ValueError(f"Unsupported language for indicators: {language!r}")
