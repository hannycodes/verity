"""Tests for the prediction engine with the Naive Bayes models."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import joblib  # noqa: E402
from sklearn.feature_extraction.text import CountVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.naive_bayes import MultinomialNB  # noqa: E402
from sklearn.pipeline import Pipeline  # noqa: E402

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
SMALL_TALK_TEXT = "Hello madam how are you ?"
AMHARIC_SPAM_TEXT = (
    "TeleBirr: ማስጠንቀቂያ! አካውንትዎ በቅርቡ ይዘጋል። አገልግሎቱ እንዳይቋረጥ የይለፍ ቃልዎን እና "
    "ስልክ ቁጥርዎን እዚህ ያስገቡ: http://telebirr-verify-support.com/login"
)
AMHARIC_HAM_TEXT = "ሰላም! እንዴት አደርክ/ሽ? ስራ ሰላም ነው? ዛሬ አየሩ ደስ ይላል።"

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

    def test_scam_prediction(self):
        res = self.engine.predict(SCAM_TEXT, language="en")
        self.assertEqual(res["language"], "en")
        self.assertEqual(res["mode"], "three_class")
        self.assertFalse(res["experimental"])
        self.assertEqual(res["model"]["key"], "en_naive_bayes")
        self.assertEqual(res["classification"]["label"], "scam")
        self.assertEqual(res["risk"]["category"], "high")
        self.assertFalse(res["risk"]["probability_based"])
        self.assertTrue(res["recommended_action"]["steps"])
        self.assertTrue(res["explanation"]["model_evidence"]["toward_prediction"])
        self.assertTrue(res["explanation"]["indicators"])
        json.dumps(res)

    def test_safe_prediction(self):
        res = self.engine.predict(SAFE_TEXT, language="en")
        self.assertEqual(res["classification"]["label"], "safe")
        self.assertEqual(res["risk"]["category"], "low")
        self.assertEqual(res["explanation"]["indicators"], [])
        self.assertFalse(res["explanation"]["small_talk"])

    def test_clear_small_talk_is_safe_without_model(self):
        res = self.engine.predict(SMALL_TALK_TEXT, language="en")
        self.assertEqual(res["classification"]["label"], "safe")
        self.assertEqual(res["risk"]["category"], "low")
        self.assertTrue(res["explanation"]["small_talk"])
        self.assertIn("small-talk", res["explanation"]["summary"].lower())
        self.assertEqual(res["explanation"]["model_evidence"]["toward_prediction"], [])

    def test_model_prediction_matches_saved_labels(self):
        bundle = self.engine.models.get("en_naive_bayes")
        self.assertEqual(set(str(c) for c in bundle.pipeline.named_steps["clf"].classes_), {"safe", "spam", "scam"})
        for text in (SCAM_TEXT, SAFE_TEXT, PROMO_TEXT):
            expected = str(bundle.pipeline.predict([normalize_text(text, "en")])[0])
            res = self.engine.predict(text, language="en")
            self.assertEqual(res["classification"]["label"], expected)
            self.assertIn(expected, {"safe", "spam", "scam"})


class TestAmharicPrediction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_amharic_spam_prediction(self):
        res = self.engine.predict(AMHARIC_SPAM_TEXT, language="auto")
        self.assertEqual(res["language"], "am")
        self.assertEqual(res["mode"], "experimental_binary")
        self.assertTrue(res["experimental"])
        self.assertEqual(res["model"]["key"], "am_naive_bayes")
        self.assertEqual(res["classification"]["label"], "spam")
        self.assertEqual(res["classification"]["display"], "Spam")
        self.assertEqual(res["risk"]["category"], "needs_review")
        self.assertTrue(res["risk"]["review_recommended"])
        self.assertTrue(any("not validated" in w for w in res["warnings"]))
        self.assertIn("not validated", res["explanation"]["summary"])
        self.assertTrue(res["explanation"]["model_evidence"]["toward_prediction"])
        json.dumps(res)

    def test_amharic_ham_is_shown_as_not_spam(self):
        res = self.engine.predict(AMHARIC_HAM_TEXT, language="am")
        self.assertEqual(res["classification"]["label"], "ham")
        self.assertEqual(res["classification"]["display"], "Not spam")
        self.assertEqual(res["risk"]["category"], "needs_review")
        self.assertTrue(any("'ham'" in w for w in res["warnings"]))

    def test_amharic_has_only_one_model(self):
        with self.assertRaises(UnsupportedModeError):
            self.engine.predict(AMHARIC_HAM_TEXT, language="am", mode="three_class")


class TestInputValidationAndPreprocessing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_bad_inputs_are_rejected(self):
        bad_inputs = [None, 123, b"hello", [""], "", "   ", "\u200b", "\x00hello", "\ud800", "a" * (MAX_INPUT_CHARS + 1)]
        for bad in bad_inputs:
            with self.subTest(bad=repr(bad)[:30]):
                with self.assertRaises(InvalidInputError):
                    self.engine.predict(bad)

    def test_input_length_boundary(self):
        self.assertEqual(len(normalize_message("a" * MAX_INPUT_CHARS, "en")), MAX_INPUT_CHARS)
        with self.assertRaises(InvalidInputError):
            normalize_message("a" * (MAX_INPUT_CHARS + 1), "en")

    def test_unicode_and_amharic_normalization(self):
        self.assertEqual(
            normalize_message("  Pay at https://Example.com/Path or mail Help@Example.COM\u200b now  ", "en"),
            "pay at https://example.com/path or mail help@example.com now",
        )
        self.assertEqual(normalize_message("  ሰላም!   እንዴት\u200b አደርክ/ሽ?  ", "am"), "ሰላም! እንዴት አደርክ/ሽ?")

    def test_engine_passes_normalized_text_to_model(self):
        raw = "  URGENT: Verify your BANK account at http://Example.com/Path\u200b NOW  "
        with mock.patch("verity.inference.engine.predict_label", wraps=predict_label) as spy:
            self.engine.predict(raw, language="en")
        self.assertEqual(spy.call_args.args[1], normalize_text(raw, "en"))


class TestLanguageAndRouting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_detect_language(self):
        self.assertEqual(detect_language("Hello, this is a normal English message."), "en")
        self.assertEqual(detect_language(AMHARIC_HAM_TEXT), "am")
        self.assertEqual(detect_language("This is an English message with one ሰ letter"), "en")

    def test_routing(self):
        en = self.engine.predict(SAFE_TEXT, language="auto")
        self.assertEqual(en["language"], "en")
        self.assertEqual(en["model"]["key"], "en_naive_bayes")
        am = self.engine.predict(AMHARIC_HAM_TEXT, language="auto")
        self.assertEqual(am["language"], "am")
        self.assertEqual(am["model"]["key"], "am_naive_bayes")

    def test_unsupported_languages_and_modes(self):
        for language in ("om", "fr", "amh", 123, None):
            with self.subTest(language=language):
                with self.assertRaises(UnsupportedLanguageError):
                    self.engine.predict("hello there", language=language)
        for mode in ("binary", "three_class", "scam", "", None):
            with self.subTest(mode=mode):
                with self.assertRaises(UnsupportedModeError):
                    self.engine.predict("hello there", language="en", mode=mode)


class TestResultFormat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = get_engine()

    def test_result_keys_and_evidence_shape(self):
        for text, language in ((SCAM_TEXT, "en"), (AMHARIC_SPAM_TEXT, "am")):
            res = self.engine.predict(text, language=language)
            self.assertEqual(
                set(res),
                {"language", "language_name", "mode", "experimental", "model", "classification",
                 "risk", "explanation", "recommended_action", "warnings", "limitations"},
            )
            evidence = res["explanation"]["model_evidence"]
            self.assertIn("not probabilities", evidence["note"])
            for key in ("toward_prediction", "against_prediction"):
                for item in evidence[key]:
                    self.assertEqual(set(item), {"word", "contribution"})
                    self.assertIsInstance(item["word"], str)
                    self.assertNotIn("word__", item["word"])
                    self.assertNotIn("char__", item["word"])
            for indicator in res["explanation"]["indicators"]:
                self.assertEqual(set(indicator), {"rule_id", "category", "description", "matches"})

    def test_no_probability_or_confidence_fields(self):
        res = self.engine.predict(SCAM_TEXT, language="en")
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

    def test_risk_conflict_is_review(self):
        one = assess_risk("en", "three_class", "safe", {"link"})
        self.assertEqual(one["category"], "low")
        conflict = assess_risk("en", "three_class", "safe", {"credentials", "impersonation"})
        self.assertEqual(conflict["category"], "needs_review")
        self.assertTrue(conflict["review_recommended"])
        am = assess_risk("am", "experimental_binary", "ham", set())
        self.assertEqual(am["category"], "needs_review")


class TestModelLoadingFailures(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_and_corrupt_files(self):
        with self.assertRaises(ModelNotFoundError):
            load_bundle(MODEL_SPECS["en_naive_bayes"], self.dir / "missing.joblib")
        bad = self.dir / "corrupt.joblib"
        bad.write_bytes(b"not a model")
        with self.assertRaises(ModelLoadError):
            load_bundle(MODEL_SPECS["en_naive_bayes"], bad)
        wrong = self.dir / "object.joblib"
        joblib.dump({"not": "a pipeline"}, wrong)
        with self.assertRaises(ModelLoadError):
            load_bundle(MODEL_SPECS["en_naive_bayes"], wrong)

    def test_wrong_classes_and_wrong_classifier_are_rejected(self):
        texts = ["hello world", "goodbye moon", "win a prize"]
        vec = CountVectorizer()
        clf = MultinomialNB().fit(vec.fit_transform(texts), ["x", "y", "z"])
        path = self.dir / "wrong_classes.joblib"
        joblib.dump(Pipeline([("features", vec), ("clf", clf)]), path)
        with self.assertRaises(ModelLoadError):
            load_bundle(MODEL_SPECS["en_naive_bayes"], path)

        vec2 = CountVectorizer()
        clf2 = LogisticRegression().fit(vec2.fit_transform(texts), ["safe", "spam", "scam"])
        path2 = self.dir / "wrong_clf.joblib"
        joblib.dump(Pipeline([("features", vec2), ("clf", clf2)]), path2)
        with self.assertRaises(ModelLoadError):
            load_bundle(MODEL_SPECS["en_naive_bayes"], path2)

    def test_missing_steps_and_unknown_override(self):
        path = self.dir / "missing_steps.joblib"
        joblib.dump(Pipeline([("features", CountVectorizer())]), path)
        with self.assertRaises(ModelLoadError):
            load_bundle(MODEL_SPECS["en_naive_bayes"], path)
        with self.assertRaises(InferenceError):
            VerityEngine(model_paths={"no_such_model": self.dir / "x.joblib"})

    def test_engine_with_missing_model_path(self):
        engine = VerityEngine(model_paths={"en_naive_bayes": self.dir / "missing.joblib"})
        with self.assertRaises(ModelNotFoundError):
            engine.predict("hello friend, see you tomorrow")


class TestConvenienceApi(unittest.TestCase):
    def test_predict_message_with_shared_engine(self):
        res = predict_message(SAFE_TEXT, language="en", engine=get_engine())
        self.assertEqual(res["classification"]["label"], "safe")


if __name__ == "__main__":
    unittest.main()
