"""Tests for data loading constraints and metric calculations."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.evaluation.metrics import compute_metrics  # noqa: E402
from verity.models.baseline import to_binary_labels  # noqa: E402
from verity.preprocessing.text import normalize_text  # noqa: E402


class TestMetrics(unittest.TestCase):
    def test_perfect_predictions(self):
        m = compute_metrics(["safe", "spam", "scam"], ["safe", "spam", "scam"], ["safe", "spam", "scam"])
        self.assertEqual(m["accuracy"], 1.0)
        self.assertEqual(m["macro_f1"], 1.0)
        self.assertEqual(m["confusion_matrix"]["matrix"], [[1, 0, 0], [0, 1, 0], [0, 0, 1]])

    def test_spam_mapped_to_safe_counts_as_error(self):
        m = compute_metrics(["safe", "spam", "scam"], ["safe", "safe", "scam"], ["safe", "spam", "scam"])
        self.assertAlmostEqual(m["accuracy"], round(2 / 3, 4))
        spam = next(c for c in m["per_class"] if c["label"] == "spam")
        self.assertEqual(spam["recall"], 0.0)
        self.assertEqual(spam["support"], 1)

    def test_confusion_matrix_sums_to_n(self):
        m = compute_metrics(["safe", "scam", "scam"], ["scam", "scam", "safe"], ["safe", "scam"])
        self.assertEqual(sum(sum(row) for row in m["confusion_matrix"]["matrix"]), 3)

    def test_binary_labels(self):
        out = to_binary_labels(["safe", "spam", "scam"])
        self.assertEqual(list(out), ["not_scam", "not_scam", "scam"])


class TestDatasetIntegrity(unittest.TestCase):
    """Checks that need the downloaded dataset. Skipped when data is absent."""

    @classmethod
    def setUpClass(cls):
        from verity.data.loading import load_all_splits

        try:
            cls.splits = load_all_splits()
        except FileNotFoundError:
            cls.splits = None

    def setUp(self):
        if self.splits is None:
            self.skipTest("Dataset not downloaded. Run scripts/download_datasets.py")

    def test_expected_row_counts(self):
        self.assertEqual(len(self.splits["train"]), 44130)
        self.assertEqual(len(self.splits["val"]), 2126)
        self.assertEqual(len(self.splits["test"]), 2126)

    def test_no_normalized_text_overlap_between_splits(self):
        norm = {
            name: {normalize_text(t, "en") for t in df["text"]}
            for name, df in self.splits.items()
        }
        self.assertEqual(len(norm["train"] & norm["test"]), 0)
        self.assertEqual(len(norm["train"] & norm["val"]), 0)
        self.assertEqual(len(norm["val"] & norm["test"]), 0)

    def test_test_split_is_real_messages_only(self):
        self.assertEqual(set(self.splits["test"]["origin"]), {"real"})
        self.assertEqual(set(self.splits["val"]["origin"]), {"real"})


if __name__ == "__main__":
    unittest.main()
