"""Tests for Day 4: Amharic cleaning, grouping, leakage-safe splitting, and guards."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from verity.amharic import dataset as am_dataset  # noqa: E402
from verity.amharic.baselines import (  # noqa: E402
    fit_length_threshold,
    predict_length,
    predict_url,
)
from verity.amharic.cleaning import (  # noqa: E402
    SIMILARITY_THRESHOLD,
    assign_groups,
    canonicalize_raw,
    extract_urls,
    grouped_stratified_split,
    has_url,
    leakage_audit,
    mask_urls,
    near_duplicate_pairs_table,
    similarity_matrix,
    template_key,
)
from verity.preprocessing.text import normalize_text  # noqa: E402


class TestAmharicPreprocessing(unittest.TestCase):
    def test_prepare_message_keeps_ethiopic_and_collapses_space(self):
        text = "  ሰላም   ደህና\u200b ነህ?  "
        self.assertEqual(am_dataset.prepare_message(text), "ሰላም ደህና ነህ?")

    def test_prepare_message_does_not_lowercase(self):
        text = "CBE Alert: የባንክ አካውንት"
        self.assertEqual(am_dataset.prepare_message(text), text)

    def test_shared_normalizer_accepts_amharic(self):
        self.assertEqual(normalize_text("  ሰላም   ደህና  ", "am"), "ሰላም ደህና")

    def test_url_detection_ignores_email_addresses(self):
        self.assertFalse(has_url("ለመረጃ info.afromillion@gmail.com ይላኩ"))
        self.assertEqual(extract_urls("ለመረጃ info.afromillion@gmail.com ይላኩ"), [])
        self.assertTrue(has_url("ይግቡ http://cbe-secure-logins.net/auth"))
        self.assertTrue(has_url("ይግቡ www.example.com"))
        self.assertTrue(has_url("ይግቡ cbe-secure-logins.net"))
        self.assertEqual(
            extract_urls("ይግቡ http://cbe-secure-logins.net/auth ወይም www.bank.com"),
            ["http://cbe-secure-logins.net/auth", "www.bank.com"],
        )

    def test_mask_urls_keeps_email_addresses(self):
        text = "ይግቡ http://bad.example.net/auth ወይም ይላኩ info@example.com"
        self.assertEqual(mask_urls(text, "<url>"), "ይግቡ <url> ወይም ይላኩ info@example.com")
        self.assertEqual(mask_urls(text, ""), "ይግቡ ወይም ይላኩ info@example.com")

    def test_template_key_masks_links_digits_and_emails(self):
        a = template_key("የባንክ መልእክት 123 http://a.com ይላኩ info@x.com")
        b = template_key("የባንክ መልእክት 456 http://b.org ይላኩ other@y.org")
        self.assertEqual(a, b)
        self.assertIn("<url>", a)
        self.assertIn("<num>", a)
        self.assertIn("<email>", a)


class TestDeduplication(unittest.TestCase):
    def test_exact_and_whitespace_duplicates_are_removed(self):
        raw = pd.DataFrame({
            "label": ["ham", "ham", "spam", "spam"],
            "message": [
                "ሰላም እንዴት ነህ?",
                "  ሰላም   እንዴት ነህ? ",
                "እንኳን ደስ አለዎት http://x.com",
                "እንኳን ደስ አለዎት http://x.com",
            ],
        })
        cleaned, stats = canonicalize_raw(raw)
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(stats["raw_rows"], 4)
        self.assertEqual(stats["duplicate_rows_removed"], 2)
        self.assertEqual(stats["duplicate_rows_removed_by_label"], {"ham": 1, "spam": 1})
        self.assertEqual(cleaned["label"].value_counts().to_dict(), {"ham": 1, "spam": 1})

    def test_label_conflict_is_removed(self):
        raw = pd.DataFrame({
            "label": ["ham", "spam", "ham"],
            "message": ["የባንክ መልእክት", "የባንክ መልእክት", "ሰላም ደህና ነህ?"],
        })
        cleaned, stats = canonicalize_raw(raw)
        self.assertEqual(stats["label_conflict_messages_removed"], 1)
        self.assertEqual(stats["label_conflict_rows_removed"], 2)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned.iloc[0]["label"], "ham")

    def test_empty_message_is_removed(self):
        raw = pd.DataFrame({"label": ["ham", "spam"], "message": ["   ", "ሰላም ደህና ነህ?"]})
        cleaned, stats = canonicalize_raw(raw)
        self.assertEqual(stats["empty_rows_removed"], 1)
        self.assertEqual(len(cleaned), 1)


def _toy_raw():
    """Small labeled set with duplicate templates and near-duplicate variants."""
    ham = [
        "ሰላም እንዴት ነህ ዛሬ ምን ታደርጋለህ",
        "ሰላም እንዴት ነህ ዛሬ ምን ታደርጋለህ ጓደኛዬ",
        "እሺ እንግዲያውስ ነገ እንገናኝ",
        "እሺ እንግዲያውስ ነገ እንገናኝ በሰዓቱ",
        "ምሳ በልተሃል ዛሬ ምን በላን",
        "ምሳ በልተሃል ዛሬ ምን በላን ትላንትና",
        "የልጄን ትምህርት ክፍያ ከፍያለሁ ደረሰኝ ያዝኩ",
        "የልጄን ትምህርት ክፍያ ከፍያለሁ ደረሰኝ ያዝኩ ለሪከርድ",
        "መልካም ምሽት ደህና እደር",
        "መልካም ምሽት ደህና እደር ነገ እንገናኝ",
    ]
    spam = [
        "እንኳን ደስ አለዎት የ5 ሺህ ብር ሽልማት አሸንፈዋል ዛሬ ይውሰዱ",
        "እንኳን ደስ አለዎት የ5 ሺህ ብር ሽልማት አሸንፈዋል ዛሬ ይውሰዱ አስቸኳይ",
        "የባንክ አካውንትዎ ተዘግቷል አሁን ይግቡ http://bank-secure.example.net/login",
        "የባንክ አካውንትዎ ተዘግቷል አሁን ይግቡ http://other-secure.example.org/verify",
        "የቴሌብር አካውንትዎ ተዘግቷል አሁን ይግቡ http://telebirr-verify.example.com/login",
        "የቴሌብር አካውንትዎ ተዘግቷል አሁን ይግቡ http://telebirr-help.example.org/login አስቸኳይ",
        "በቤትዎ ሆነው በወር 30000 ብር ይስሩ የዋትስአፕ ቁጥር 0910101010",
        "በቤትዎ ሆነው በወር 30000 ብር ይስሩ የዋትስአፕ ቁጥር 0910101010 ያግኙ",
        "የሎተሪ ሽልማት 500000 ብር አሸንፈዋል መረጃዎን ይላኩ",
        "የሎተሪ ሽልማት 500000 ብር አሸንፈዋል መረጃዎን ይላኩ አስቸኳይ",
    ]
    return pd.DataFrame({"label": ["ham"] * len(ham) + ["spam"] * len(spam), "message": ham + spam})


class TestGroupingAndSplit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cleaned, _ = canonicalize_raw(_toy_raw())
        cls.cleaned = cleaned
        cls.grouped, cls.sim = assign_groups(cleaned, threshold=SIMILARITY_THRESHOLD)
        cls.split = grouped_stratified_split(cls.grouped, seed=42)

    def test_similar_variants_share_a_group(self):
        df = self.grouped
        first = df[df["message"].str.startswith("ሰላም እንዴት ነህ")]
        self.assertGreaterEqual(len(first), 2)
        self.assertEqual(first["group_id"].nunique(), 1)

    def test_link_and_digit_variants_share_a_template_group(self):
        df = self.grouped
        bank = df[df["message"].str.contains("የባንክ አካውንትዎ ተዘግቷል", regex=False)]
        self.assertGreaterEqual(len(bank), 2)
        self.assertEqual(bank["group_id"].nunique(), 1)

    def test_unrelated_messages_are_in_different_groups(self):
        df = self.grouped
        a = df[df["message"].str.startswith("የልጄን ትምህርት")].iloc[0]["group_id"]
        b = df[df["message"].str.startswith("መልካም ምሽት")].iloc[0]["group_id"]
        self.assertNotEqual(a, b)

    def test_whole_groups_stay_in_one_split(self):
        spans = self.split.groupby("group_id")["split"].nunique()
        self.assertTrue((spans == 1).all())

    def test_all_splits_have_both_labels(self):
        for name in ("train", "val", "test"):
            part = self.split[self.split["split"] == name]
            self.assertFalse(part.empty, name)
            self.assertEqual(set(part["label"]), {"ham", "spam"}, name)

    def test_split_is_deterministic(self):
        again = grouped_stratified_split(self.grouped, seed=42)
        pd.testing.assert_series_equal(self.split["split"], again["split"])

    def test_no_high_similarity_pair_crosses_splits(self):
        df = self.split.reset_index(drop=True)
        split = df["split"].to_numpy()
        pair_i, pair_j = np.where(np.triu(self.sim, k=1) >= SIMILARITY_THRESHOLD)
        crossing = int((split[pair_i] != split[pair_j]).sum())
        self.assertEqual(crossing, 0)

    def test_leakage_audit_is_clean(self):
        audit = leakage_audit(self.split, self.sim, SIMILARITY_THRESHOLD)
        self.assertTrue(audit["check_zero_for_duplicates_templates_groups"])
        self.assertEqual(audit["groups_spanning_multiple_splits"], 0)
        self.assertEqual(audit["cross_split_near_duplicate_pairs"][f"{SIMILARITY_THRESHOLD:.2f}"], 0)

    def test_related_pairs_table_marks_same_group_and_split(self):
        pairs = near_duplicate_pairs_table(self.split, self.sim, SIMILARITY_THRESHOLD)
        self.assertFalse(pairs.empty)
        self.assertTrue(pairs["same_split"].all())
        self.assertTrue(pairs["same_group"].all())

    def test_similarity_matrix_is_symmetric_with_unit_diagonal(self):
        self.assertTrue(np.allclose(self.sim, self.sim.T, atol=1e-5))
        self.assertTrue(np.allclose(np.diag(self.sim), 1.0, atol=1e-5))


class TestShortcutHelpers(unittest.TestCase):
    def test_url_predictor_ignores_email_only_message(self):
        pred = predict_url(["ለመረጃ info@example.com ይላኩ", "ይግቡ http://bad.example.net"])
        self.assertEqual(pred.tolist(), ["ham", "spam"])

    def test_length_threshold_learned_on_train(self):
        texts = ["አጭር", "ጥቂት ቃላት ብቻ", "ይህ በጣም ረጅም የማጭበርበሪያ መልእክት ነው አሁን ይግቡ", "ሌላ ረጅም የማጭበርበሪያ መልእክት አስቸኳይ"]
        labels = ["ham", "ham", "spam", "spam"]
        threshold = fit_length_threshold(texts, labels)
        pred = predict_length(texts, threshold)
        self.assertEqual(pred.tolist(), labels)


class TestRawFileProtection(unittest.TestCase):
    def test_existing_file_with_wrong_hash_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            target = dest / am_dataset.FILE_NAME
            target.write_text("original but not the dataset", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                am_dataset.download_amharic_dataset(dest_dir=dest)
            self.assertEqual(target.read_text(encoding="utf-8"), "original but not the dataset")


class TestEnglishIsolationGuards(unittest.TestCase):
    """Day 4 code must not touch the frozen English dataset."""

    def test_day4_code_does_not_reference_english_loaders(self):
        files = list((ROOT / "src" / "verity" / "amharic").glob("*.py"))
        files += [
            ROOT / "scripts" / "download_amharic.py",
            ROOT / "scripts" / "run_amharic_dataset.py",
            ROOT / "scripts" / "run_amharic_baselines.py",
        ]
        banned = ("load_split", "load_all_splits", "load_development_splits", "scam_shield")
        for path in files:
            text = path.read_text(encoding="utf-8")
            for token in banned:
                self.assertNotIn(token, text, f"{path.name} contains banned token {token!r}")

    def test_threshold_is_in_safe_range(self):
        self.assertGreaterEqual(SIMILARITY_THRESHOLD, 0.5)
        self.assertLess(SIMILARITY_THRESHOLD, 1.0)


class TestAmharicDatasetFiles(unittest.TestCase):
    """Checks that need the downloaded dataset. Skipped when data is absent."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.raw = am_dataset.load_raw_amharic()
        except FileNotFoundError:
            cls.raw = None
            return
        cls.manifest = json.loads(
            (am_dataset.raw_dir() / am_dataset.MANIFEST_NAME).read_text(encoding="utf-8")
        )
        try:
            from verity.amharic.cleaning import load_cleaned_amharic

            cls.cleaned = load_cleaned_amharic()
        except FileNotFoundError:
            cls.cleaned = None

    def setUp(self):
        if self.raw is None:
            self.skipTest("Amharic raw data not downloaded. Run scripts/download_amharic.py")

    def test_raw_file_hash_matches_pinned_value(self):
        self.assertEqual(am_dataset.sha256_of(am_dataset.raw_csv_path()), am_dataset.EXPECTED_SHA256)
        self.assertEqual(self.manifest["file"]["sha256"], am_dataset.EXPECTED_SHA256)
        self.assertEqual(self.manifest["doi"], am_dataset.DOI)
        self.assertEqual(self.manifest["license"], "CC BY 4.0")

    def test_raw_row_counts(self):
        self.assertEqual(len(self.raw), 2540)
        self.assertEqual(self.raw["label"].value_counts().to_dict(), {"ham": 1270, "spam": 1270})

    def test_cleaned_dataset_invariants(self):
        if self.cleaned is None:
            self.skipTest("Cleaned Amharic data not built. Run scripts/run_amharic_dataset.py")
        df = self.cleaned
        self.assertEqual(len(df), 1533)
        self.assertEqual(df["message"].nunique(), len(df))
        self.assertEqual(set(df["split"]), {"train", "val", "test"})
        for split_name, counts in (("train", (1069, 539, 530)), ("val", (233, 117, 116)), ("test", (231, 117, 114))):
            part = df[df["split"] == split_name]
            self.assertEqual(len(part), counts[0], split_name)
            self.assertEqual(part["label"].value_counts().to_dict(), {"ham": counts[1], "spam": counts[2]})
        # No duplicate text or group crosses splits.
        for a in ("train", "val", "test"):
            for b in ("train", "val", "test"):
                if a < b:
                    sa, sb = df[df["split"] == a], df[df["split"] == b]
                    self.assertEqual(len(set(sa["message"]) & set(sb["message"])), 0)
                    self.assertEqual(len(set(sa["group_id"]) & set(sb["group_id"])), 0)
        self.assertTrue((df.groupby("group_id")["split"].nunique() == 1).all())
        self.assertEqual(df["group_id"].nunique(), 996)


if __name__ == "__main__":
    unittest.main()
