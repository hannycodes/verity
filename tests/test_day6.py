"""Tests for the Verity Streamlit frontend."""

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
            "key": "en_naive_bayes",
            "display_name": "English model (safe / spam / scam)",
            "role": "primary",
            "file": "final/english_naive_bayes.joblib",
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
                "note": "These are not probabilities, and they do not prove fraud.",
                "toward_prediction": [{"word": "bank", "contribution": 0.297}],
                "against_prediction": [{"word": "http", "contribution": -0.1}],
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
            "small_talk": False,
        },
        "recommended_action": {"title": "Protect your money", "steps": ["Do not click links."]},
        "warnings": [],
        "limitations": ["This is an automated estimate, not proof of fraud."],
    }


class TestPresentationHelpers(unittest.TestCase):
    def test_input_status_states(self):
        self.assertEqual(P.input_status(""), ("empty", "Paste a message to analyze.", 0))
        self.assertEqual(P.input_status("hello")[0], "ready")
        self.assertEqual(P.input_status("hello\x00world")[0], "invalid")
        self.assertIn("too long", P.input_status("a" * (MAX_INPUT_CHARS + 1))[1])
        self.assertEqual(P.input_status(None)[0], "invalid")

    def test_counter_text(self):
        self.assertEqual(P.counter_text(""), "0 / 10,000 characters")
        self.assertEqual(P.counter_text("hello"), "5 / 10,000 characters")

    def test_header_navigation(self):
        header = P.shell_header_html()
        for href, label in (("#home", "Home"), ("#how-it-works", "How It Works"), ("#about", "About"), ("#privacy", "Privacy")):
            self.assertIn(f'href="{href}"', header)
            self.assertIn(f">{label}<", header)
        self.assertNotIn("Contact", header)

    def test_risk_tone_and_eyebrow(self):
        for category, expected in (("low", "LOW CONCERN"), ("medium", "MEDIUM CONCERN"), ("high", "HIGH CONCERN"), ("needs_review", "NEEDS REVIEW")):
            result = {"risk": {"category": category}, "experimental": False}
            self.assertEqual(P.risk_tone(result), category)
            self.assertIn(expected, P.risk_eyebrow(result))

    def test_html_builders_escape_untrusted_values(self):
        result = _sample_result()
        result["classification"]["display"] = '<script>alert("x")</script>'
        result["risk"]["display"] = "<b>risk</b>"
        result["warnings"] = ["<script>warn</script>"]
        result["recommended_action"]["steps"] = ["<script>step</script>"]
        html_all = "".join(
            [
                P.result_header_html(result),
                P.warnings_html(result["warnings"]),
                P.summary_html(result["explanation"]["summary"]),
                P.indicators_html(result["explanation"]["indicators"], result["explanation"]["indicators_note"], "en"),
                P.evidence_html(result["explanation"]["model_evidence"], result["classification"]["display"]),
                P.action_html(result["recommended_action"]),
                P.limitations_html(result["limitations"]),
            ]
        )
        self.assertNotIn("<script>", html_all)
        self.assertIn("&lt;script&gt;", html_all)

    def test_evidence_never_uses_percent_confidence(self):
        result = _sample_result()
        html_all = P.evidence_html(result["explanation"]["model_evidence"], "Scam")
        self.assertNotIn("%", html_all)
        self.assertIn("Naive Bayes", html_all)
        self.assertIn("not probabilities", html_all.lower())

    def test_website_sections_match_simplified_scope(self):
        how = P.how_it_works_section_html()
        self.assertIn("Naive Bayes", how)
        self.assertIn("English model", how)
        self.assertIn("Amharic model", how)
        self.assertNotIn("TF-IDF", how)
        self.assertNotIn("Linear SVM", how)
        self.assertNotIn("macro F1", how)
        about = P.about_section_html()
        self.assertIn("Amharic", about)
        self.assertIn("Three labels: Safe, Spam, and Scam", about)
        privacy = P.privacy_and_limitations_html()
        self.assertIn("Not proof of fraud", privacy)
        self.assertIn("No probability scores", privacy)
        for html in (how, about, privacy):
            self.assertNotIn("Afaan Oromo", html)
            self.assertNotIn("experimental", html.lower())
            self.assertNotIn("Not spam", html)


class TestHistoryStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "nested" / "history.sqlite3"

    def test_no_db_until_first_save_and_clear(self):
        store = HistoryStore(self.db)
        self.assertFalse(self.db.exists())
        self.assertEqual(store.count(), 0)
        self.assertEqual(store.clear(), 0)

    def test_add_list_and_clear_metadata_only(self):
        store = HistoryStore(self.db)
        result = _sample_result()
        self.assertGreater(store.add_result(result, created_at="2026-12-27T10:00:00+03:00"), 0)
        entry = store.list_recent()[0]
        self.assertEqual(entry["label"], "scam")
        self.assertEqual(entry["mode"], "three_class")
        self.assertEqual(entry["model_key"], "en_naive_bayes")
        connection = sqlite3.connect(self.db)
        try:
            columns = [row[1] for row in connection.execute("PRAGMA table_info(analysis_history)")]
        finally:
            connection.close()
        for banned in ("text", "message", "excerpt", "content", "raw_text"):
            self.assertNotIn(banned, columns)
        self.assertEqual(store.clear(), 1)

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

    def test_home_loads_with_two_models_and_one_language_control(self):
        at = _new_app()
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        visible = _visible_markdown(at)
        self.assertIn("2 of 2 saved models ready", visible)
        self.assertIn("Know what's behind", visible)
        self.assertIn("0 / 10,000 characters", visible)
        self.assertEqual([s.key for s in at.selectbox], ["language_choice", "example_choice"])
        self.assertTrue(at.button(key="analyze_btn").disabled)
        self.assertFalse(self.history_path.exists())

    def test_dark_theme_toggle(self):
        at = _new_app()
        at.button(key="theme_toggle_btn").click()
        at.run()
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        styles = "\n".join(str(m.value) for m in at.markdown if str(m.value).lstrip().startswith("<style>"))
        self.assertIn("#181A18", styles)

    def test_english_banking_example_is_scam(self):
        at = _new_app()
        _load_sample(at, "English — banking warning")
        self.assertEqual(at.selectbox(key="language_choice").value, "en")
        _analyze(at)
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        visible = _visible_markdown(at)
        self.assertIn('data-risk="high"', visible)
        self.assertIn(">Scam</h2>", visible)
        self.assertIn("Word evidence", visible)
        self.assertIn("Naive Bayes", visible)
        self.assertIn("Suspicious indicators", visible)
        self.assertIn("not probabilities", visible.lower())
        for match in re.finditer(r"\d+(?:\.\d+)?\s*%", visible):
            self.fail(f"Percentage-like value found: {match.group(0)}")
        self.assertFalse(self.history_path.exists())

    def test_prize_example_is_scam_and_otp_is_safe(self):
        at = _new_app()
        _load_sample(at, "English — prize win message")
        _analyze(at)
        self.assertIn(">Scam</h2>", _visible_markdown(at))

        _load_sample(at, "English — OTP code")
        _analyze(at)
        self.assertIn(">Safe</h2>", _visible_markdown(at))

    def test_small_talk_is_safe(self):
        at = _new_app()
        at.text_area[0].set_value("How are you? I hope you are well and healthy.")
        at.run()
        _analyze(at)
        visible = _visible_markdown(at)
        self.assertIn('data-risk="low"', visible)
        self.assertIn(">Safe</h2>", visible)
        self.assertIn("small-talk", visible.lower())

    def test_amharic_example_is_scam(self):
        at = _new_app()
        _load_sample(at, "Amharic — TeleBirr-style warning")
        self.assertEqual(at.selectbox(key="language_choice").value, "am")
        self.assertIn(
            "Amharic labels: Safe (normal), Spam (unwanted promotion), Scam (tries to trick you).",
            "\n".join(str(c.value) for c in at.caption),
        )
        _analyze(at)
        visible = _visible_markdown(at)
        self.assertIn('data-risk="high"', visible)
        self.assertNotIn("EXPERIMENTAL", visible)
        self.assertIn(">Scam</h2>", visible)

    def test_missing_model_error_is_handled(self):
        with mock.patch.object(VerityEngine, "predict", side_effect=ModelNotFoundError("missing")):
            at = _new_app()
            at.text_area[0].set_value("Hello, please check this message.")
            at.run()
            _analyze(at)
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        self.assertIn("missing or could not be loaded", "\n".join(str(e.value) for e in at.error))

    def test_optional_history_opt_in_and_delete(self):
        at = _new_app()
        _load_sample(at, "English — banking warning")
        at.toggle(key="history_opt_in").set_value(True)
        at.run()
        _analyze(at)
        self.assertTrue(self.history_path.is_file())
        store = HistoryStore(self.history_path)
        self.assertEqual(store.count(), 1)
        self.assertEqual(store.list_recent()[0]["label"], "scam")
        at.button(key="delete_history_page_btn").click()
        at.run()
        self.assertEqual(store.count(), 0)


if __name__ == "__main__":
    unittest.main()
