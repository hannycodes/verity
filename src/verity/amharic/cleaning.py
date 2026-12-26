"""Cleaning, related-message grouping, and leakage-safe splitting (Day 4).

The raw Zenodo file has many repeated rows and template variants. This module:
  1. Normalizes text with the shared Amharic normalizer.
  2. Removes exact duplicates (by normalized text) before any split.
  3. Finds related messages: same masked template key or char n-gram cosine
     similarity >= SIMILARITY_THRESHOLD. Related messages form one group.
  4. Splits whole groups into train/val/test, stratified by label, so related
     messages can never cross split boundaries.

No English data is loaded or imported here.
"""

from __future__ import annotations

import re
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from verity.amharic.dataset import VALID_LABELS, cleaned_csv_path, prepare_message

LABEL_ORDER = ["ham", "spam"]
SPLIT_NAMES = ("train", "val", "test")
SPLIT_FRACTIONS = {"train": 0.70, "val": 0.15, "test": 0.15}
SPLIT_SEED = 42
SIMILARITY_THRESHOLD = 0.65
SENSITIVITY_THRESHOLDS = (0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95)

# Links with a scheme, or bare domain names with common endings (also .apk).
URL_RE = re.compile(
    r"(?:https?://|www\.)[^\s]+"
    r"|\b(?:[A-Za-z0-9-]+\.)+(?:com|net|org|info|online|xyz|et|apk|io|co|biz|site|app)\b(?:/[^\s]*)?",
    re.IGNORECASE,
)
_DOMAIN_RE = re.compile(r"(?:https?://)?(?:www\.)?([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
_ETHIOPIC_RE = re.compile(r"[\u1200-\u137F]")
_DIGITS_RE = re.compile(r"\d+")
_SPACE_RE = re.compile(r"\s+")

CLEANED_COLUMNS = [
    "message_id",
    "label",
    "message",
    "template_key",
    "char_length",
    "url_count",
    "has_url",
    "group_id",
    "group_size",
    "split",
]


class _DSU:
    """Small union-find for building related-message groups."""

    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _replace_non_email(text: str, pattern: re.Pattern, replacement: str) -> str:
    """Apply a URL pattern only outside email addresses (e.g. not gmail.com)."""
    parts = []
    last = 0
    for match in _EMAIL_RE.finditer(text):
        parts.append(pattern.sub(replacement, text[last:match.start()]))
        parts.append(match.group(0))
        last = match.end()
    parts.append(pattern.sub(replacement, text[last:]))
    return "".join(parts)


def extract_urls(text: str) -> list[str]:
    """Links or bare domains in text. Email addresses are not links."""
    without_emails = _EMAIL_RE.sub(" ", text)
    return [match.group(0) for match in URL_RE.finditer(without_emails)]


def has_url(text: str) -> bool:
    return bool(extract_urls(text))


def mask_urls(text: str, replacement: str = "<url>") -> str:
    """Replace every URL-like string with a placeholder (or with nothing)."""
    return _SPACE_RE.sub(" ", _replace_non_email(text, URL_RE, replacement)).strip()


def template_key(normalized_text: str) -> str:
    """Masked skeleton of a message: emails, links, and digits become placeholders."""
    masked = _EMAIL_RE.sub("<email>", normalized_text)
    masked = URL_RE.sub("<url>", masked)
    masked = _DIGITS_RE.sub("<num>", masked)
    return _SPACE_RE.sub(" ", masked).strip()


def raw_profile(raw_df: pd.DataFrame) -> dict:
    """Facts about the untouched raw file, before deduplication."""
    labels = raw_df["label"].astype(str)
    raw_text = raw_df["message"].astype(str)
    canonical = raw_text.map(prepare_message)
    return {
        "rows": int(len(raw_df)),
        "label_counts": {k: int(v) for k, v in labels.value_counts().items()},
        "exact_duplicate_raw_messages_beyond_first": int(raw_text.duplicated().sum()),
        "canonical_duplicate_rows_beyond_first": int(canonical.duplicated().sum()),
        "empty_raw_messages": int((raw_text.str.strip() == "").sum()),
        "empty_canonical_messages": int((canonical.str.len() == 0).sum()),
        "label_conflicts_on_canonical_text": int(
            (pd.DataFrame({"c": canonical, "l": labels}).groupby("c")["l"].nunique() > 1).sum()
        ),
        "messages_with_ethiopic_chars": int(raw_text.str.contains(_ETHIOPIC_RE).sum()),
        "end": "raw",
    }


def canonicalize_raw(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Normalize text, drop empty rows and label conflicts, remove exact duplicates.

    Returns (cleaned dataframe, stats dictionary). The first raw row of each
    normalized message is kept.
    """
    df = raw_df[["label", "message"]].copy()
    df["label"] = df["label"].astype(str).str.strip()
    df["message"] = df["message"].astype(str)
    unknown = set(df["label"]) - set(VALID_LABELS)
    if unknown:
        raise ValueError(f"Unknown labels: {sorted(unknown)}")

    raw_rows = int(len(df))
    raw_labels = {k: int(v) for k, v in df["label"].value_counts().items()}
    raw_exact_dup = int(df["message"].duplicated().sum())

    df["canonical"] = df["message"].map(prepare_message)
    empty_mask = df["canonical"].str.len() == 0
    empty_rows = int(empty_mask.sum())
    df = df[~empty_mask]

    conflicts = df.groupby("canonical")["label"].nunique()
    conflict_keys = set(conflicts[conflicts > 1].index)
    conflict_rows = int(df["canonical"].isin(conflict_keys).sum())
    df = df[~df["canonical"].isin(conflict_keys)]

    counts_before = df["label"].value_counts().to_dict()
    deduped = df.drop_duplicates(subset="canonical", keep="first").reset_index(drop=True)
    counts_after = deduped["label"].value_counts().to_dict()
    removed_by_label = {
        label: int(counts_before.get(label, 0) - counts_after.get(label, 0))
        for label in LABEL_ORDER
    }

    out = pd.DataFrame({
        "message_id": [f"am-{i + 1:04d}" for i in range(len(deduped))],
        "label": deduped["label"].to_numpy(),
        "message": deduped["canonical"].to_numpy(),
    })
    out["template_key"] = out["message"].map(template_key)
    out["char_length"] = out["message"].str.len().astype(int)
    url_lists = out["message"].map(extract_urls)
    out["url_count"] = url_lists.map(len).astype(int)
    out["has_url"] = (out["url_count"] > 0).astype(int)

    stats = {
        "raw_rows": raw_rows,
        "raw_label_counts": raw_labels,
        "raw_exact_duplicate_rows": raw_exact_dup,
        "empty_rows_removed": empty_rows,
        "label_conflict_messages_removed": int(len(conflict_keys)),
        "label_conflict_rows_removed": conflict_rows,
        "duplicate_rows_removed": int(sum(removed_by_label.values())),
        "duplicate_rows_removed_by_label": removed_by_label,
        "cleaned_rows": int(len(out)),
        "cleaned_label_counts": {k: int(v) for k, v in out["label"].value_counts().items()},
        "unique_canonical_messages": int(out["message"].nunique()),
    }
    return out, stats


def similarity_matrix(texts: list[str]) -> np.ndarray:
    """Cosine similarity from char_wb 3-5 TF-IDF. Text only; labels are not used."""
    if len(texts) == 0:
        return np.zeros((0, 0), dtype=np.float32)
    vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        min_df=1,
        lowercase=True,
        norm="l2",
        dtype=np.float32,
    )
    x = vectorizer.fit_transform(list(texts))
    return np.asarray((x @ x.T).todense(), dtype=np.float32)


def _groups_from_similarity(sim: np.ndarray, threshold: float, template_keys=None) -> np.ndarray:
    n = sim.shape[0]
    dsu = _DSU(n)
    if template_keys is not None:
        first: dict[str, int] = {}
        for i, key in enumerate(template_keys):
            if key in first:
                dsu.union(first[key], i)
            else:
                first[key] = i
    rows, cols = np.where(np.triu(sim, k=1) >= threshold)
    for a, b in zip(rows.tolist(), cols.tolist()):
        dsu.union(a, b)
    return np.array([dsu.find(i) for i in range(n)], dtype=int)


def threshold_sensitivity(
    sim: np.ndarray,
    labels,
    thresholds=SENSITIVITY_THRESHOLDS,
) -> list[dict]:
    """Group counts for each similarity threshold (text similarity edges only)."""
    labels = np.asarray(labels)
    rows = []
    for threshold in thresholds:
        roots = _groups_from_similarity(sim, threshold)
        sizes = pd.Series(roots).value_counts()
        mixed = pd.DataFrame({"g": roots, "l": labels}).groupby("g")["l"].nunique()
        rows.append({
            "threshold": threshold,
            "pairs_at_or_above": int((np.triu(sim, k=1) >= threshold).sum()),
            "groups": int(len(sizes)),
            "largest_group": int(sizes.max()) if len(sizes) else 0,
            "mean_group_size": round(float(sizes.mean()), 3) if len(sizes) else 0.0,
            "rows_in_multi_message_groups": int(sizes[sizes > 1].sum()),
            "mixed_label_groups": int((mixed > 1).sum()),
        })
    return rows


def assign_groups(
    cleaned_df: pd.DataFrame,
    threshold: float = SIMILARITY_THRESHOLD,
) -> tuple[pd.DataFrame, np.ndarray]:
    """Assign one group_id to each cleaned message.

    Two messages are in the same group when they share a template_key, or when
    their char n-gram cosine similarity is >= threshold, or when a chain of
    such links joins them. Returns the dataframe with group_id and group_size,
    and the similarity matrix (same row order).
    """
    texts = cleaned_df["message"].tolist()
    sim = similarity_matrix(texts)
    roots = _groups_from_similarity(sim, threshold, cleaned_df["template_key"].tolist())
    root_to_group: dict[int, str] = {}
    group_ids = []
    for root in roots.tolist():
        if root not in root_to_group:
            root_to_group[root] = f"g{len(root_to_group) + 1:04d}"
        group_ids.append(root_to_group[root])
    out = cleaned_df.copy()
    out["group_id"] = group_ids
    sizes = out["group_id"].value_counts()
    out["group_size"] = out["group_id"].map(sizes).astype(int)
    return out, sim


def grouped_stratified_split(
    df: pd.DataFrame,
    seed: int = SPLIT_SEED,
    fractions: dict[str, float] = SPLIT_FRACTIONS,
) -> pd.DataFrame:
    """Split whole groups into train/val/test, stratified by group label.

    Groups are shuffled inside each label with a fixed seed. For each label,
    test and validation get whole groups until their target message counts
    are reached; the rest go to train. A group never crosses splits.
    """
    group_label = df.groupby("group_id")["label"].agg(lambda s: s.value_counts().idxmax())
    group_size = df.groupby("group_id").size()
    rng = np.random.default_rng(seed)
    assignment: dict[str, str] = {}

    for label in LABEL_ORDER:
        group_ids = sorted(group_label[group_label == label].index.tolist())
        shuffled = [group_ids[i] for i in rng.permutation(len(group_ids))]
        n_label = int(group_size[shuffled].sum())
        chosen: set[str] = set()
        for split in ("test", "val"):
            target = int(round(n_label * fractions[split]))
            count = 0
            for group_id in shuffled:
                if group_id in chosen:
                    continue
                if count >= target:
                    break
                assignment[group_id] = split
                chosen.add(group_id)
                count += int(group_size[group_id])
        for group_id in shuffled:
            if group_id not in chosen:
                assignment[group_id] = "train"

    out = df.copy()
    out["split"] = out["group_id"].map(assignment)
    if out["split"].isna().any():
        raise RuntimeError("Some groups were not assigned to a split.")

    for split in SPLIT_NAMES:
        part = out[out["split"] == split]
        if part.empty:
            raise RuntimeError(f"Split {split!r} is empty.")
        if set(part["label"]) != set(LABEL_ORDER):
            raise RuntimeError(f"Split {split!r} does not contain both labels.")
    return out


def split_manifest(df: pd.DataFrame) -> dict:
    """Counts per split and the group and label structure."""
    manifest: dict = {
        "seed": SPLIT_SEED,
        "target_fractions": SPLIT_FRACTIONS,
        "splits": {},
    }
    for split in SPLIT_NAMES:
        part = df[df["split"] == split]
        manifest["splits"][split] = {
            "messages": int(len(part)),
            "share": round(float(len(part) / len(df)), 4),
            "label_counts": {k: int(v) for k, v in part["label"].value_counts().items()},
            "groups": int(part["group_id"].nunique()),
            "groups_per_label": {
                k: int(v) for k, v in part.groupby("group_id")["label"].first().value_counts().items()
            },
        }
    return manifest


def leakage_audit(df: pd.DataFrame, sim: np.ndarray, threshold: float) -> dict:
    """Check that no duplicate, template, group, or near-duplicate crosses splits."""
    df = df.reset_index(drop=True)
    split_array = df["split"].to_numpy()
    pair_i, pair_j = np.where(np.triu(sim, k=1) >= 0.0)
    keep = pair_i < pair_j
    pair_i, pair_j = pair_i[keep], pair_j[keep]
    pair_sim = sim[pair_i, pair_j]
    cross = split_array[pair_i] != split_array[pair_j]

    def overlap_counts(column: str) -> dict:
        sets = {s: set(df.loc[df["split"] == s, column]) for s in SPLIT_NAMES}
        return {
            f"{a}_vs_{b}": int(len(sets[a] & sets[b]))
            for i, a in enumerate(SPLIT_NAMES)
            for b in SPLIT_NAMES[i + 1:]
        }

    cross_thresholds = (0.45, 0.50, 0.55, 0.60, threshold)
    cross_counts = {
        f"{t:.2f}": int((cross & (pair_sim >= t)).sum()) for t in cross_thresholds
    }
    group_split_counts = df.groupby("group_id")["split"].nunique()
    message_overlap = overlap_counts("message")
    template_overlap = overlap_counts("template_key")
    group_overlap = overlap_counts("group_id")
    return {
        "threshold": threshold,
        "duplicate_message_overlap": message_overlap,
        "template_key_overlap": template_overlap,
        "group_overlap": group_overlap,
        "groups_spanning_multiple_splits": int((group_split_counts > 1).sum()),
        "check_zero_for_duplicates_templates_groups": all(
            v == 0
            for block in (message_overlap, template_overlap, group_overlap)
            for v in block.values()
        ),
        "cross_split_near_duplicate_pairs": cross_counts,
        "max_cross_split_similarity": round(float(pair_sim[cross].max()), 4) if cross.any() else 0.0,
        "max_same_split_similarity": round(float(pair_sim[~cross].max()), 4) if (~cross).any() else 0.0,
        "all_text_pairs": int(len(pair_sim)),
        "note": (
            "Pairs at or above the grouping threshold cannot cross splits by construction. "
            "Lower similarity bands are counted to show the remaining relatedness. "
            "Groups were built from text only; labels were not used."
        ),
    }


def near_duplicate_pairs_table(df: pd.DataFrame, sim: np.ndarray, threshold: float) -> pd.DataFrame:
    """Table of all same-group or high-similarity pairs for the audit report."""
    df = df.reset_index(drop=True)
    pair_i, pair_j = np.where(np.triu(sim, k=1) >= threshold)
    rows = []
    for i, j in zip(pair_i.tolist(), pair_j.tolist()):
        rows.append({
            "message_id_1": df.at[i, "message_id"],
            "message_id_2": df.at[j, "message_id"],
            "label_1": df.at[i, "label"],
            "label_2": df.at[j, "label"],
            "similarity": round(float(sim[i, j]), 4),
            "same_group": bool(df.at[i, "group_id"] == df.at[j, "group_id"]),
            "same_split": bool(df.at[i, "split"] == df.at[j, "split"]),
        })
    pairs = pd.DataFrame(rows)
    if not pairs.empty:
        pairs = pairs.sort_values("similarity", ascending=False).reset_index(drop=True)
    return pairs


def data_profile(df: pd.DataFrame) -> dict:
    """Class balance, lengths, URLs, domains, script use, and variant patterns."""
    texts = df["message"].astype(str)
    labels = df["label"].astype(str)
    out: dict = {
        "rows": int(len(df)),
        "label_counts": {k: int(v) for k, v in labels.value_counts().items()},
        "length_by_label": {},
        "url_by_label": {},
        "script_by_label": {},
        "domains": {},
        "variant_patterns": {},
    }
    for label in LABEL_ORDER:
        mask = labels == label
        lengths = texts[mask].str.len()
        urls = mask & df["has_url"].astype(bool)
        explicit = texts[mask].str.contains(r"https?://|www\.", regex=True, case=False)
        ethiopic = texts[mask].str.contains(_ETHIOPIC_RE)
        out["length_by_label"][label] = {
            "n": int(mask.sum()),
            "min": int(lengths.min()),
            "median": float(lengths.median()),
            "mean": round(float(lengths.mean()), 1),
            "max": int(lengths.max()),
            "share_ge_60_chars": round(float((lengths >= 60).mean() * 100), 1),
            "share_ge_64_chars": round(float((lengths >= 64).mean() * 100), 1),
        }
        emails = texts[mask].str.contains(_EMAIL_RE)
        out["url_by_label"][label] = {
            "with_any_url": int(urls.sum()),
            "share_with_any_url_pct": round(float(urls.sum() / max(int(mask.sum()), 1) * 100), 1),
            "with_explicit_http_or_www": int(explicit.sum()),
            "share_with_explicit_url_pct": round(float(explicit.mean() * 100), 1),
            "with_email_address": int(emails.sum()),
        }
        out["script_by_label"][label] = {
            "with_ethiopic": int(ethiopic.sum()),
            "latin_only": int((~ethiopic).sum()),
            "share_with_ethiopic_pct": round(float(ethiopic.mean() * 100), 1),
        }

    domains: Counter = Counter()
    domain_spam: Counter = Counter()
    for text, label in zip(texts, labels):
        for url in extract_urls(text):
            match = _DOMAIN_RE.search(url)
            if not match:
                continue
            domain = match.group(1).lower().lstrip(".")
            domains[domain] += 1
            if label == "spam":
                domain_spam[domain] += 1
    suffixes: Counter = Counter()
    for domain, count in domains.items():
        suffixes[domain.rsplit(".", 1)[-1]] += count
    out["domains"] = {
        "url_mentions": int(sum(domains.values())),
        "distinct_domains": int(len(domains)),
        "top_domains": [
            {"domain": d, "mentions": int(c), "spam_mentions": int(domain_spam.get(d, 0))}
            for d, c in domains.most_common(12)
        ],
        "suffix_mentions": {k: int(v) for k, v in suffixes.most_common(10)},
    }
    out["script_total"] = {
        "with_ethiopic": int(texts.str.contains(_ETHIOPIC_RE).sum()),
        "latin_only": int((~texts.str.contains(_ETHIOPIC_RE)).sum()),
    }
    out["variant_patterns"] = {
        "ham_with_slash_variant": int(
            (labels.eq("ham") & texts.str.contains("/", regex=False)).sum()
        ),
        "ham_total": int(labels.eq("ham").sum()),
    }
    return out


def load_cleaned_amharic(path=None) -> pd.DataFrame:
    """Read the cleaned Amharic dataset produced by run_amharic_dataset.py."""
    from verity.amharic.dataset import cleaned_csv_path as _default_path

    path = path or _default_path()
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run: python scripts/run_amharic_dataset.py")
    df = pd.read_csv(path, keep_default_na=False, dtype=str)
    missing = set(CLEANED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns in {path}: {sorted(missing)}")
    df["char_length"] = df["char_length"].astype(int)
    df["url_count"] = df["url_count"].astype(int)
    df["has_url"] = df["has_url"].astype(int)
    df["group_size"] = df["group_size"].astype(int)
    return df
