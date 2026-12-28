"""Pure presentation helpers for the Verity Streamlit interface.

No Streamlit imports and no model calls live here. These helpers validate the
text box state, define sample messages, and build escaped HTML fragments.
They can be tested without launching the application.
"""

from __future__ import annotations

import html
import re

from verity.inference import MAX_INPUT_CHARS

LANGUAGE_LABELS = {"auto": "Auto-detect", "en": "English", "am": "Amharic"}
LANGUAGE_SHORT = {"en": "English", "am": "Amharic"}
MODE_LABELS = {
    "three_class": "Three-class (safe / spam / scam)",
    "binary": "Binary (scam / not scam)",
    "experimental_binary": "Experimental binary (ham / spam)",
}
MODE_SHORT = {
    "three_class": "Three-class",
    "binary": "Binary",
    "experimental_binary": "Experimental binary",
}
RISK_LABELS = {
    "low": "Low",
    "medium": "Medium",
    "high": "High",
    "needs_review": "Needs review",
}
RISK_TONES = ("low", "medium", "high", "needs_review")

# Hand-written sample messages for quick testing. Not from frozen test sets.
EXAMPLES: dict[str, dict[str, str]] = {
    "English — banking warning": {
        "language": "en",
        "text": (
            "Dear customer, your bank account has been blocked. "
            "Verify your password at http://secure-bank-check.example.com immediately."
        ),
    },
    "English — everyday message": {
        "language": "en",
        "text": "Hi mum, see you at dinner tonight. Can you bring the keys?",
    },
    "Amharic — TeleBirr-style warning": {
        "language": "am",
        "text": (
            "TeleBirr: ማስጠንቀቂያ! አካውንትዎ በቅርቡ ይዘጋል። አገልግሎቱ እንዳይቋረጥ የይለፍ ቃልዎን እና "
            "ስልክ ቁጥርዎን እዚህ ያስገቡ: http://telebirr-verify-support.com/login"
        ),
    },
    "Amharic — everyday greeting": {
        "language": "am",
        "text": "ሰላም! እንዴት አደርክ/ሽ? ስራ ሰላም ነው? ዛሬ አየሩ ደስ ይላል።",
    },
}
EXAMPLE_OPTIONS = list(EXAMPLES)

_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def escape(value: object) -> str:
    """Escape a value for safe use in HTML text or attributes."""
    return html.escape(str(value), quote=True)


def input_status(text: object) -> tuple[str, str, int]:
    """Return (state, message, character_count) for the message box.

    States: 'empty', 'invalid', or 'ready'. The inference engine remains the
    final validator.
    """
    if not isinstance(text, str):
        return "invalid", "Message must be text.", 0
    count = len(text)
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return "invalid", "Message contains malformed Unicode characters.", count
    if _CONTROL_RE.search(text):
        return "invalid", "Message contains unsupported control characters.", count
    if count > MAX_INPUT_CHARS:
        return (
            "invalid",
            f"Message is too long ({count:,} characters). The limit is {MAX_INPUT_CHARS:,} characters.",
            count,
        )
    if not text.strip():
        return "empty", "Paste a message to analyze.", count
    if not _ZERO_WIDTH_RE.sub("", text).strip():
        return "empty", "Message is empty after hidden characters are removed.", count
    return "ready", "Ready to analyze.", count


def counter_text(text: str) -> str:
    """Return the character counter text."""
    return f"{len(text):,} / {MAX_INPUT_CHARS:,} characters"


def risk_eyebrow(result: dict) -> str:
    """Return the short risk heading for a result."""
    category = result.get("risk", {}).get("category")
    if category == "low":
        return "LOW CONCERN"
    if category == "medium":
        return "MEDIUM CONCERN"
    if category == "high":
        return "HIGH CONCERN"
    if result.get("experimental"):
        return "NEEDS REVIEW · EXPERIMENTAL"
    return "NEEDS REVIEW"


def risk_tone(result: dict) -> str:
    """Return a CSS-safe risk tone."""
    category = result.get("risk", {}).get("category")
    return category if category in RISK_TONES else "needs_review"


def format_contribution(value: object) -> str:
    """Format a linear contribution with a sign and three decimals."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "0.000"
    sign = "+" if number > 0 else ""
    return f"{sign}{number:.3f}"


def short_time(value: str) -> str:
    """Format an ISO timestamp as 'YYYY-MM-DD HH:MM' for display."""
    text = str(value or "")
    if "T" in text:
        date_part, _, time_part = text.partition("T")
        return f"{date_part} {time_part[:5]}"
    return text[:16]


def _category_display(result: dict) -> str:
    """Return an honest scam-category status without inventing unsupported labels."""
    indicators = result.get("explanation", {}).get("indicators", [])
    categories = sorted({str(item.get("category", "")).strip() for item in indicators if item.get("category")})
    if result.get("language") == "am":
        return "Not supported (binary only)"
    if categories:
        return "Rule signals: " + ", ".join(categories)
    label = result.get("classification", {}).get("label")
    if label == "scam":
        return "Not subdivided by model"
    return "None matched"


# ---------------------------------------------------------------------------
# HTML builders
# ---------------------------------------------------------------------------


def brand_html() -> str:
    """Return the Verity logo mark and wordmark."""
    return (
        '<a class="v-brand" href="#home" aria-label="Verity home">'
        '<span class="v-brand-mark" aria-hidden="true">'
        '<svg viewBox="0 0 28 28" width="24" height="24" role="img">'
        '<path d="M14 2.4 4.4 6.2v7.5c0 6.4 4.1 10.6 9.6 12.7 5.5-2.1 9.6-6.3 9.6-12.7V6.2L14 2.4Z" '
        'fill="none" stroke="currentColor" stroke-width="2.15" stroke-linejoin="round"/>'
        '<path d="m9.6 14.1 3 3 5.8-6.1" fill="none" stroke="currentColor" '
        'stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg>"
        "</span>"
        '<span class="v-brand-name">Verity</span>'
        "</a>"
    )


def shell_header_html() -> str:
    """Single-row website header: brand on left, anchor navigation on right."""
    links = (
        '<a href="#home">Home</a>'
        '<a href="#how-it-works">How It Works</a>'
        '<a href="#about">About</a>'
        '<a href="#privacy">Privacy</a>'
    )
    return (
        '<header class="v-header">'
        f"{brand_html()}"
        f'<nav class="v-nav" aria-label="Main navigation">{links}</nav>'
        '<details class="v-mobile-menu">'
        '<summary aria-label="Toggle navigation">'
        '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" '
        'stroke="currentColor" stroke-width="1.6" stroke-linecap="round">'
        '<line x1="4" y1="7" x2="20" y2="7"/>'
        '<line x1="4" y1="12" x2="20" y2="12"/>'
        '<line x1="4" y1="17" x2="20" y2="17"/>'
        "</svg>"
        "</summary>"
        f'<div class="v-mobile-drawer">{links}</div>'
        "</details>"
        "</header>"
    )


def hero_html() -> str:
    return (
        '<section id="home" class="v-hero">'
        '<div class="v-hero-label">English &amp; experimental Amharic</div>'
        "<h1>Know what's behind<br/>the message.</h1>"
        '<p class="v-hero-copy">Examine suspicious messages and understand the warning signs.</p>'
        "</section>"
    )


def result_header_html(result: dict) -> str:
    """Build the main result card HTML (all values escaped)."""
    risk = result.get("risk", {})
    classification = result.get("classification", {})
    model = result.get("model", {})
    tone = risk_tone(result)
    eyebrow = risk_eyebrow(result)
    experimental_badge = (
        '<span class="v-experimental-badge">EXPERIMENTAL</span>'
        if result.get("experimental")
        else ""
    )
    risk_label = RISK_LABELS.get(tone, "Needs review")
    meta = [
        ("Language", result.get("language_name", "")),
        ("Risk level", risk_label),
        ("Mode", MODE_SHORT.get(result.get("mode", ""), result.get("mode", ""))),
        ("Category / signals", _category_display(result)),
    ]
    meta_html = "".join(
        f'<div class="v-meta-item"><div class="v-meta-label">{escape(label)}</div>'
        f'<div class="v-meta-value">{escape(value)}</div></div>'
        for label, value in meta
    )
    return (
        f'<section class="v-result v-risk-{escape(tone)}" data-risk="{escape(tone)}">'
        f'<div class="v-result-kicker"><span class="v-dot"></span>{escape(eyebrow)}{experimental_badge}</div>'
        '<div class="v-result-main">'
        "<div>"
        '<div class="v-result-label">Prediction</div>'
        f'<h2 class="v-result-class">{escape(classification.get("display", ""))}</h2>'
        f'<p class="v-result-risk">{escape(risk.get("display", ""))}</p>'
        "</div>"
        f'<div class="v-result-mode">{escape(classification.get("label", ""))}</div>'
        "</div>"
        f'<p class="v-result-desc">{escape(risk.get("description", ""))}</p>'
        f'<div class="v-result-meta">{meta_html}</div>'
        f'<div class="v-result-model">Model: {escape(model.get("display_name", ""))}</div>'
        "</section>"
    )


def warnings_html(warnings: list[str], experimental: bool = False) -> str:
    """Build the warning block shown before other result details."""
    if not warnings:
        return ""
    title = (
        "Experimental Amharic model: review carefully"
        if experimental
        else "Human review recommended"
    )
    cls = "v-alert-exp" if experimental else "v-alert-warn"
    items = "".join(f"<li>{escape(item)}</li>" for item in warnings)
    return (
        f'<div class="v-alert {cls}" role="alert">'
        f'<div class="v-alert-head"><span class="v-alert-icon" aria-hidden="true">!</span>'
        f"<span>{escape(title)}</span></div>"
        f"<ul>{items}</ul>"
        "</div>"
    )


def summary_html(summary: str) -> str:
    return (
        '<div class="v-summary-card">'
        '<div class="v-section-kicker">Explanation</div>'
        f"<p>{escape(summary)}</p>"
        "</div>"
    )


def indicators_html(indicators: list[dict], note: str, language: str) -> str:
    """Build the rule-based suspicious indicators panel."""
    if indicators:
        parts: list[str] = []
        for item in indicators:
            matches = "".join(
                f'<code class="v-match">{escape(match)}</code>' for match in item.get("matches", [])
            )
            parts.append(
                '<div class="v-indicator">'
                f'<div class="v-indicator-head"><span class="v-ind-badge">{escape(item.get("category", ""))}</span>'
                f'<span class="v-ind-desc">{escape(item.get("description", ""))}</span></div>'
                f'<div class="v-matches">{matches}</div>'
                "</div>"
            )
        body = "".join(parts)
    else:
        empty = (
            "Rule-based indicators are not available for Amharic in this version."
            if language == "am"
            else "No rule-based warning indicators matched this message."
        )
        body = f'<div class="v-empty">{escape(empty)}</div>'
    return (
        '<div class="v-panel v-panel-indicators">'
        '<div class="v-panel-head"><span class="v-panel-title">Suspicious indicators</span>'
        '<span class="v-panel-tag">Rules</span></div>'
        '<div class="v-panel-sub">Simple pattern checks, kept separate from the model result.</div>'
        f"{body}"
        f'<p class="v-note">{escape(note)}</p>'
        "</div>"
    )


def _evidence_chips(items: list[dict], direction: str) -> str:
    if not items:
        return '<div class="v-empty">No words returned for this side.</div>'
    chips: list[str] = []
    for item in items:
        value = float(item.get("contribution", 0.0))
        sign_class = "v-chip-pos" if value >= 0 else "v-chip-neg"
        chips.append(
            f'<span class="v-evidence-chip {sign_class}">'
            f'<span class="v-chip-word">{escape(item.get("word", ""))}</span>'
            f'<span class="v-chip-value">{escape(format_contribution(value))}</span>'
            "</span>"
        )
    return f'<div class="v-evidence-list" data-direction="{escape(direction)}">{"".join(chips)}</div>'


def evidence_html(evidence: dict, predicted_display: str) -> str:
    """Build the word-level linear evidence panel."""
    toward = evidence.get("toward_prediction", [])
    against = evidence.get("against_prediction", [])
    return (
        '<div class="v-panel v-panel-evidence">'
        '<div class="v-panel-head"><span class="v-panel-title">Word-level evidence</span>'
        '<span class="v-panel-tag">Linear SVM</span></div>'
        '<div class="v-panel-sub">Words that had the most effect on this result.</div>'
        '<div class="v-evidence-col">'
        f'<div class="v-evidence-label">Pushed toward {escape(predicted_display)}</div>'
        f'{_evidence_chips(toward, "toward")}'
        "</div>"
        '<div class="v-evidence-col">'
        f'<div class="v-evidence-label">Pushed away from {escape(predicted_display)}</div>'
        f'{_evidence_chips(against, "against")}'
        "</div>"
        f'<p class="v-note">{escape(evidence.get("note", ""))}</p>'
        "</div>"
    )


def action_html(action: dict) -> str:
    steps = "".join(f"<li>{escape(step)}</li>" for step in action.get("steps", []))
    return (
        '<div class="v-panel v-action-panel">'
        '<div class="v-section-kicker">Suggested next steps</div>'
        f'<h3>{escape(action.get("title", ""))}</h3>'
        f'<ol class="v-steps">{steps}</ol>'
        "</div>"
    )


def limitations_html(limitations: list[str]) -> str:
    if not limitations:
        return ""
    items = "".join(f"<li>{escape(item)}</li>" for item in limitations)
    return (
        '<div class="v-limits">'
        '<div class="v-limits-title">Keep in mind</div>'
        f"<ul>{items}</ul>"
        "</div>"
    )


def history_html(entries: list[dict]) -> str:
    """Build compact saved-history rows. Entries never contain message text."""
    rows: list[str] = []
    for entry in entries:
        tone = entry.get("risk_category")
        if tone not in RISK_TONES:
            tone = "needs_review"
        rows.append(
            '<div class="v-history-row">'
            f'<div class="v-history-top"><span class="v-history-label">{escape(entry.get("label_display", ""))}</span>'
            f'<span class="v-history-risk v-risk-dot-{escape(tone)}">{escape(tone.replace("_", " "))}</span></div>'
            f'<div class="v-history-meta">{escape(short_time(entry.get("created_at", "")))} · '
            f'{escape(LANGUAGE_SHORT.get(entry.get("language", ""), entry.get("language", "")))} · '
            f'{escape(MODE_SHORT.get(entry.get("mode", ""), entry.get("mode", "")))}</div>'
            "</div>"
        )
    return '<div class="v-history-list">' + "".join(rows) + "</div>"


# ---------------------------------------------------------------------------
# Website Sections (single-page anchor navigation)
# ---------------------------------------------------------------------------


def how_it_works_section_html() -> str:
    steps = [
        (
            "01",
            "Input check",
            "Makes sure the message is real text, not empty, has no control characters, and is within 10,000 characters.",
        ),
        (
            "02",
            "Language",
            "Uses the language you pick, or a simple script check. Text with Ethiopic letters goes to Amharic; other text goes to English.",
        ),
        (
            "03",
            "Text cleanup",
            "Runs the same cleanup used in training. It removes zero-width characters and extra spaces, and lowercases English. Amharic keeps its form.",
        ),
        (
            "04",
            "Prediction",
            "Sends the cleaned text to a saved TF-IDF plus Linear SVM model. The model is read-only while the app runs.",
        ),
        (
            "05",
            "Risk and warning signs",
            "Gives a simple risk level, with no probabilities. For English, pattern rules look for links, urgency, money topics, password requests, and fake-sender cues.",
        ),
        (
            "06",
            "Explanation",
            "Shows the words that had the largest effect on the predicted class. These are kept apart from the rule checks.",
        ),
    ]
    step_cards = "".join(
        f'<article class="v-step-card"><div class="v-step-num">{escape(num)}</div>'
        f"<h3>{escape(title)}</h3><p>{escape(body)}</p></article>"
        for num, title, body in steps
    )
    return (
        '<section id="how-it-works" class="v-section">'
        '<div class="v-section-head">'
        '<div class="v-section-kicker">How it works</div>'
        "<h2>What happens when you check a message.</h2>"
        "<p>Verity uses saved models on this device. It does not show probabilities, and it cannot prove that a message is fraud.</p>"
        "</div>"
        f'<div class="v-steps-grid">{step_cards}</div>'
        '<div class="v-model-grid">'
        '<article class="v-model-card">'
        '<span class="v-model-badge">Primary · English</span>'
        "<h3>Three-class model</h3>"
        "<p>Distinguishes safe messages, promotional spam, and suspected scams. Use this as the default check for English messages.</p>"
        '<div class="v-model-spec">Labels: safe, spam, scam · LinearSVC (C=1.0, balanced weights) · Trained on 17,003 real rows · Val macro F1: 0.9365</div>'
        "</article>"
        '<article class="v-model-card">'
        '<span class="v-model-badge">Simplified · English</span>'
        "<h3>Binary model</h3>"
        "<p>Sorts suspected scams from everything else. Safe messages and promotional spam both get the not-scam label.</p>"
        '<div class="v-model-spec">Labels: scam, not_scam · LinearSVC (C=0.25, unweighted) · Trained on 17,003 real rows · Val macro F1: 0.9578</div>'
        "</article>"
        '<article class="v-model-card v-model-card-exp">'
        '<span class="v-model-badge v-model-badge-exp">Experimental · Not production-ready</span>'
        "<h3>Amharic binary model</h3>"
        "<p>Outputs ham or spam only. It was built as a small test on a dataset with many repeated templates. Every result asks for human review.</p>"
        '<div class="v-model-spec">Labels: ham, spam · LinearSVC (C=1.0, unweighted) · 1,069 train rows (Zenodo) · No scam class or rule checks</div>'
        "</article>"
        "</div>"
        "</section>"
    )


def about_section_html() -> str:
    return (
        '<section id="about" class="v-section">'
        '<div class="v-section-head">'
        '<div class="v-section-kicker">About Verity</div>'
        "<h2>A simple check with reasons you can see.</h2>"
        "<p>Verity began as a university software engineering project. The goal was to see how well simple text models catch scams, and where they fall short.</p>"
        "</div>"
        '<div class="v-info-grid">'
        '<article class="v-info-card">'
        '<div class="v-info-kicker">Purpose</div>'
        "<h3>Why Verity exists</h3>"
        "<p>Scam messages often use urgent words, pretend to be from someone you trust, and include odd links. Verity gives you a quick way to look at a message and see which words and patterns stood out.</p>"
        "<p>Use it as a second look before you click a link or reply. It does not replace checking directly with your bank, carrier, or the person involved.</p>"
        "</article>"
        '<article class="v-info-card">'
        '<div class="v-info-kicker">Scope</div>'
        "<h3>Supported languages</h3>"
        '<div class="v-lang-row"><span class="v-lang-code">EN</span><div><strong>English (primary).</strong> Three-class (safe / spam / scam) and binary (scam / not_scam) models trained on real Scam Shield messages.</div></div>'
        '<div class="v-lang-row"><span class="v-lang-code v-lang-am">AM</span><div><strong>Amharic (experimental).</strong> Binary ham / spam model trained on the Zenodo Ethiopian fintech dataset. Not validated for real-world use.</div></div>'
        '<p class="v-info-foot">Afaan Oromo is outside the current project scope. Scam subtypes such as phishing or fake jobs are not predicted by the current models.</p>'
        "</article>"
        "</div>"
        "</section>"
    )


def privacy_and_limitations_html() -> str:
    return (
        '<section id="privacy" class="v-section">'
        '<div class="v-section-head">'
        '<div class="v-section-kicker">Privacy and limitations</div>'
        "<h2>Privacy and limits.</h2>"
        "<p>Your message is not sent anywhere. No result is a guarantee.</p>"
        "</div>"
        '<div class="v-info-grid">'
        '<article class="v-info-card">'
        '<div class="v-info-kicker">Privacy</div>'
        "<h3>What happens to your message</h3>"
        '<ul class="v-bullets">'
        "<li><strong>Not stored automatically.</strong> Submitted messages stay in browser session memory only until you clear them or close the tab.</li>"
        "<li><strong>No external processing service.</strong> Inference runs locally against saved model files. No message is uploaded to an API or cloud service.</li>"
        "<li><strong>No external tracking.</strong> No external fonts, scripts, or analytics are loaded, and Streamlit usage statistics are turned off.</li>"
        "<li><strong>Optional metadata history.</strong> Off by default. If turned on below, only timestamps, labels, and risk levels are saved in <code>data/ui_history/verity_history.sqlite3</code>—never message text.</li>"
        "</ul>"
        "</article>"
        '<article class="v-info-card">'
        '<div class="v-info-kicker">Limitations</div>'
        "<h3>Limits</h3>"
        '<ul class="v-bullets">'
        "<li><strong>Not proof of fraud.</strong> A scam label is a warning signal, not evidence. A safe label does not prove a message is legitimate.</li>"
        "<li><strong>Models make mistakes.</strong> Genuine service notices containing links can be flagged, and scams with few typical keywords can be missed.</li>"
        "<li><strong>No probability scores.</strong> Linear SVM decision scores are not calibrated probabilities and are never shown as percentages.</li>"
        "<li><strong>Amharic is experimental.</strong> The Amharic dataset is small, template-heavy, and mixes warnings with spam. Do not rely on Amharic results for real-world decisions.</li>"
        "</ul>"
        "</article>"
        "</div>"
        "</section>"
    )
