"""Day 3 validation error analysis for the Day 2 selected models.

Uses ONLY the validation split and the saved Day 2 pipelines. The official test
split is not loaded. Examples are cleaned (emails, links, and long digit runs
replaced) and shortened.

Outputs:
  reports/day3/validation_error_analysis.json
  reports/day3/validation_error_analysis.md
  reports/day3/validation_errors_3class.csv
  reports/day3/validation_errors_binary.csv

Usage:
    python scripts/analyze_validation_errors.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.config import MODELS_DIR, REPORTS_DIR  # noqa: E402
from verity.data.loading import load_split  # noqa: E402
from verity.evaluation.metrics import compute_metrics  # noqa: E402
from verity.explanation.rules import detect_indicators  # noqa: E402
from verity.models.baseline import BINARY_LABELS, LABEL_ORDER, to_binary_labels  # noqa: E402
from verity.preprocessing.text import normalize_text  # noqa: E402

OUT_DIR = REPORTS_DIR / "day3"
OUT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_3CLASS = MODELS_DIR / "baseline" / "baseline_3class_linear_svc_C1.joblib"
MODEL_BINARY = MODELS_DIR / "baseline" / "baseline_binary_linear_svc_C0.25.joblib"

CATEGORIES = ["link", "contact", "urgency", "finance", "credentials", "impersonation"]


def clean_example(text: str, limit: int = 220) -> str:
    """Hide emails, plain links, and long digit runs; shorten the text."""
    t = normalize_text(text, "en")
    t = re.sub(r"<email_address>|\b[\w.+-]+@[\w-]+\.[\w.]+\b", "<EMAIL>", t)
    t = re.sub(r"https?://\S+|www\.\S+", "<LINK>", t)
    t = re.sub(r"(?<!\w)(?:\+?\d[\d\s().-]{5,}\d)(?!\w)", "<PHONE>", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > limit:
        t = t[:limit].rstrip() + " ..."
    return t


def group_stats(df: pd.DataFrame, mask: pd.Series) -> dict:
    sub = df[mask]
    n = int(len(sub))
    if n == 0:
        return {"n": 0}
    stats = {
        "n": n,
        "median_words": float(sub["word_len"].median()),
        "share_short_le_10_words": round(float((sub["word_len"] <= 10).mean()), 4),
        "categories_pct": {
            cat: round(float(sub[f"cat_{cat}"].mean() * 100), 1) for cat in CATEGORIES
        },
        "has_url_placeholder_pct": round(float(sub["has_url_placeholder"].mean() * 100), 1),
        "has_phone_placeholder_pct": round(float(sub["has_phone_placeholder"].mean() * 100), 1),
        "has_email_placeholder_pct": round(float(sub["has_email_placeholder"].mean() * 100), 1),
        "uppercase_ratio_mean": round(float(sub["uppercase_ratio"].mean()), 4),
        "repeated_punctuation_pct": round(float(sub["repeated_punct"].mean() * 100), 1),
        "repeated_chars_pct": round(float(sub["repeated_chars"].mean() * 100), 1),
        "spaced_letters_pct": round(float(sub["spaced_letters"].mean() * 100), 1),
        "top_matched_phrases": [
            {"phrase": p, "count": c}
            for p, c in Counter(sub["matched_phrases"].explode().dropna()).most_common(12)
        ],
        "label_counts": {k: int(v) for k, v in sub["label"].value_counts().items()},
    }
    return stats


def examples_for(df: pd.DataFrame, mask: pd.Series, score_col: str, k: int = 3) -> list[dict]:
    sub = df[mask].copy()
    if len(sub) == 0:
        return []
    sub["abs_score"] = sub[score_col].abs()
    sub = sub.sort_values("abs_score", ascending=False).head(k)
    return [
        {
            "label": row["label"],
            "predicted_3class": row["pred3"],
            "predicted_binary": row["pred_bin"],
            "source": row["source"],
            "channel": row["channel"],
            "family": row["family"],
            "word_len": int(row["word_len"]),
            "score": round(float(row[score_col]), 3),
            "text": clean_example(row["text"]),
        }
        for _, row in sub.iterrows()
    ]


def main() -> int:
    if not MODEL_3CLASS.exists() or not MODEL_BINARY.exists():
        print("Saved Day 2 pipelines not found. Run scripts/train_baseline.py first.")
        return 1

    val = load_split("val")  # validation only; test is frozen
    texts = [normalize_text(t, "en") for t in val["text"]]
    p3 = joblib.load(MODEL_3CLASS)
    pb = joblib.load(MODEL_BINARY)

    df = val.copy()
    df["text_norm"] = texts
    df["pred3"] = p3.predict(texts)
    scores3 = p3.decision_function(texts)
    sorted3 = np.sort(scores3, axis=1)
    df["score3_margin"] = sorted3[:, -1] - sorted3[:, -2]
    df["pred_bin"] = pb.predict(texts)
    df["score_bin"] = pb.decision_function(texts)

    yb = to_binary_labels(df["label"])
    metrics3 = compute_metrics(df["label"], df["pred3"], LABEL_ORDER)
    metricsb = compute_metrics(yb, df["pred_bin"], BINARY_LABELS)

    df["word_len"] = df["text"].str.split().str.len()
    df["char_len"] = df["text"].str.len()
    raw = df["text"]
    letters = raw.str.count(r"[A-Za-z]")
    df["uppercase_ratio"] = np.where(letters > 0, raw.str.count(r"[A-Z]") / letters.replace(0, np.nan), 0.0)
    df["uppercase_ratio"] = df["uppercase_ratio"].fillna(0.0)
    df["repeated_punct"] = raw.str.contains(r"[!?]{2,}", regex=True)
    df["repeated_chars"] = df["text_norm"].str.contains(r"(\w)\1{2,}", regex=True)
    df["spaced_letters"] = df["text_norm"].str.contains(r"\b(?:[a-z]\s){4,}[a-z]\b", regex=True)
    df["has_url_placeholder"] = df["text_norm"].str.contains("<url>", regex=False)
    df["has_phone_placeholder"] = df["text_norm"].str.contains("<phone_number>", regex=False)
    df["has_email_placeholder"] = df["text_norm"].str.contains("<email_address>", regex=False)

    indicators = [detect_indicators(t, "en") for t in df["text"]]
    for cat in CATEGORIES:
        df[f"cat_{cat}"] = [any(i["category"] == cat for i in ind) for ind in indicators]
    df["matched_phrases"] = [[m for i in ind for m in i["matches"]] for ind in indicators]

    true_bin = pd.Series(yb, index=df.index)
    group_masks = {
        "binary_false_positive_notscam_to_scam": (true_bin == "not_scam") & (df["pred_bin"] == "scam"),
        "binary_false_negative_scam_to_notscam": (true_bin == "scam") & (df["pred_bin"] == "not_scam"),
        "binary_true_positive_scam": (true_bin == "scam") & (df["pred_bin"] == "scam"),
        "binary_true_negative_notscam": (true_bin == "not_scam") & (df["pred_bin"] == "not_scam"),
        "scam_to_safe": (df["label"] == "scam") & (df["pred3"] == "safe"),
        "scam_to_spam": (df["label"] == "scam") & (df["pred3"] == "spam"),
        "spam_to_scam": (df["label"] == "spam") & (df["pred3"] == "scam"),
        "spam_to_safe": (df["label"] == "spam") & (df["pred3"] == "safe"),
        "safe_to_scam": (df["label"] == "safe") & (df["pred3"] == "scam"),
        "safe_to_spam": (df["label"] == "safe") & (df["pred3"] == "spam"),
    }
    group_stats_map = {name: group_stats(df, mask) for name, mask in group_masks.items()}

    # Overall reference rates for comparison
    overall_stats = group_stats(df, pd.Series(True, index=df.index))

    # Short vs long messages
    short = df["word_len"] <= 10
    binary_correct = df["pred_bin"].to_numpy() == yb
    three_correct = (df["pred3"].to_numpy() == df["label"].to_numpy())
    short_stats = {
        "short_n": int(short.sum()),
        "short_binary_error_pct": round(float((~binary_correct[short]).mean() * 100), 1) if short.sum() else 0.0,
        "short_threeclass_error_pct": round(float((~three_correct[short]).mean() * 100), 1) if short.sum() else 0.0,
        "long_n": int((~short).sum()),
        "long_binary_error_pct": round(float((~binary_correct[~short]).mean() * 100), 1),
        "long_threeclass_error_pct": round(float((~three_correct[~short]).mean() * 100), 1),
        "short_share_of_binary_errors_pct": round(
            float(short[~binary_correct].sum() / max(1, (~binary_correct).sum()) * 100), 1
        ),
    }

    obf = df["repeated_chars"] | df["spaced_letters"]
    obf_stats = {
        "n": int(obf.sum()),
        "binary_error_pct": round(float((~binary_correct[obf]).mean() * 100), 1) if obf.sum() else 0.0,
        "threeclass_error_pct": round(float((~three_correct[obf]).mean() * 100), 1) if obf.sum() else 0.0,
        "examples": [
            {
                "label": row["label"], "pred3": row["pred3"], "pred_bin": row["pred_bin"],
                "word_len": int(row["word_len"]), "text": clean_example(row["text"]),
            }
            for _, row in df[obf].head(5).iterrows()
        ],
    }

    examples = {
        "binary_false_positive_notscam_to_scam": examples_for(df, group_masks["binary_false_positive_notscam_to_scam"], "score_bin", 4),
        "binary_false_negative_scam_to_notscam": examples_for(df, group_masks["binary_false_negative_scam_to_notscam"], "score_bin", 4),
        "scam_to_safe": examples_for(df, group_masks["scam_to_safe"], "score3_margin", 4),
        "scam_to_spam": examples_for(df, group_masks["scam_to_spam"], "score3_margin", 3),
        "spam_to_scam": examples_for(df, group_masks["spam_to_scam"], "score3_margin", 4),
        "safe_to_scam": examples_for(df, group_masks["safe_to_scam"], "score3_margin", 3),
        "spam_to_safe": examples_for(df, group_masks["spam_to_safe"], "score3_margin", 2),
        "safe_to_spam": examples_for(df, group_masks["safe_to_spam"], "score3_margin", 2),
    }

    analysis = {
        "split": "validation",
        "note": "Official test split was not loaded or used. Models are the saved Day 2 selected pipelines trained on train.",
        "models": {"3class": MODEL_3CLASS.name, "binary": MODEL_BINARY.name},
        "n": int(len(df)),
        "label_counts": {k: int(v) for k, v in df["label"].value_counts().items()},
        "metrics_3class": metrics3,
        "metrics_binary": metricsb,
        "group_counts": {name: int(mask.sum()) for name, mask in group_masks.items()},
        "group_stats": group_stats_map,
        "overall_stats": overall_stats,
        "short_messages": short_stats,
        "obfuscation_or_spacing": obf_stats,
        "examples": examples,
    }
    (OUT_DIR / "validation_error_analysis.json").write_text(json.dumps(analysis, indent=2), encoding="utf-8")

    # Error CSVs (validation only)
    err3 = df[df["pred3"] != df["label"]].copy()
    err3[["text", "label", "pred3", "source", "channel", "family", "origin", "word_len", "score3_margin"]].rename(
        columns={"pred3": "predicted"}
    ).to_csv(OUT_DIR / "validation_errors_3class.csv", index=False)
    errb = df[df["pred_bin"] != yb].copy()
    errb[["text", "label", "pred_bin", "source", "channel", "family", "origin", "word_len", "score_bin"]].rename(
        columns={"pred_bin": "predicted_binary"}
    ).to_csv(OUT_DIR / "validation_errors_binary.csv", index=False)

    # Markdown summary
    def pct(x: float) -> str:
        return f"{x:.1f}%"

    lines: list[str] = []
    add = lines.append
    add("# Day 3 — Validation Error Analysis (English)")
    add("")
    add("Validation split only. The official test split was not loaded. Models are the saved Day 2 selected pipelines, trained on the training split.")
    add("")
    add(f"Validation set: {len(df):,} real messages ({', '.join(f'{k} {v:,}' for k, v in analysis['label_counts'].items())}).")
    add("")
    add("## Validation metrics of the Day 2 selected models")
    add("")
    add(f"- **3-class ({MODEL_3CLASS.stem}):** accuracy {metrics3['accuracy']:.4f}, macro F1 {metrics3['macro_f1']:.4f}, weighted F1 {metrics3['weighted_f1']:.4f}.")
    add(f"- **Binary ({MODEL_BINARY.stem}):** accuracy {metricsb['accuracy']:.4f}, macro F1 {metricsb['macro_f1']:.4f}, weighted F1 {metricsb['weighted_f1']:.4f}.")
    add("")
    add("## Error counts")
    add("")
    add("| Group | Count |")
    add("|---|---|")
    for name, count in analysis["group_counts"].items():
        add(f"| {name} | {count} |")
    add("")
    add("## Indicator and format rates by group")
    add("")
    add("Rates are the share of messages in that group where the rule-based indicator was found. These are deterministic rules, not model evidence.")
    add("")
    header = ["Group", "n", "words median", "short <=10 words", "link", "contact", "urgency", "finance", "credentials", "impersonation", "URL ph.", "phone ph.", "email ph.", "repeated punct.", "repeated chars"]
    add("| " + " | ".join(header) + " |")
    add("|" + "---|" * len(header))

    def stat_row(name: str, s: dict) -> str:
        if s.get("n", 0) == 0:
            return f"| {name} | 0 | - | - | - | - | - | - | - | - | - | - | - | - | - |"
        c = s["categories_pct"]
        return (
            f"| {name} | {s['n']} | {s['median_words']:.0f} | {pct(s['share_short_le_10_words'] * 100)} | "
            f"{pct(c['link'])} | {pct(c['contact'])} | {pct(c['urgency'])} | {pct(c['finance'])} | {pct(c['credentials'])} | {pct(c['impersonation'])} | "
            f"{pct(s['has_url_placeholder_pct'])} | {pct(s['has_phone_placeholder_pct'])} | {pct(s['has_email_placeholder_pct'])} | "
            f"{pct(s['repeated_punctuation_pct'])} | {pct(s['repeated_chars_pct'])} |"
        )

    add(stat_row("all validation messages", overall_stats))
    for name in group_masks:
        add(stat_row(name, group_stats_map[name]))
    add("")
    add("## Short messages")
    add("")
    add(f"- Messages with 10 words or fewer: {short_stats['short_n']:,}. Binary error rate {pct(short_stats['short_binary_error_pct'])} vs {pct(short_stats['long_binary_error_pct'])} for longer messages. 3-class error rate {pct(short_stats['short_threeclass_error_pct'])} vs {pct(short_stats['long_threeclass_error_pct'])}.")
    add(f"- Short messages make up {pct(short_stats['short_share_of_binary_errors_pct'])} of all binary errors.")
    add("")
    add("## Obfuscation and unusual spacing")
    add("")
    add(f"- Messages with repeated characters (three or more in a row) or spaced-out single letters: {obf_stats['n']:,}. Binary error rate {pct(obf_stats['binary_error_pct'])}; 3-class error rate {pct(obf_stats['threeclass_error_pct'])}.")
    add("")
    add("## Representative examples (cleaned: emails, links, and long digit runs masked; text shortened)")
    add("")
    for group, items in examples.items():
        if not items:
            continue
        add(f"### {group}")
        add("")
        for item in items:
            add(f"- [{item['label']} -> 3-class: {item['predicted_3class']} | binary: {item['predicted_binary']} | {item['source']} | {item['channel']} | {item['word_len']} words | score {item['score']}]")
            add(f"  > {item['text']}")
        add("")
    add("## Top matched indicator phrases per error group")
    add("")
    for name in [
        "binary_false_positive_notscam_to_scam",
        "binary_false_negative_scam_to_notscam",
        "spam_to_scam",
        "scam_to_safe",
    ]:
        s = group_stats_map[name]
        if s.get("n", 0):
            phrases = ", ".join(f"`{p['phrase']}` ({p['count']})" for p in s["top_matched_phrases"][:10])
            add(f"- **{name}:** {phrases}")
    add("")
    add("## Output files")
    add("")
    for name in [
        "reports/day3/validation_error_analysis.json",
        "reports/day3/validation_error_analysis.md",
        "reports/day3/validation_errors_3class.csv",
        "reports/day3/validation_errors_binary.csv",
    ]:
        add(f"- `{name}`")
    add("")
    (OUT_DIR / "validation_error_analysis.md").write_text("\n".join(lines), encoding="utf-8")

    print("Validation metrics 3-class:", metrics3["accuracy"], metrics3["macro_f1"])
    print("Validation metrics binary :", metricsb["accuracy"], metricsb["macro_f1"])
    print("Group counts:", analysis["group_counts"])
    print("Short stats:", short_stats)
    print("Wrote", OUT_DIR / "validation_error_analysis.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
