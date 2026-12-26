"""Tests for Day 5: unified Verity prediction engine."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import joblib  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.svm import LinearSVC  # noqa: E402

from verity.inference import (  # noqa: E402
    MAX_INPUT_CHARS,
    InferenceError,
    InvalidInputError,
    ModelLoadError,
    ModelNotFoundError,
    UnsupportedLanguageError,
    UnsupportedModeError,
    VerityEngine,
    predict_message,
)
from verity.inference.language import detect_language  # noqa: E402
from verity.inference.models import MODEL_SPECS, load_bundle  # noqa: E402
from verity.inference.predictor import predict_label  # noqa: E402
from verity.inference.preprocessing import normalize_message  # noqa: E402
from verity.inference.risk import assess_risk  # noqa: E402
from verity.preprocessing.text import normalize_text  # noqa: E402

SCAM_TEXT = (
    "Dear customer, your bank account has been blocked. "
    "Verify your password at http://secure-bank-check.example.com immediately."
)
SAFE_TEXT = "Hi mum, see you at dinner tonight. Can you bring the keys?"
PROMO_TEXT = (
    "Congratulations! You won a $500 gift card. "
    "Click http://prize-claim.example.com to claim your reward now."
)
AMHARIC_SPAM_TEXT = (
    "TeleBirr: ማስጠንቀቂያ! አካውንትዎ በቅርቡ ይዘጋል። አገልግሎቱ እንዳይቋረጥ የይለፍ ቃልዎን እና "
    "ስልክ ቁጥርዎን እዚህ ያስገቡ: http://telebirr-verify-support.com/login"
)
AMHARIC_HAM_TEXT = "ሰላም! እንዴት አደርክ/ሽ? ስራ ሰላም ነው? ዛሬ አየሩ ደስ ይላል።"

# A validation-split example (not test data). The 3-class model calls it safe,
# while rule checks find credentials + impersonation categories.
CONFLICT_VAL_TEXT = (
    "Dear Customer, Your verification code is [REDACTED] Please use this code to verify "
    "your transaction and refrain from sharing it with anyone. Please note that Zain "
    "Call Centre will not contact for such request. Have a Wonderful Day"
)

_ENGINE = None


def get_engine() -> VerityEngine:
    global _ENGINE
    if _ENGINE is None:
        _ENGINE = VerityEngine()
    return _ENGINE


class TestEnglishPrediction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_three_class_scam_prediction(self):
        res = self.engine.predict(SCAM_TEXT, language="en", mode="primary")
        self.assertEqual(res["language"], "en")
        self.assertEqual(res["language_name"], "English")
        self.assertEqual(res["mode"], "three_class")
        self.assertFalse(res["experimental"])
        self.assertEqual(res["model"]["key"], "en_three_class")
        self.assertEqual(res["model"]["role"], "primary")
        self.assertEqual(res["classification"]["label"], "scam")
        self.assertEqual(res["risk"]["category"], "high")
        self.assertFalse(res["risk"]["review_recommended"])
        self.assertFalse(res["risk"]["probability_based"])
        self.assertTrue(res["recommended_action"]["steps"])
        self.assertEqual(res["warnings"], [])
        self.assertTrue(res["limitations"])
        self.assertTrue(res["explanation"]["model_evidence"]["toward_prediction"])
        self.assertTrue(res["explanation"]["indicators"])
        json.dumps(res)  # must be JSON-serializable

    def test_three_class_safe_prediction(self):
        res = self.engine.predict(SAFE_TEXT, language="en")
        self.assertEqual(res["mode"], "three_class")  # primary is three-class
        self.assertEqual(res["classification"]["label"], "safe")
        self.assertEqual(res["risk"]["category"], "low")
        self.assertFalse(res["risk"]["review_recommended"])
        self.assertEqual(res["explanation"]["indicators"], [])
        self.assertIn("No rule-based warning indicators were found", res["explanation"]["summary"])

    def test_three_class_uses_saved_pipeline_labels(self):
        bundle = self.engine.models.get("en_three_class")
        self.assertEqual(set(str(c) for c in bundle.pipeline.named_steps["clf"].classes_), {"safe", "spam", "scam"})
        for text in (SCAM_TEXT, SAFE_TEXT, PROMO_TEXT):
            expected = str(bundle.pipeline.predict([normalize_text(text, "en")])[0])
            res = self.engine.predict(text, language="en", mode="three_class")
            self.assertEqual(res["classification"]["label"], expected)
            self.assertIn(expected, {"safe", "spam", "scam"})

    def test_binary_prediction(self):
        bundle = self.engine.models.get("en_binary")
        for text in (SCAM_TEXT, SAFE_TEXT, PROMO_TEXT):
            expected = str(bundle.pipeline.predict([normalize_text(text, "en")])[0])
            res = self.engine.predict(text, language="en", mode="binary")
            self.assertEqual(res["mode"], "binary")
            self.assertEqual(res["model"]["key"], "en_binary")
            self.assertEqual(res["model"]["role"], "simplified")
            self.assertFalse(res["experimental"])
            self.assertEqual(res["classification"]["label"], expected)
            self.assertIn(expected, {"not_scam", "scam"})
            self.assertIn(res["risk"]["category"], {"high", "low", "needs_review"})
            self.assertTrue(res["explanation"]["model_evidence"]["toward_prediction"])

    def test_binary_scam_and_safe_categories(self):
        scam = self.engine.predict(SCAM_TEXT, language="en", mode="binary")
        self.assertEqual(scam["classification"]["label"], "scam")
        self.assertEqual(scam["risk"]["category"], "high")
        safe = self.engine.predict(SAFE_TEXT, language="en", mode="binary")
        self.assertEqual(safe["classification"]["label"], "not_scam")
        self.assertEqual(safe["risk"]["category"], "low")


class TestAmharicExperimentalPrediction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_amharic_spam_prediction(self):
        res = self.engine.predict(AMHARIC_SPAM_TEXT, language="auto", mode="primary")
        self.assertEqual(res["language"], "am")
        self.assertEqual(res["language_name"], "Amharic")
        self.assertEqual(res["mode"], "experimental_binary")
        self.assertTrue(res["experimental"])
        self.assertEqual(res["model"]["key"], "am_experimental")
        self.assertEqual(res["model"]["role"], "experimental")
        self.assertEqual(res["classification"]["label"], "spam")
        self.assertEqual(res["risk"]["category"], "needs_review")
        self.assertTrue(res["risk"]["review_recommended"])
        self.assertTrue(res["warnings"])  # experimental warning is required
        self.assertTrue(any("not validated" in w for w in res["warnings"]))
        self.assertTrue(any("Do not mix" in w for w in res["warnings"]))
        self.assertTrue(res["limitations"])
        self.assertEqual(res["explanation"]["indicators"], [])
        self.assertIn("English only", res["explanation"]["indicators_note"])
        self.assertIn("not validated", res["explanation"]["summary"])
        self.assertTrue(res["explanation"]["model_evidence"]["toward_prediction"])
        json.dumps(res)

    def test_amharic_ham_prediction(self):
        res = self.engine.predict(AMHARIC_HAM_TEXT, language="am", mode="binary")
        self.assertEqual(res["language"], "am")
        self.assertEqual(res["mode"], "experimental_binary")
        self.assertEqual(res["model"]["key"], "am_experimental")
        self.assertEqual(res["classification"]["label"], "ham")
        self.assertTrue(res["classification"]["display"].startswith("Ham"))
        self.assertEqual(res["risk"]["category"], "needs_review")
        self.assertTrue(res["risk"]["review_recommended"])
        self.assertTrue(any("not validated" in w for w in res["warnings"]))

    def test_amharic_matches_saved_model_and_mode_rules(self):
        bundle = self.engine.models.get("am_experimental")
        for text in (AMHARIC_SPAM_TEXT, AMHARIC_HAM_TEXT):
            expected = str(bundle.pipeline.predict([normalize_text(text, "am")])[0])
            res = self.engine.predict(text, language="am", mode="primary")
            self.assertEqual(res["classification"]["label"], expected)
            self.assertIn(expected, {"ham", "spam"})
        with self.assertRaises(UnsupportedModeError):
            self.engine.predict(AMHARIC_HAM_TEXT, language="am", mode="three_class")


class TestInputValidationAndPreprocessing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_empty_and_malformed_inputs_are_rejected(self):
        bad_inputs = [
            None,
            123,
            4.5,
            b"hello",
            ["hello"],
            "",
            "   ",
            "\n\t ",
            "\u200b",  # becomes empty after normalization
            "\x00hello",
            "\ud800",  # lone surrogate
            "a" * (MAX_INPUT_CHARS + 1),
        ]
        for bad in bad_inputs:
            with self.subTest(bad=repr(bad)[:30]):
                with self.assertRaises(InvalidInputError):
                    self.engine.predict(bad)

    def test_input_length_limit_boundary(self):
        self.assertEqual(len(normalize_message("a" * MAX_INPUT_CHARS, "en")), MAX_INPUT_CHARS)
        with self.assertRaises(InvalidInputError):
            normalize_message("a" * (MAX_INPUT_CHARS + 1), "en")

    def test_unicode_handling_and_url_email_preservation(self):
        text = "  Pay at https://Example.com/Path or mail Help@Example.COM\u200b now  "
        normalized = normalize_message(text, "en")
        self.assertEqual(normalized, "pay at https://example.com/path or mail help@example.com now")
        self.assertIn("https://example.com/path", normalized)
        self.assertIn("help@example.com", normalized)
        self.assertNotIn("\u200b", normalized)
        self.assertEqual(normalize_message("ＦＲＥＥ　ＭＯＮＥＹ", "en"), "free money")

    def test_amharic_normalization(self):
        raw = "  ሰላም!   እንዴት\u200b አደርክ/ሽ?  "
        self.assertEqual(normalize_message(raw, "am"), "ሰላም! እንዴት አደርክ/ሽ?")
        self.assertIn("http://telebirr-verify-support.com/login", normalize_message(AMHARIC_SPAM_TEXT, "am"))

    def test_amharic_text_accepted_for_amharic_language(self):
        self.assertEqual(self.engine.predict(AMHARIC_HAM_TEXT, language="am")["language"], "am")


class TestNormalizationConsistency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_engine_passes_normalized_text_to_model(self):
        raw = "  URGENT: Verify your BANK account at http://Example.com/Path\u200b NOW  "
        expected = normalize_text(raw, "en")
        self.assertNotEqual(raw, expected)
        with mock.patch("verity.inference.engine.predict_label", wraps=predict_label) as spy:
            self.engine.predict(raw, language="en", mode="three_class")
        self.assertTrue(spy.called)
        self.assertEqual(spy.call_args.args[1], expected)

    def test_engine_passes_normalized_amharic_text_to_model(self):
        raw = "  ሰላም!   እንዴት\u200b አደርክ/ሽ?  "
        expected = normalize_text(raw, "am")
        with mock.patch("verity.inference.engine.predict_label", wraps=predict_label) as spy:
            self.engine.predict(raw, language="am")
        self.assertEqual(spy.call_args.args[1], expected)

    def test_same_prediction_for_raw_and_pre_normalized_text(self):
        cases = [
            ("  URGENT: Verify your BANK account at http://Example.com/Path\u200b NOW  ", "en"),
            ("  ሰላም!   እንዴት\u200b አደርክ/ሽ?  ", "am"),
        ]
        for raw, language in cases:
            first = self.engine.predict(raw, language=language)
            second = self.engine.predict(normalize_text(raw, language), language=language)
            self.assertEqual(first["classification"], second["classification"])
            self.assertEqual(first["risk"]["category"], second["risk"]["category"])

    def test_explanation_gets_same_normalized_text(self):
        raw = "  URGENT: Verify your BANK account at http://Example.com/Path\u200b NOW  "
        expected = normalize_text(raw, "en")
        with mock.patch("verity.inference.engine.build_model_evidence", wraps=self._real_evidence()) as spy:
            self.engine.predict(raw, language="en")
        self.assertEqual(spy.call_args.args[1], expected)

    @staticmethod
    def _real_evidence():
        from verity.inference.explain import build_model_evidence

        return build_model_evidence


class TestLanguageAndModelRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_detect_language_script_heuristic(self):
        self.assertEqual(detect_language("Hello, this is a normal English message."), "en")
        self.assertEqual(detect_language(AMHARIC_HAM_TEXT), "am")
        self.assertEqual(detect_language("CBE Alert: የባንክ አካውንትዎ ተዘግቷል"), "am")
        short_amharic_with_link = "ይግቡ http://cbe-secure-logins.net/auth"
        self.assertEqual(detect_language(short_amharic_with_link), "am")
        self.assertEqual(detect_language("This is an English message with one ሰ letter"), "en")

    def test_routing_english_modes(self):
        primary = self.engine.predict(SAFE_TEXT, language="auto")
        self.assertEqual(primary["language"], "en")
        self.assertEqual(primary["model"]["key"], "en_three_class")
        self.assertEqual(primary["mode"], "three_class")

        three = self.engine.predict(SAFE_TEXT, language="en", mode="three_class")
        self.assertEqual(three["model"]["key"], "en_three_class")
        self.assertEqual(three["mode"], "three_class")

        binary = self.engine.predict(SAFE_TEXT, language="en", mode="binary")
        self.assertEqual(binary["model"]["key"], "en_binary")
        self.assertEqual(binary["mode"], "binary")

    def test_routing_amharic_and_case_insensitive_language(self):
        auto = self.engine.predict(AMHARIC_HAM_TEXT, language="auto")
        self.assertEqual(auto["language"], "am")
        self.assertEqual(auto["model"]["key"], "am_experimental")
        self.assertEqual(auto["mode"], "experimental_binary")

        upper = self.engine.predict(SAFE_TEXT, language="EN", mode="PRIMARY")
        self.assertEqual(upper["language"], "en")
        self.assertEqual(upper["model"]["key"], "en_three_class")

    def test_unsupported_languages_and_modes(self):
        for language in ("om", "fr", "amh", 123, None):
            with self.subTest(language=language):
                with self.assertRaises(UnsupportedLanguageError):
                    self.engine.predict("hello there", language=language)
        with self.assertRaises(UnsupportedLanguageError):
            self.engine.predict("hello there", language="fr")
        for mode in ("scam", "3class", "", None):
            with self.subTest(mode=mode):
                with self.assertRaises(UnsupportedModeError):
                    self.engine.predict("hello there", language="en", mode=mode)
        with self.assertRaises(UnsupportedModeError):
            self.engine.predict(AMHARIC_HAM_TEXT, language="am", mode="three_class")


class TestExplanationAndRiskFormat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_explanation_structure_for_each_mode(self):
        cases = [
            (SCAM_TEXT, "en", "three_class"),
            (SCAM_TEXT, "en", "binary"),
            (AMHARIC_SPAM_TEXT, "am", "primary"),
        ]
        for text, language, mode in cases:
            res = self.engine.predict(text, language=language, mode=mode)
            exp = res["explanation"]
            self.assertIsInstance(exp["summary"], str)
            self.assertTrue(exp["summary"])
            evidence = exp["model_evidence"]
            self.assertIn("not probabilities", evidence["note"])
            self.assertIn("do not prove fraud", evidence["note"])
            for key in ("toward_prediction", "against_prediction"):
                self.assertIsInstance(evidence[key], list)
                for item in evidence[key]:
                    self.assertEqual(set(item), {"word", "contribution"})
                    self.assertIsInstance(item["word"], str)
                    self.assertNotIn("word__", item["word"])
                    self.assertNotIn("char__", item["word"])
                    self.assertIsInstance(item["contribution"], (int, float))
            self.assertIsInstance(exp["indicators"], list)
            for indicator in exp["indicators"]:
                self.assertEqual(set(indicator), {"rule_id", "category", "description", "matches"})
            self.assertIn("do not prove", exp["indicators_note"].lower())

    def test_result_has_no_probability_or_confidence_fields(self):
        for text, language, mode in (
            (SCAM_TEXT, "en", "three_class"),
            (SAFE_TEXT, "en", "binary"),
            (AMHARIC_SPAM_TEXT, "am", "primary"),
        ):
            res = self.engine.predict(text, language=language, mode=mode)
            banned = {"probability", "probabilities", "confidence", "confidence_score", "score", "scores"}

            def walk(value, path="root"):
                if isinstance(value, dict):
                    for key, child in value.items():
                        self.assertNotIn(key, banned, f"{path}.{key}")
                        walk(child, f"{path}.{key}")
                elif isinstance(value, list):
                    for i, child in enumerate(value):
                        walk(child, f"{path}[{i}]")
                elif isinstance(value, str):
                    self.assertNotIn("% confidence", value.lower())

            walk(res)
            self.assertFalse(res["risk"]["probability_based"])
            json.dumps(res)

    def test_top_level_result_keys(self):
        res = self.engine.predict(SCAM_TEXT, language="en")
        self.assertEqual(
            set(res),
            {
                "language",
                "language_name",
                "mode",
                "experimental",
                "model",
                "classification",
                "risk",
                "explanation",
                "recommended_action",
                "warnings",
                "limitations",
            },
        )
        self.assertEqual(set(res["recommended_action"]), {"title", "steps"})
        self.assertTrue(all(isinstance(step, str) for step in res["recommended_action"]["steps"]))

    def test_ambiguous_risk_override_on_model_rule_conflict(self):
        low_one = assess_risk("en", "three_class", "safe", {"link"})
        self.assertEqual(low_one["category"], "low")
        self.assertFalse(low_one["review_recommended"])

        conflict = assess_risk("en", "three_class", "safe", {"credentials", "impersonation"})
        self.assertEqual(conflict["category"], "needs_review")
        self.assertTrue(conflict["review_recommended"])
        self.assertIn("ambiguous", conflict["description"])
        self.assertFalse(conflict["probability_based"])

        am = assess_risk("am", "experimental_binary", "ham", set())
        self.assertEqual(am["category"], "needs_review")
        self.assertTrue(am["review_recommended"])

    def test_conflict_case_end_to_end_marks_review(self):
        res = self.engine.predict(CONFLICT_VAL_TEXT, language="en")
        self.assertEqual(res["classification"]["label"], "safe")
        cats = {i["category"] for i in res["explanation"]["indicators"]}
        self.assertTrue({"credentials", "impersonation"} <= cats)
        self.assertEqual(res["risk"]["category"], "needs_review")
        self.assertTrue(res["risk"]["review_recommended"])
        self.assertTrue(res["warnings"])
        self.assertIn("human review", res["explanation"]["summary"].lower())

    def test_experimental_warning_is_always_present_for_amharic(self):
        for text in (AMHARIC_HAM_TEXT, AMHARIC_SPAM_TEXT):
            res = self.engine.predict(text, language="am")
            self.assertTrue(any("not validated for real-world Amharic scam detection" in w for w in res["warnings"]))
            limitations = " ".join(res["limitations"]).lower()
            self.assertIn("not validated for real-world amharic scam detection", limitations)
            self.assertIn("do not mix", limitations)


class TestModelLoadingFailures(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_model_file(self):
        with self.assertRaises(ModelNotFoundError):
            load_bundle(MODEL_SPECS["en_three_class"], self.dir / "missing.joblib")

    def test_engine_with_missing_model_path(self):
        engine = VerityEngine(model_paths={"en_three_class": self.dir / "missing.joblib"})
        with self.assertRaises(ModelNotFoundError):
            engine.predict("hello friend, see you tomorrow")

    def test_corrupt_model_file(self):
        bad = self.dir / "corrupt.joblib"
        bad.write_bytes(b"this is not a joblib model")
        with self.assertRaises(ModelLoadError):
            load_bundle(MODEL_SPECS["en_three_class"], bad)
        engine = VerityEngine(model_paths={"en_binary": bad})
        with self.assertRaises(ModelLoadError):
            engine.predict("hello friend, see you tomorrow", language="en", mode="binary")

    def test_wrong_object_is_rejected(self):
        wrong = self.dir / "object.joblib"
        joblib.dump({"not": "a pipeline"}, wrong)
        with self.assertRaises(ModelLoadError):
            load_bundle(MODEL_SPECS["en_three_class"], wrong)

    def test_pipeline_with_wrong_classes_is_rejected(self):
        vec = TfidfVectorizer()
        clf = LinearSVC().fit(vec.fit_transform(["hello world", "goodbye moon"]), ["x", "y"])
        pipe = Pipeline([("features", vec), ("clf", clf)])
        path = self.dir / "wrong_classes.joblib"
        joblib.dump(pipe, path)
        with self.assertRaises(ModelLoadError):
            load_bundle(MODEL_SPECS["en_three_class"], path)

    def test_pipeline_missing_steps_is_rejected(self):
        pipe = Pipeline([("features", TfidfVectorizer())])
        path = self.dir / "missing_steps.joblib"
        joblib.dump(pipe, path)
        with self.assertRaises(ModelLoadError):
            load_bundle(MODEL_SPECS["en_three_class"], path)

    def test_unknown_model_override_key_is_rejected(self):
        with self.assertRaises(InferenceError):
            VerityEngine(model_paths={"no_such_model": self.dir / "x.joblib"})


class TestConvenienceApi(unittest.TestCase):
    def test_predict_message_with_shared_engine(self):
        engine = get_engine()
        res = predict_message(SAFE_TEXT, language="en", engine=engine)
        self.assertEqual(res["language"], "en")
        self.assertEqual(res["classification"]["label"], "safe")


if __name__ == "__main__":
    unittest.main()
