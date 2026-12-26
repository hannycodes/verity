"""Small, fixed feature configurations for the Day 3 validation experiments.

All fitting and model selection uses train for fitting and validation for
comparison. The official test split is never loaded here.
"""

from __future__ import annotations

FEATURE_CONFIGS: list[dict] = [
    {
        "id": "F0_baseline",
        "description": "Day 2 baseline: word 1-2 (30k) + char 3-5 (150k), min_df=2",
        "vectorizer": dict(word_ngram=(1, 2), char_ngram=(3, 5), word_max_features=30_000, char_max_features=150_000, min_df=2),
    },
    {
        "id": "F1_word_only",
        "description": "Word 1-2 grams only (30k), min_df=2",
        "vectorizer": dict(word_ngram=(1, 2), char_ngram=None, word_max_features=30_000, min_df=2),
    },
    {
        "id": "F2_char_only",
        "description": "Character 3-5 grams only (150k), min_df=2",
        "vectorizer": dict(word_ngram=None, char_ngram=(3, 5), char_max_features=150_000, min_df=2),
    },
    {
        "id": "F3_min_df_1",
        "description": "Baseline features with min_df=1 (keep rare terms)",
        "vectorizer": dict(word_ngram=(1, 2), char_ngram=(3, 5), word_max_features=30_000, char_max_features=150_000, min_df=1),
    },
    {
        "id": "F4_more_features",
        "description": "More features: word 1-2 (50k) + char 3-5 (300k), min_df=2",
        "vectorizer": dict(word_ngram=(1, 2), char_ngram=(3, 5), word_max_features=50_000, char_max_features=300_000, min_df=2),
    },
    {
        "id": "F5_wider_ngrams",
        "description": "Wider n-grams: word 1-3 (30k) + char 3-6 (200k), min_df=2",
        "vectorizer": dict(word_ngram=(1, 3), char_ngram=(3, 6), word_max_features=30_000, char_max_features=200_000, min_df=2),
    },
]

CLASS_WEIGHTS: list[str | None] = [None, "balanced"]
