"""Tests for rules, small-talk cleaning, and split guards."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.data.loading import DEVELOPMENT_SPLITS  # noqa: E402
from verity.explanation.rules import detect_indicators, indicator_categories  # noqa: E402
from verity.preprocessing.smalltalk import (  # noqa: E402
    is_harmless_small_talk,
    is_normal_conversation,
    is_small_talk,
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


class TestSmallTalk(unittest.TestCase):
    def test_greetings_are_small_talk(self):
        for text in ("How are you?", "Hello madam how are you ?", "Good morning, hope you are well.", "Thanks!"):
            self.assertTrue(is_small_talk(text), text)

    def test_offers_are_not_harmless_small_talk(self):
        self.assertTrue(is_small_talk("Good morning, you won a free prize"))
        self.assertFalse(is_harmless_small_talk("Good morning, you won a free prize"))
        self.assertFalse(is_harmless_small_talk("How are you? Click http://x.com to claim your prize"))
        self.assertFalse(is_small_talk("Your OTP code is 4821. Do not share it with anyone."))

    def test_only_safe_rows_are_removed_as_normal_conversation(self):
        self.assertTrue(is_normal_conversation("safe", "chat_friend", "hey how are you"))
        self.assertTrue(is_normal_conversation("safe", "friends", "see you soon"))
        self.assertTrue(is_normal_conversation("safe", "personal", "How are you today?"))
        self.assertFalse(is_normal_conversation("safe", "otp_code", "Your code is 1234"))
        self.assertFalse(is_normal_conversation("scam", "personal", "How are you? You won a prize"))
        self.assertFalse(is_normal_conversation("safe", "bank_alert", "Your account balance is 500"))


class TestSplitAndScriptGuards(unittest.TestCase):
    def test_development_loader_has_no_test_split(self):
        self.assertEqual(set(DEVELOPMENT_SPLITS), {"train", "val"})

    def test_training_script_never_loads_test_split(self):
        source = (ROOT / "scripts" / "train_simple_models.py").read_text(encoding="utf-8")
        self.assertNotIn("load_all_splits", source)
        self.assertNotIn('load_split("test"', source)
        self.assertNotIn("load_split('test'", source)
        self.assertNotIn('f"{split}.csv" for split in ("train", "val", "test")', source)
        self.assertIn('for split in ("train", "val")', source)


if __name__ == "__main__":
    unittest.main()
