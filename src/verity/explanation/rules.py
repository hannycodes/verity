"""Deterministic rule-based indicators for English messages.

These rules are simple, readable pattern checks. They are NOT a trained model
and NOT proof that a message is a scam. They give the user clear observations
(such as "mentions a link" or "asks to act urgently") that are shown separately
from the model prediction and the model's feature evidence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from verity.preprocessing.text import normalize_text


@dataclass(frozen=True)
class Rule:
    rule_id: str
    category: str
    description: str
    patterns: tuple[str, ...]


def _word_pattern(phrases: tuple[str, ...]) -> str:
    """Regex that matches whole words or exact phrases, case-insensitive input."""
    escaped = sorted((re.escape(p) for p in phrases), key=len, reverse=True)
    return r"(?<!\w)(?:" + "|".join(escaped) + r")(?!\w)"


RULES: tuple[Rule, ...] = (
    Rule("placeholder_url", "link", "Contains a hidden or masked web link", (r"<url>",)),
    Rule("explicit_link", "link", "Contains a web link", (r"https?://\S+", r"www\.\S+")),
    Rule("phone_placeholder", "contact", "Contains a phone number placeholder", (r"<phone_number>",)),
    Rule("email_placeholder", "contact", "Contains an email address placeholder", (r"<email_address>",)),
    Rule(
        "urgency",
        "urgency",
        "Uses urgent or time-pressure wording",
        (
            _word_pattern((
                "urgent", "urgently", "immediately", "act now", "asap", "right away",
                "final notice", "last chance", "hurry", "limited time", "expires today",
                "within 24 hours", "within 48 hours", "time sensitive", "don't delay",
                "do not delay", "act immediately", "now or never",
            )),
        ),
    ),
    Rule(
        "financial_request",
        "finance",
        "Mentions money, payment, bank account, or financial gain",
        (
            _word_pattern((
                "bank", "bank account", "account", "payment", "pay", "transfer", "money",
                "cash", "fee", "fees", "invoice", "refund", "prize", "lottery", "winner",
                "won", "claim", "reward", "bonus", "bitcoin", "crypto", "investment",
                "loan", "tax", "salary", "income", "earn", "profit", "wire", "deposit",
                "withdraw", "gift card", "credit card", "debit card", "billing", "charged",
            )),
        ),
    ),
    Rule(
        "credential_request",
        "credentials",
        "Asks for a password, PIN, code, or login detail",
        (
            _word_pattern((
                "password", "pin", "otp", "one-time code", "one time code",
                "verification code", "security code", "ssn", "social security",
                "login", "log in", "sign in", "verify your account", "verify account",
                "confirm your identity", "confirm your details", "update your details",
                "update your billing", "re-enter", "cvv", "passcode",
            )),
        ),
    ),
    Rule(
        "impersonation_cue",
        "impersonation",
        "Uses a generic greeting or claims an official identity",
        (
            _word_pattern((
                "dear customer", "dear user", "dear member", "dear client",
                "dear account holder", "valued customer", "valued member",
                "official notice", "security team", "security department",
                "customer service", "customer support", "fraud department",
                "account team", "billing department", "irs", "paypal", "amazon",
                "netflix", "apple", "microsoft", "whatsapp", "facebook", "instagram",
            )),
        ),
    ),
)


def detect_indicators(text: object, language: str = "en") -> list[dict]:
    """Return deterministic indicators found in the text.

    Matching runs on the normalized (lowercased) text. Each result has:
    rule_id, category, description, matches (unique matched strings, max 5).
    The output is ordered by RULES.
    """
    if language != "en":
        raise ValueError("Rule-based indicators are currently implemented for English only.")
    normalized = normalize_text(text, language)
    found: list[dict] = []
    for rule in RULES:
        matches: list[str] = []
        for pattern in rule.patterns:
            for match in re.finditer(pattern, normalized, flags=re.IGNORECASE):
                value = match.group(0).strip()
                if value and value not in matches:
                    matches.append(value)
                if len(matches) >= 5:
                    break
            if len(matches) >= 5:
                break
        if matches:
            found.append({
                "rule_id": rule.rule_id,
                "category": rule.category,
                "description": rule.description,
                "matches": matches,
            })
    return found


def indicator_categories(text: object) -> set[str]:
    """Convenience helper: set of categories found in the text."""
    return {item["category"] for item in detect_indicators(text)}
