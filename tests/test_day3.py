"""Tests for Day 3: rules, linear explanations, experiment configs, and split guards."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sklearn.pipeline import Pipeline  # noqa: E402
from sklearn.svm import LinearSVC  # noqa: E402

from verity.explanation.linear import explain_prediction, top_model_features  # noqa: E402
from verity.explanation.rules import detect_indicators, indicator_categories  # noqa: E402
from verity.experiments.feature_configs import FEATURE_CONFIGS  # noqa: E402
from verity.models.baseline import (  # noqa: E402
    make_classifier,
    make_vectorizer,
    to_binary_labels,
)


class TestRules(unittest.TestCase):
    def test_no_indicators_for_plain_message(self):
        self.assertEqual(detect_indicators("Hi mum, see you at dinner tonight.", "en"), [])

    def test_typical_scam_indicators(self):
        text = "URGENT: Dear customer, your bank account is blocked. Verify your password at <URL> immediately."
        cats = indicator_categories(text)
        self.assertTrue({"link", "urgency", "finance", "credentials", "impersonation"} <= cats)

    def test_matches_are_unique_and_limited(self):
        found = detect_indicators("visit <url> and <url> again", "en")
        link = next(i for i in found if i["rule_id"] == "placeholder_url")
        self.assertEqual(link["matches"], ["<url>"])

    def test_unsupported_language_rejected(self):
        with self.assertRaises(ValueError):
            detect_indicators("hello", "am")


class TestLinearExplanation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        texts = [
            "win a free prize now click <url>",
            "urgent your bank account is blocked verify password",
            "claim your lottery winnings today at <url>",
            "hi mum see you at dinner tonight",
            "meeting moved to tomorrow morning",
            "can you send me the report before lunch",
        ]
        labels = ["scam", "scam", "scam", "safe", "safe", "safe"]

        vec = make_vectorizer(word_ngram=(1, 1), char_ngram=None, word_max_features=200, min_df=1)
        clf = LinearSVC(C=1.0).fit(vec.fit_transform(texts), labels)
        cls.pipe3 = Pipeline([("features", vec), ("clf", clf)])

        vec_b = make_vectorizer(word_ngram=(1, 1), char_ngram=None, word_max_features=200, min_df=1)
        clf_b = LinearSVC(C=1.0).fit(vec_b.fit_transform(texts), to_binary_labels(labels))
        cls.pipeb = Pipeline([("features", vec_b), ("clf", clf_b)])

    def test_multiclass_explanation_is_exact(self):
        res = explain_prediction(self.pipe3, "win a free prize click <url>")
        self.assertTrue(res["score_matches_signed_sum"])
        self.assertIn(res["predicted_label"], ("safe", "scam"))
        self.assertTrue(all(i["contribution"] > 0 for i in res["top_positive"]))
        self.assertTrue(all(i["contribution"] < 0 for i in res["top_negative"]))
        self.assertIn("win", [i["feature"] for i in res["top_word_positive"]])

    def test_binary_explanation_is_exact(self):
        res = explain_prediction(self.pipeb, "win a free prize click <url>")
        self.assertTrue(res["score_matches_signed_sum"])
        self.assertIn(res["predicted_label"], ("not_scam", "scam"))
        self.assertEqual(set(res["scores"].keys()), {"not_scam", "scam"})

    def test_top_features_returns_words(self):
        top = top_model_features(self.pipe3, "scam", top_k=5)
        self.assertEqual(len(top["positive_word_features"]), 5)
        self.assertNotIn("char", " ".join(i["feature"] for i in top["positive_word_features"]))

    def test_class_weight_parameter_is_passed(self):
        clf = make_classifier("linear_svc", 1.0, class_weight="balanced")
        self.assertEqual(clf.get_params()["class_weight"], "balanced")


class TestExperimentsAndTestFreeze(unittest.TestCase):
    def test_feature_configs_are_unique(self):
        ids = [c["id"] for c in FEATURE_CONFIGS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 5)

    def test_baseline_config_matches_defaults(self):
        cfg = FEATURE_CONFIGS[0]["vectorizer"]
        default = dict(word_ngram=(1, 2), char_ngram=(3, 5), word_max_features=30_000, char_max_features=150_000, min_df=2)
        self.assertEqual(cfg, default)

    def test_development_loader_has_no_test_split(self):
        from verity.data.loading import DEVELOPMENT_SPLITS

        self.assertEqual(set(DEVELOPMENT_SPLITS), {"train", "val"})

    def test_day3_scripts_do_not_load_test_split(self):
        scripts = [
            "run_feature_experiments.py",
            "run_origin_experiment.py",
            "analyze_validation_errors.py",
            "select_and_save_final.py",
            "explain_examples.py",
        ]
        for name in scripts:
            source = (ROOT / "scripts" / name).read_text(encoding="utf-8")
            self.assertNotIn("load_all_splits", source, name)
            self.assertNotIn('load_split("test"', source, name)
            self.assertNotIn("load_split('test'", source, name)


if __name__ == "__main__":
    unittest.main()
