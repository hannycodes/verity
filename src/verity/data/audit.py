"""Leakage audit for the dataset splits.

The Scam Shield authors already removed duplicates and kept template twins
in one split, so we keep their splits unchanged. This module checks that claim
and records a manifest for reproducibility.

Two checks:
  1. Exact and normalized duplicate overlap between splits (after normalization).
  2. Near-duplicate check: nearest neighbor between each validation/test message
     and all training messages, using character 4-5 gram similarity.
"""

from __future__ import annotations

import hashlib
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import HashingVectorizer

from verity.config import SPLITS_DIR
from verity.preprocessing.text import normalize_text


def _hash_rows(texts: list[str]) -> str:
    joined = "\n".join(texts).encode("utf-8")
    return hashlib.sha256(joined).hexdigest()


def write_split_manifest(splits: dict[str, pd.DataFrame], dataset_id: str) -> dict:
    """Save row counts and content hashes for each split (splits are unchanged)."""
    SPLITS_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "dataset_id": dataset_id,
        "policy": "Author splits kept unchanged. No rows added, moved, or removed.",
        "splits": {},
    }
    for name, df in splits.items():
        normalized = [normalize_text(t, "en") for t in df["text"]]
        manifest["splits"][name] = {
            "rows": int(len(df)),
            "label_counts": {k: int(v) for k, v in df["label"].value_counts().items()},
            "normalized_text_sha256": _hash_rows(normalized),
        }
    path = SPLITS_DIR / f"{dataset_id}_split_manifest.json"
    import json

    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def near_duplicate_report(
    train_norm: list[str],
    other_norm: list[str],
    thresholds: tuple[float, ...] = (0.8, 0.9, 0.95, 0.99),
    chunk_size: int = 256,
) -> dict:
    """For each message in `other`, find the most similar training message.

    Similarity is cosine similarity of L2-normalized character 4-5 gram counts
    (HashingVectorizer). This is a screening check, not a proof of duplication.
    """
    vectorizer = HashingVectorizer(
        analyzer="char_wb",
        ngram_range=(4, 5),
        n_features=2**20,
        alternate_sign=False,
        norm="l2",
        lowercase=False,
    )
    x_train = vectorizer.transform(train_norm)
    x_other = vectorizer.transform(other_norm)

    sims = np.zeros(x_other.shape[0], dtype=np.float32)
    nearest = np.zeros(x_other.shape[0], dtype=np.int64)
    for start in range(0, x_other.shape[0], chunk_size):
        block = x_other[start : start + chunk_size] @ x_train.T
        block = block.tocsr()
        sims[start : start + block.shape[0]] = np.asarray(block.max(axis=1).todense()).ravel()
        nearest[start : start + block.shape[0]] = np.asarray(block.argmax(axis=1)).ravel()

    order = np.argsort(-sims)
    examples = [
        {
            "other_index": int(i),
            "train_index": int(nearest[i]),
            "similarity": round(float(sims[i]), 4),
            "other_text": other_norm[i][:160],
            "train_text": train_norm[int(nearest[i])][:160],
        }
        for i in order[:5]
    ]
    counts = Counter(int(nearest[i]) for i in range(len(nearest)) if sims[i] >= 0.9)
    return {
        "n_other": int(len(other_norm)),
        "share_at_or_above": {
            f"{t:.2f}": round(float((sims >= t).mean()), 4) for t in thresholds
        },
        "count_at_or_above": {
            f"{t:.2f}": int((sims >= t).sum()) for t in thresholds
        },
        "max_similarity": round(float(sims.max()), 4) if len(sims) else 0.0,
        "median_similarity": round(float(np.median(sims)), 4) if len(sims) else 0.0,
        "top_examples": examples,
    }


def audit_splits(splits: dict[str, pd.DataFrame]) -> dict:
    """Run exact, normalized, and near-duplicate leakage checks."""
    normalized = {name: [normalize_text(t, "en") for t in df["text"]] for name, df in splits.items()}
    names = list(splits)

    overlap = {}
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            exact = len(set(splits[a]["text"]) & set(splits[b]["text"]))
            norm = len(set(normalized[a]) & set(normalized[b]))
            overlap[f"{a}&{b}"] = {"exact": int(exact), "normalized": int(norm)}

    within = {
        name: {
            "exact_dupes": int(splits[name]["text"].duplicated().sum()),
            "normalized_dupes": int(pd.Series(normalized[name]).duplicated().sum()),
        }
        for name in names
    }

    near = {}
    for other in ("val", "test"):
        near[f"{other}_vs_train"] = near_duplicate_report(normalized["train"], normalized[other])

    return {
        "split_policy": "Author splits kept unchanged; no custom split needed.",
        "within_split_duplicates": within,
        "cross_split_overlap": overlap,
        "near_duplicate_check": {
            "method": "cosine similarity of character 4-5 gram counts; nearest training message",
            **near,
        },
    }
