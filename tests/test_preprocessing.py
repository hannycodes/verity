"""Unit tests for the shared preprocessing function."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.preprocessing.text import normalize_text  # noqa: E402


class TestNormalizeText(unittest.TestCase):
    def test_lowercase_and_whitespace(self):
        self.assertEqual(normalize_text("  HELLO   World\n\tAgain "), "hello world again")

    def test_mask_tokens_are_kept(self):
        out = normalize_text("Pay now at <URL> or call <PHONE_NUMBER>")
        self.assertIn("<url>", out)
        self.assertIn("<phone_number>", out)

    def test_unicode_nfkc(self):
        # Full-width characters become normal ASCII characters.
        self.assertEqual(normalize_text("ＦＲＥＥ　ＭＯＮＥＹ"), "free money")

    def test_zero_width_removed(self):
        self.assertEqual(normalize_text("fr\u200bee money"), "fr ee money")

    def test_none_and_non_string(self):
        self.assertEqual(normalize_text(None), "")
        self.assertEqual(normalize_text(12345), "12345")

    def test_idempotent(self):
        text = "  Your ACCOUNT is blocked! Visit <URL>\u200b NOW "
        once = normalize_text(text)
        self.assertEqual(once, normalize_text(once))

    def test_amharic_not_lowercased(self):
        text = "የእርስዎ አካውንት ተዘግቷል"
        self.assertEqual(normalize_text(text, "am"), text)

    def test_unsupported_language_rejected(self):
        with self.assertRaises(ValueError):
            normalize_text("hello", "om")


if __name__ == "__main__":
    unittest.main()
