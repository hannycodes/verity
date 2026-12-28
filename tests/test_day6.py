"""Tests for the Verity Streamlit frontend.

These tests never load the frozen English or Amharic test sets. AppTest runs
the real app script and real saved models through VerityEngine.
"""

import os
import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from streamlit.testing.v1 import AppTest  # noqa: E402

from verity.inference import MAX_INPUT_CHARS, ModelNotFoundError, VerityEngine  # noqa: E402
from verity.inference.models import MODEL_SPECS  # noqa: E402
from verity.ui import presentation as P  # noqa: E402
from verity.ui.history import HistoryStore, history_db_path  # noqa: E402


def _visible_markdown(at: AppTest) -> str:
    """Join rendered markdown, excluding injected <style> blocks."""
    values = []
    for item in at.markdown:
        value = str(item.value)
        if value.lstrip().startswith("<style>"):
            continue
        values.append(value)
    return "\n".join(values)


def _new_app() -> AppTest:
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.run()
    return at


def _load_sample(at: AppTest, label: str) -> AppTest:
    at.selectbox(key="example_choice").set_value(label)
    at.run()
    at.button(key="load_example_btn").click()
    at.run()
    return at


def _analyze(at: AppTest) -> AppTest:
    at.button(key="analyze_btn").click()
    at.run()
    return at


def _sample_result() -> dict:
    return {
        "language": "en",
        "language_name": "English",
        "mode": "three_class",
        "experimental": False,
        "model": {
            "key": "en_three_class",
            "display_name": "English three-class model (safe / spam / scam)",
            "role": "primary",
            "file": "final/final_3class.joblib",
            "experimental": False,
        },
        "classification": {"label": "scam", "display": "Scam"},
        "risk": {
            "category": "high",
            "display": "High concern - possible scam",
            "description": "The model classified this message as Scam. This is a warning sign, not proof of fraud.",
            "review_recommended": False,
            "probability_based": False,
        },
        "explanation": {
            "summary": "The model classified this message as Scam.",
            "model_evidence": {
                "note": "These are linear contributions, not probabilities, and they do not prove fraud.",
                "toward_prediction": [{"word": "bank", "contribution": 0.297049}],
                "against_prediction": [{"word": "http", "contribution": -0.099773}],
            },
            "indicators": [
                {
                    "rule_id": "explicit_link",
                    "category": "link",
                    "description": "Contains a web link",
                    "matches": ["http://example.com"],
                }
            ],
            "indicators_note": "Rule checks are simple patterns and do not prove fraud.",
        },
        "recommended_action": {"title": "Protect your money", "steps": ["Do not click links."]},
        "warnings": [],
        "limitations": ["This is an automated estimate, not proof of fraud."],
    }


class TestPresentationHelpers(unittest.TestCase):
    def test_input_status_states(self):
        self.assertEqual(P.input_status(""), ("empty", "Paste a message to analyze.", 0))
        self.assertEqual(P.input_status("   \n\t ")[0], "empty")
        self.assertEqual(P.input_status("\u200b\u200c")[0], "empty")
        self.assertEqual(P.input_status("hello")[0], "ready")
        self.assertEqual(P.input_status("  hello  ")[0], "ready")
        self.assertEqual(P.input_status("hello\x00world")[0], "invalid")
        self.assertIn("control characters", P.input_status("hello\x00world")[1])
        self.assertEqual(P.input_status("\ud800")[0], "invalid")
        self.assertIn("malformed Unicode", P.input_status("\ud800")[1])
        self.assertEqual(P.input_status(None)[0], "invalid")
        self.assertEqual(P.input_status("a" * MAX_INPUT_CHARS)[0], "ready")
        over = P.input_status("a" * (MAX_INPUT_CHARS + 1))
        self.assertEqual(over[0], "invalid")
        self.assertIn("too long", over[1])
        self.assertEqual(over[2], MAX_INPUT_CHARS + 1)

    def test_counter_text(self):
        self.assertEqual(P.counter_text(""), "0 / 10,000 characters")
        self.assertEqual(P.counter_text("hello"), "5 / 10,000 characters")
        self.assertEqual(P.counter_text("x" * 1234), "1,234 / 10,000 characters")

    def test_header_has_same_row_structure_and_mobile_menu(self):
        header = P.shell_header_html()
        self.assertIn('<header class="v-header">', header)
        self.assertIn('class="v-brand"', header)
        self.assertIn('class="v-nav"', header)
        self.assertIn('class="v-mobile-menu"', header)
        for href, label in (
            ("#home", "Home"),
            ("#how-it-works", "How It Works"),
            ("#about", "About"),
            ("#privacy", "Privacy"),
        ):
            self.assertIn(f'href="{href}"', header)
            self.assertIn(f">{label}<", header)
        # No non-functional Contact / Feedback link
        self.assertNotIn("Contact", header)
        self.assertNotIn("Feedback", header)

    def test_risk_tone_and_eyebrow_distinct(self):
        for category, expected in (
            ("low", "LOW CONCERN"),
            ("medium", "MEDIUM CONCERN"),
            ("high", "HIGH CONCERN"),
            ("needs_review", "NEEDS REVIEW"),
        ):
            result = {"risk": {"category": category}, "experimental": False}
            self.assertEqual(P.risk_tone(result), category)
            self.assertIn(expected, P.risk_eyebrow(result))
        experimental = {"risk": {"category": "needs_review"}, "experimental": True}
        self.assertIn("EXPERIMENTAL", P.risk_eyebrow(experimental))
        self.assertEqual(P.risk_tone({"risk": {"category": "unknown"}}), "needs_review")

    def test_format_contribution(self):
        self.assertEqual(P.format_contribution(0.297049), "+0.297")
        self.assertEqual(P.format_contribution(-0.099773), "-0.100")
        self.assertEqual(P.format_contribution(0), "0.000")
        self.assertEqual(P.format_contribution("bad"), "0.000")

    def test_html_builders_escape_untrusted_values(self):
        result = _sample_result()
        result["classification"]["display"] = '<script>alert("x")</script>'
        result["risk"]["display"] = "<b>risk</b>"
        result["risk"]["description"] = "<img src=x onerror=1>"
        result["explanation"]["indicators"][0]["matches"] = ["<iframe src=x>"]
        result["explanation"]["indicators"][0]["description"] = "<svg onload=1>"
        result["explanation"]["model_evidence"]["toward_prediction"] = [
            {"word": "<b>bank</b>", "contribution": 0.5}
        ]
        result["warnings"] = ["<script>warn</script>"]
        result["limitations"] = ["<script>limit</script>"]
        result["recommended_action"]["steps"] = ["<script>step</script>"]

        html_all = "".join(
            [
                P.brand_html(),
                P.shell_header_html(),
                P.hero_html(),
                P.result_header_html(result),
                P.warnings_html(result["warnings"], experimental=True),
                P.summary_html(result["explanation"]["summary"]),
                P.indicators_html(result["explanation"]["indicators"], result["explanation"]["indicators_note"], "en"),
                P.evidence_html(result["explanation"]["model_evidence"], result["classification"]["display"]),
                P.action_html(result["recommended_action"]),
                P.limitations_html(result["limitations"]),
                P.history_html(
                    [
                        {
                            "created_at": "2026-12-27T10:00:00+03:00",
                            "language": "en",
                            "mode": "three_class",
                            "label_display": "<script>hist</script>",
                            "risk_category": "low",
                            "risk_display": "x",
                        }
                    ]
                ),
            ]
        )
        self.assertNotIn("<script>", html_all)
        self.assertNotIn("<img ", html_all)
        self.assertNotIn("<iframe", html_all)
        self.assertNotIn("<svg onload", html_all)
        self.assertIn("&lt;script&gt;", html_all)
        self.assertIn("&lt;img src=x onerror=1&gt;", html_all)

    def test_result_evidence_never_uses_percent_confidence(self):
        result = _sample_result()
        html_all = "".join(
            [
                P.result_header_html(result),
                P.summary_html(result["explanation"]["summary"]),
                P.indicators_html(result["explanation"]["indicators"], result["explanation"]["indicators_note"], "en"),
                P.evidence_html(result["explanation"]["model_evidence"], result["classification"]["display"]),
                P.limitations_html(result["limitations"]),
            ]
        )
        self.assertNotIn("%", html_all)
        self.assertIn("not probabilities", html_all.lower())
        self.assertIn("+0.297", html_all)
        self.assertIn("-0.100", html_all)

    def test_amharic_indicators_empty_message(self):
        html = P.indicators_html([], "Rule-based indicators are available for English only in this version.", "am")
        self.assertIn("not available for Amharic", html)
        self.assertIn("English only", html)

    def test_history_html_has_no_message_content(self):
        html = P.history_html(
            [
                {
                    "created_at": "2026-12-27T10:00:00+03:00",
                    "language": "am",
                    "mode": "experimental_binary",
                    "label": "spam",
                    "label_display": "Spam",
                    "risk_category": "needs_review",
                    "risk_display": "Experimental result - human review recommended",
                    "review_recommended": True,
                }
            ]
        )
        self.assertIn("Spam", html)
        self.assertIn("2026-12-27 10:00", html)
        self.assertIn("Amharic", html)
        self.assertIn("Experimental binary", html)
        self.assertNotIn("message", html.lower())

    def test_website_sections_contain_required_content_and_no_hype(self):
        hero = P.hero_html()
        self.assertIn('id="home"', hero)
        self.assertIn("Know what's behind", hero)
        self.assertIn("the message.", hero)
        self.assertIn("Examine suspicious messages and understand the warning signs.", hero)

        how = P.how_it_works_section_html()
        self.assertIn('id="how-it-works"', how)
        self.assertIn("Three-class model", how)
        self.assertIn("Binary model", how)
        self.assertIn("Amharic binary model", how)
        self.assertIn("Not production-ready", how)

        about = P.about_section_html()
        self.assertIn('id="about"', about)
        self.assertIn("Afaan Oromo is outside the current project scope", about)
        self.assertIn("Not validated for real-world use", about.replace("not validated", "Not validated"))

        privacy = P.privacy_and_limitations_html()
        self.assertIn('id="privacy"', privacy)
        self.assertIn("Not stored automatically", privacy)
        self.assertIn("No external processing service", privacy)
        self.assertIn("Not proof of fraud", privacy)
        self.assertIn("Models make mistakes", privacy)
        self.assertIn("Amharic is experimental", privacy)

        all_copy = (hero + how + about + privacy).lower()
        for banned_phrase in (
            "unlock the power of ai",
            "in today's digital world",
            "your trusted companion",
            "revolutionizing cybersecurity",
            "stay one step ahead",
        ):
            self.assertNotIn(banned_phrase, all_copy)


class TestHistoryStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "nested" / "history.sqlite3"

    def test_no_db_until_first_save_and_clear(self):
        store = HistoryStore(self.db)
        self.assertFalse(self.db.exists())
        self.assertEqual(store.count(), 0)
        self.assertEqual(store.list_recent(), [])
        self.assertEqual(store.clear(), 0)
        self.assertFalse(self.db.exists())

    def test_add_list_and_clear_metadata_only(self):
        store = HistoryStore(self.db)
        result = _sample_result()
        row_id = store.add_result(result, created_at="2026-12-27T10:00:00+03:00")
        self.assertGreater(row_id, 0)
        self.assertTrue(self.db.is_file())
        self.assertEqual(store.count(), 1)
        entries = store.list_recent()
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["created_at"], "2026-12-27T10:00:00+03:00")
        self.assertEqual(entry["language"], "en")
        self.assertEqual(entry["mode"], "three_class")
        self.assertEqual(entry["label"], "scam")
        self.assertEqual(entry["label_display"], "Scam")
        self.assertEqual(entry["risk_category"], "high")
        self.assertEqual(entry["review_recommended"], False)
        self.assertEqual(entry["model_key"], "en_three_class")

        connection = sqlite3.connect(self.db)
        try:
            columns = [row[1] for row in connection.execute("PRAGMA table_info(analysis_history)")]
        finally:
            connection.close()
        for banned in ("text", "message", "excerpt", "content", "raw_text"):
            self.assertNotIn(banned, columns)

        self.assertEqual(store.clear(), 1)
        self.assertEqual(store.count(), 0)

    def test_env_override_for_history_path(self):
        with mock.patch.dict(os.environ, {"VERITY_HISTORY_DB": str(self.db)}):
            self.assertEqual(history_db_path(), self.db)
            self.assertEqual(HistoryStore().path, self.db)


class TestStreamlitApp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.history_path = Path(self.tmp.name) / "ui_history.sqlite3"
        self.env_patch = mock.patch.dict(os.environ, {"VERITY_HISTORY_DB": str(self.history_path)})
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)

    def test_expected_saved_models_exist(self):
        for spec in MODEL_SPECS.values():
            path = ROOT / "models" / spec.relative_path
            self.assertTrue(path.is_file(), f"Missing model artifact: {path}")
            self.assertGreater(path.stat().st_size, 0)

    def test_home_loads_with_single_row_header_and_sections(self):
        at = _new_app()
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        # Single-page website uses anchor nav, not Streamlit radio bar
        self.assertEqual(len(at.radio), 0)
        visible = _visible_markdown(at)
        self.assertIn('<header class="v-header">', visible)
        self.assertIn('href="#how-it-works"', visible)
        self.assertIn('href="#about"', visible)
        self.assertIn('href="#privacy"', visible)
        self.assertIn('id="home"', visible)
        self.assertIn('id="how-it-works"', visible)
        self.assertIn('id="about"', visible)
        self.assertIn('id="privacy"', visible)
        self.assertIn("Know what's behind", visible)
        self.assertIn("Examine suspicious messages and understand the warning signs.", visible)
        self.assertIn("3 of 3 saved models ready", visible)
        self.assertIn("2026 Verity", visible)
        self.assertIn("0 / 10,000 characters", visible)
        self.assertIn("Messages are not stored automatically.", visible)
        self.assertTrue(at.button(key="analyze_btn").disabled)
        self.assertFalse(self.history_path.exists())

    def test_dark_theme_toggle_switches_styles(self):
        at = _new_app()
        self.assertEqual(at.button(key="theme_toggle_btn").label, ":material/dark_mode:")
        styles_light = "\n".join(str(m.value) for m in at.markdown if str(m.value).lstrip().startswith("<style>"))
        self.assertNotIn("#181A18", styles_light)
        at.button(key="theme_toggle_btn").click()
        at.run()
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        self.assertEqual(at.button(key="theme_toggle_btn").label, ":material/light_mode:")
        styles_dark = "\n".join(str(m.value) for m in at.markdown if str(m.value).lstrip().startswith("<style>"))
        self.assertIn("#181A18", styles_dark)

    def test_input_validation_and_counter_in_ui(self):
        at = _new_app()
        at.text_area[0].set_value("   ")
        at.run()
        self.assertTrue(at.button(key="analyze_btn").disabled)
        self.assertIn("Paste a message to analyze.", _visible_markdown(at))

        at.text_area[0].set_value("hello friend")
        at.run()
        self.assertFalse(at.button(key="analyze_btn").disabled)
        self.assertIn("12 / 10,000 characters", _visible_markdown(at))

        at.text_area[0].set_value("\u200b")
        at.run()
        self.assertTrue(at.button(key="analyze_btn").disabled)
        self.assertIn("empty after hidden characters", _visible_markdown(at))

        at.text_area[0].set_value("hello\x00world")
        at.run()
        self.assertTrue(at.button(key="analyze_btn").disabled)
        self.assertIn("unsupported control characters", _visible_markdown(at))

    def test_english_example_prediction_through_interface(self):
        at = _new_app()
        _load_sample(at, "English — banking warning")
        self.assertEqual(at.selectbox(key="language_choice").value, "en")
        self.assertEqual(at.selectbox(key="mode_choice_en").value, "primary")
        self.assertIn("124 / 10,000 characters", _visible_markdown(at))
        self.assertFalse(at.button(key="analyze_btn").disabled)

        _analyze(at)
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        self.assertEqual(len(at.error), 0)
        visible = _visible_markdown(at)
        self.assertIn('data-risk="high"', visible)
        self.assertIn("HIGH CONCERN", visible)
        self.assertIn(">Scam</h2>", visible)
        self.assertIn("Suspicious indicators", visible)
        self.assertIn("Word-level evidence", visible)
        self.assertIn("Suggested next steps", visible)
        self.assertIn("Keep in mind", visible)
        self.assertIn("not probabilities", visible.lower())
        for match in re.finditer(r"\d+(?:\.\d+)?\s*%", visible):
            self.fail(f"Percentage-like value found in visible result: {match.group(0)}")
        self.assertFalse(self.history_path.exists())

    def test_amharic_example_retains_experimental_warning_and_review(self):
        at = _new_app()
        _load_sample(at, "Amharic — TeleBirr-style warning")
        self.assertEqual(at.selectbox(key="language_choice").value, "am")
        self.assertNotIn("mode_choice_am", [s.key for s in at.selectbox])
        self.assertIn("Experimental binary (ham / spam)", _visible_markdown(at))

        _analyze(at)
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        self.assertEqual(len(at.error), 0)
        visible = _visible_markdown(at)
        self.assertIn('data-risk="needs_review"', visible)
        self.assertIn("NEEDS REVIEW", visible)
        self.assertIn("EXPERIMENTAL", visible)
        self.assertIn("Experimental Amharic model", visible)
        self.assertIn("not validated for real-world Amharic scam detection", visible)
        self.assertIn("Do not mix this result or its metrics with English", visible)
        self.assertIn("Rule-based indicators are not available for Amharic in this version.", visible)
        self.assertTrue(
            'v-result-class">Spam</h2>' in visible or 'v-result-class">Ham (not spam)</h2>' in visible
        )
        self.assertFalse(self.history_path.exists())

    def test_missing_model_error_is_handled_gracefully(self):
        with mock.patch.object(
            VerityEngine,
            "predict",
            side_effect=ModelNotFoundError("Saved model file not found for test"),
        ):
            at = _new_app()
            at.text_area[0].set_value("Hello, please check this message.")
            at.run()
            self.assertFalse(at.button(key="analyze_btn").disabled)
            _analyze(at)
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        errors = "\n".join(str(e.value) for e in at.error)
        self.assertIn("missing or could not be loaded", errors)
        self.assertNotIn("v-result-class", _visible_markdown(at))

    def test_optional_history_opt_in_and_delete(self):
        at = _new_app()
        _load_sample(at, "English — banking warning")
        _analyze(at)
        self.assertFalse(self.history_path.exists())

        self.assertFalse(at.toggle(key="history_opt_in").value)
        at.toggle(key="history_opt_in").set_value(True)
        at.run()
        _analyze(at)
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        self.assertTrue(self.history_path.is_file())
        store = HistoryStore(self.history_path)
        self.assertEqual(store.count(), 1)
        entry = store.list_recent()[0]
        self.assertEqual(entry["label"], "scam")
        self.assertEqual(entry["language"], "en")
        self.assertNotIn("text", entry)

        at.button(key="delete_history_page_btn").click()
        at.run()
        self.assertEqual(store.count(), 0)
        self.assertEqual(store.list_recent(), [])

    def test_error_paths_are_inference_error_safe(self):
        with mock.patch.object(
            VerityEngine,
            "predict",
            side_effect=RuntimeError("unexpected test failure"),
        ):
            at = _new_app()
            at.text_area[0].set_value("Hello, please check this message.")
            at.run()
            _analyze(at)
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        errors = "\n".join(str(e.value) for e in at.error)
        self.assertIn("unexpected error", errors.lower())


if __name__ == "__main__":
    unittest.main()
