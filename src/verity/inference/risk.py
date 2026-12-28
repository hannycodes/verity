"""Risk interpretation and recommended actions.

Risk categories are descriptive labels, not calibrated probabilities. The engine
has no probability output. 'needs_review' is used when the Amharic experimental
model is selected, or when the English model says low risk but rule checks find
indicators in two or more categories.
"""

from __future__ import annotations

from verity.inference.language import LANGUAGE_NAMES  # noqa: F401  (re-export convenience)

CLASS_DISPLAY: dict[str, dict[str, str]] = {
    "three_class": {"safe": "Safe", "spam": "Spam", "scam": "Scam"},
    "experimental_binary": {"ham": "Not spam", "spam": "Spam"},
}

ENGLISH_LIMITATIONS = [
    "This is an automated estimate, not proof of fraud.",
    "The models return class labels, not calibrated probabilities. No confidence percentage is given.",
    "A legitimate message can be marked as spam or scam, and a scam can pass the filter. Real service messages with links are a known weak point.",
    "The rule-based indicators are simple pattern checks. They can miss warning signs or match harmless wording.",
    "Do not use this result as the only reason to send money, share secrets, or trust a message.",
]

AMHARIC_LIMITATIONS = [
    "Experimental Amharic model only. Results are not validated for real-world Amharic scam detection.",
    "Trained on the small Zenodo Amharic dataset (1,533 unique messages after deduplication), with unknown collection method.",
    "The dataset has template duplication, strong length and link shortcuts, and label-scope mixing: spam includes promotions, announcements and warnings; not-spam includes real service messages.",
    "The Amharic model has two labels only (Not spam / Spam). It has no separate scam label and is not comparable to the English three-label model.",
    "The dataset calls normal messages 'ham'. The app shows this label as 'Not spam'.",
    "Do not mix these results or metrics with the English models.",
    "This is not proof of spam or fraud and must not be used as the only reason to take action.",
]


def assess_risk(language: str, mode: str, label: str, indicator_categories: set[str] | list[str]) -> dict:
    """Return a non-probabilistic risk interpretation for one prediction."""
    display = CLASS_DISPLAY[mode][label]
    categories = set(indicator_categories)

    if language == "am":
        action_phrase = (
            "flagged this message as spam" if label == "spam" else "labelled this message not spam"
        )
        return {
            "category": "needs_review",
            "display": "Experimental result - human review recommended",
            "description": (
                f"The experimental Amharic model {action_phrase}. This model is not validated for "
                "real-world Amharic scam detection. Treat the result only as a weak signal and "
                "review the message yourself."
            ),
            "review_recommended": True,
            "probability_based": False,
        }

    if mode == "three_class":
        if label == "scam":
            category, display_risk = "high", "High concern - possible scam"
        elif label == "spam":
            category, display_risk = "medium", "Medium concern - unwanted or promotional"
        else:
            category, display_risk = "low", "Low concern - no strong scam signal"
    else:
        category, display_risk = "low", "Low concern - no strong scam signal"

    # Ambiguous case: model says low risk, but rule checks found several categories.
    if category == "low" and len(categories) >= 2:
        return {
            "category": "needs_review",
            "display": "Needs human review - model and rule checks differ",
            "description": (
                f"The model predicts {display}, but rule checks found warning signs in "
                f"{len(categories)} categories ({', '.join(sorted(categories))}). The message is "
                "ambiguous: ask a person to review it before you act."
            ),
            "review_recommended": True,
            "probability_based": False,
        }

    if category == "high":
        description = (
            f"The model classified this message as {display}. This is a warning sign, not proof of fraud."
        )
    elif category == "medium":
        description = (
            f"The model classified this message as {display}. It may be unwanted or promotional "
            "rather than fraud. Check offers and links with care."
        )
    else:
        description = (
            f"The model classified this message as {display}. No strong scam signal was found, "
            "but this is not a guarantee that the message is safe."
        )
    return {
        "category": category,
        "display": display_risk,
        "description": description,
        "review_recommended": False,
        "probability_based": False,
    }


def recommended_action(language: str, risk_category: str, label: str, mode: str) -> dict:
    """Return plain recommended user steps for the risk category."""
    if language == "am":
        return {
            "title": "Experimental result: review this message yourself",
            "steps": [
                "Do not rely on this model result for Amharic messages.",
                "Ask a person you trust to review the message.",
                "Do not click links, send money, or share passwords, PINs, or codes until you verify the sender through an official app or phone number you find yourself.",
            ],
        }
    if risk_category == "high":
        return {
            "title": "Protect your money and personal details",
            "steps": [
                "Do not click links, call numbers, or send money because of this message.",
                "Do not share passwords, PINs, one-time codes, or bank details.",
                "Open the official app or website yourself, or call the number on your card or bill, to check the message.",
                "If you are unsure, ask a person you trust to review it before you act.",
            ],
        }
    if risk_category == "medium":
        return {
            "title": "Treat this message as unwanted or promotional",
            "steps": [
                "Avoid clicking links or replying to the sender.",
                "Do not share personal details or payment information.",
                "Delete or report the message if it is unwanted.",
                "Check offers through the organisation's official app or website.",
            ],
        }
    if risk_category == "needs_review":
        return {
            "title": "Review this message before you act",
            "steps": [
                "Ask a person you trust to review this message first.",
                "Do not click links, send money, or share codes until the message is verified.",
                "Check the sender through the official app or a phone number you find yourself.",
            ],
        }
    return {
        "title": "Stay careful even when no warning signs were found",
        "steps": [
            "Never share passwords, PINs, one-time codes, or payment details because a message asks for them.",
            "Check unexpected money or account requests through the official app or phone number.",
            "Ask a trusted person if the message asks you to act quickly.",
        ],
    }


def limitations_for(language: str) -> list[str]:
    return list(AMHARIC_LIMITATIONS if language == "am" else ENGLISH_LIMITATIONS)


def warnings_for(language: str, risk: dict) -> list[str]:
    if language == "am":
        return [
            "Experimental Amharic model: results are not validated for real-world Amharic scam detection.",
            "Do not mix this result or its metrics with English.",
            "The spam label mixes scams, promotions, announcements and warnings; the not-spam label includes real service messages.",
            "The dataset calls normal messages 'ham'. The app shows that label as 'Not spam'.",
            "Rule-based indicators are not available for Amharic in this version.",
        ]
    warnings: list[str] = []
    if risk["category"] == "needs_review":
        warnings.append("The model result and rule checks disagree. Human review is recommended.")
    return warnings
