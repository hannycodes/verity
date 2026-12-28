"""Result formatting: combine model evidence, rules, risk, and actions.

The output is a plain JSON-serializable dictionary. It contains class labels,
readable evidence, rule-based indicators, risk category, recommended action,
warnings, and limitations. It never contains probabilities or confidence
percentages, and it does not expose raw model scores.
"""

from __future__ import annotations

from verity.inference.language import LANGUAGE_NAMES
from verity.inference.risk import (
    CLASS_DISPLAY,
    assess_risk,
    limitations_for,
    recommended_action,
    warnings_for,
)


def _quote_words(items: list[dict], limit: int = 5) -> str:
    return ", ".join(f"'{item['word']}'" for item in items[:limit])


def _english_summary(
    *,
    mode: str,
    label: str,
    spec_display_name: str,
    evidence: dict,
    indicators: list[dict],
    risk: dict,
    small_talk: bool,
) -> str:
    display = CLASS_DISPLAY[mode][label]
    if small_talk:
        return (
            "This message looks like a normal greeting or short personal chat. "
            "The small-talk check marked it Safe, so the model was not needed. "
            "No rule-based warning indicators were found."
        )
    parts = [f"The {spec_display_name} classified this message as {display}."]
    toward = evidence["toward_prediction"]
    against = evidence["against_prediction"]
    if toward:
        parts.append(f"Words that supported this result: {_quote_words(toward)}.")
    else:
        parts.append("The model returned no positive word evidence for this message.")
    if against:
        parts.append(f"Words that pushed against this result: {_quote_words(against)}.")
    if indicators:
        categories = sorted({item["category"] for item in indicators})
        parts.append(
            f"Rule checks found {len(indicators)} indicator(s) in {len(categories)} categories "
            f"({', '.join(categories)}). Rule checks are separate from the model and do not prove fraud."
        )
    else:
        parts.append("No rule-based warning indicators were found.")
    if risk["category"] == "needs_review":
        parts.append("The model result and the rule checks differ, so human review is recommended.")
    return " ".join(parts)


def _amharic_summary(*, label: str, evidence: dict, small_talk: bool = False) -> str:
    display = CLASS_DISPLAY["experimental_binary"][label]
    if small_talk:
        return (
            "This message looks like a normal Amharic greeting or short personal chat. "
            "The small-talk check marked it Not spam, so the model was not needed. "
            "Amharic results are experimental and are not validated for real-world Amharic scam detection."
        )
    parts = [f"The experimental Amharic model classified this message as {display}."]
    toward = evidence["toward_prediction"]
    against = evidence["against_prediction"]
    if toward:
        parts.append(f"Amharic words that supported this result: {_quote_words(toward)}.")
    else:
        parts.append("The model returned no positive word evidence for this message.")
    if against:
        parts.append(f"Amharic words that pushed against this result: {_quote_words(against)}.")
    parts.append(
        "This model is experimental and its results are not validated for real-world Amharic scam detection. "
        "No rule-based indicators are available for Amharic in this version."
    )
    return " ".join(parts)


def build_result(
    *,
    language: str,
    mode: str,
    label: str,
    model_spec,
    evidence: dict,
    indicators: list[dict],
    indicators_note: str,
    small_talk: bool = False,
) -> dict:
    """Build the final user-facing, JSON-serializable result dictionary."""
    categories = {item["category"] for item in indicators}
    risk = assess_risk(language, mode, label, categories)
    action = recommended_action(language, risk["category"], label, mode)
    if language == "am":
        summary = _amharic_summary(label=label, evidence=evidence, small_talk=small_talk)
    else:
        summary = _english_summary(
            mode=mode,
            label=label,
            spec_display_name=model_spec.display_name,
            evidence=evidence,
            indicators=indicators,
            risk=risk,
            small_talk=small_talk,
        )
    return {
        "language": language,
        "language_name": LANGUAGE_NAMES[language],
        "mode": mode,
        "experimental": bool(model_spec.experimental),
        "model": {
            "key": model_spec.key,
            "display_name": model_spec.display_name,
            "role": model_spec.role,
            "file": model_spec.relative_path,
            "experimental": bool(model_spec.experimental),
        },
        "classification": {
            "label": label,
            "display": CLASS_DISPLAY[mode][label],
        },
        "risk": risk,
        "explanation": {
            "summary": summary,
            "model_evidence": evidence,
            "indicators": indicators,
            "indicators_note": indicators_note,
            "small_talk": bool(small_talk),
        },
        "recommended_action": action,
        "warnings": warnings_for(language, risk),
        "limitations": limitations_for(language),
    }
