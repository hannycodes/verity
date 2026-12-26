"""Day 3 explainability demo on validation examples (no test data).

Loads the final Day 3 3-class pipeline (models/final/final_3class.joblib) and
writes model evidence and rule-based indicators for a few validation messages:
a correct scam prediction, a missed scam, a false alarm, and a correct safe
prediction. Model evidence (feature contributions) and deterministic rules are
reported separately.

Usage:
    python scripts/explain_examples.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.config import MODELS_DIR, REPORTS_DIR  # noqa: E402
from verity.data.loading import load_split  # noqa: E402
from verity.explanation.linear import explain_prediction, top_model_features  # noqa: E402
from verity.explanation.rules import detect_indicators  # noqa: E402
from verity.models.baseline import LABEL_ORDER, to_binary_labels  # noqa: E402
from verity.preprocessing.text import normalize_text  # noqa: E402

OUT_DIR = REPORTS_DIR / "day3"
MODEL_3CLASS = MODELS_DIR / "final" / "final_3class.joblib"
MODEL_BINARY = MODELS_DIR / "final" / "final_binary.joblib"


def clean_example(text: str, limit: int = 220) -> str:
    t = normalize_text(text, "en")
    t = re.sub(r"<email_address>|\b[\w.+-]+@[\w-]+\.[\w.]+\b", "<EMAIL>", t)
    t = re.sub(r"https?://\S+|www\.\S+", "<LINK>", t)
    t = re.sub(r"(?<!\w)(?:\+?\d[\d\s().-]{5,}\d)(?!\w)", "<PHONE>", t)
    t = re.sub(r"\s+", " ", t).strip()
    return (t[:limit].rstrip() + " ...") if len(t) > limit else t


def main() -> int:
    if not MODEL_3CLASS.exists() or not MODEL_BINARY.exists():
        print("Final Day 3 pipelines not found. Run scripts/select_and_save_final.py first.")
        return 1
    val = load_split("val")  # validation only
    texts = [normalize_text(t, "en") for t in val["text"]]
    p3 = joblib.load(MODEL_3CLASS)
    pb = joblib.load(MODEL_BINARY)

    pred3 = p3.predict(texts)
    scores3 = p3.decision_function(texts)
    margin = np.sort(scores3, axis=1)[:, -1] - np.sort(scores3, axis=1)[:, -2]
    predb = pb.predict(texts)
    yb = to_binary_labels(val["label"])
    labels = val["label"].to_numpy()

    cases = {
        "true_positive_scam": (labels == "scam") & (pred3 == "scam"),
        "false_negative_scam_to_safe": (labels == "scam") & (pred3 == "safe") & (predb == "not_scam"),
        "false_positive_safe_to_scam": (labels == "safe") & (pred3 == "scam") & (predb == "scam"),
        "true_negative_safe": (labels == "safe") & (pred3 == "safe") & (predb == "not_scam"),
    }

    demo = []
    for name, mask in cases.items():
        idx_pool = np.where(mask)[0]
        if len(idx_pool) == 0:
            continue
        i = int(idx_pool[np.argmax(margin[idx_pool])])  # most confident example of this kind
        explanation = explain_prediction(p3, val.iloc[i]["text"], "en", top_k=8)
        binary_explanation = explain_prediction(pb, val.iloc[i]["text"], "en", top_k=6)
        demo.append({
            "case": name,
            "validation_index": i,
            "true_label": str(val.iloc[i]["label"]),
            "predicted_3class": explanation["predicted_label"],
            "predicted_binary": binary_explanation["predicted_label"],
            "source": val.iloc[i]["source"],
            "channel": val.iloc[i]["channel"],
            "family": val.iloc[i]["family"],
            "word_len": int(len(str(val.iloc[i]["text"]).split())),
            "clean_text": clean_example(val.iloc[i]["text"]),
            "model_evidence_3class": explanation,
            "binary_margin": binary_explanation["margin"],
            "rule_observations": detect_indicators(val.iloc[i]["text"], "en"),
        })

    global_features = {
        "3class": {label: top_model_features(p3, label, top_k=15) for label in LABEL_ORDER},
        "binary": {
            label: top_model_features(pb, label, top_k=15) for label in ("not_scam", "scam")
        },
    }

    payload = {
        "model_3class": str(MODEL_3CLASS.relative_to(ROOT)),
        "model_binary": str(MODEL_BINARY.relative_to(ROOT)),
        "note_on_evidence": "Feature contributions are an exact decomposition of the linear decision score. They show what the model learned, not proof that a message is fraudulent. Rule observations come from separate deterministic patterns.",
        "examples": demo,
        "global_word_features": global_features,
    }
    (OUT_DIR / "explainability_demo.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines: list[str] = []
    add = lines.append
    add("# Day 3 — Explainability Investigation (English, validation examples)")
    add("")
    add("Validation split only; the official test split was not loaded. Models: `models/final/final_3class.joblib` and `models/final/final_binary.joblib` (selected on validation).")
    add("")
    add("**How to read this:** For a linear TF-IDF model, the decision score is exactly `intercept + sum(feature value x coefficient)`. The features below are the largest positive and negative parts of that sum for the predicted class. They are model evidence, not proof that a message is fraudulent. Rule observations come from separate deterministic pattern checks (`src/verity/explanation/rules.py`).")
    add("")
    for ex in demo:
        ev = ex["model_evidence_3class"]
        add(f"## Case: {ex['case']}")
        add("")
        add(f"- True: `{ex['true_label']}` | 3-class predicted: `{ex['predicted_3class']}` | binary predicted: `{ex['predicted_binary']}` | {ex['source']} | {ex['channel']} | {ex['family']} | {ex['word_len']} words")
        add(f"- Text (cleaned): > {ex['clean_text']}")
        add(f"- 3-class decision scores: {ev['scores']} | margin {ev['margin']:.3f} | score check passed: {ev['score_matches_signed_sum']}")
        add("- Model evidence for the predicted class (word features):")
        for item in ev["top_word_positive"][:6]:
            add(f"  - + `{item['feature']}`: contribution {item['contribution']:+.3f} (weight {item['weight']:+.3f}, value {item['value']:.3f})")
        for item in ev["top_word_negative"][:4]:
            add(f"  - - `{item['feature']}`: contribution {item['contribution']:+.3f} (weight {item['weight']:+.3f}, value {item['value']:.3f})")
        add("- Character n-gram evidence (examples): " + ", ".join(
            f"`{i['feature']}` ({i['contribution']:+.3f})" for i in ev["top_positive"] if i["kind"] == "char"
        )[:300] if any(i["kind"] == "char" for i in ev["top_positive"]) else "- Character n-gram evidence: none in top positives")
        if ex["rule_observations"]:
            add("- Rule observations (deterministic, separate from the model):")
            for obs in ex["rule_observations"]:
                add(f"  - `{obs['category']}` / `{obs['rule_id']}`: {obs['description']} -> matches: {', '.join(obs['matches'])}")
        else:
            add("- Rule observations: none")
        add("")

    add("## Largest global word coefficients per class (examples)")
    add("")
    for cls in LABEL_ORDER:
        feat = global_features["3class"][cls]
        add(f"- **3-class `{cls}` pushes toward:** " + ", ".join(f"`{i['feature']}` ({i['weight']:+.2f})" for i in feat["positive_word_features"][:12]))
        add(f"- **3-class `{cls}` pushes away:** " + ", ".join(f"`{i['feature']}` ({i['weight']:+.2f})" for i in feat["negative_word_features"][:8]))
    for cls in ("not_scam", "scam"):
        feat = global_features["binary"][cls]
        add(f"- **Binary `{cls}` pushes toward:** " + ", ".join(f"`{i['feature']}` ({i['weight']:+.2f})" for i in feat["positive_word_features"][:12]))
    add("")
    add("## Practical notes for the interface")
    add("")
    add("- Show a short list of model evidence (word features, readable) and a separate list of rule observations. Label them as different things.")
    add("- Character n-gram features help classification but are hard to read. Show word features first; keep character fragments in a detail view or omit them.")
    add("- Linear SVM scores are not probabilities. Do not show them as a percentage without calibration. Use rank or margin wording, or calibrate later.")
    add("- No list of words is proof of fraud. Phrase explanations as signs that raised or lowered the model score.")
    add("")
    (OUT_DIR / "explainability_demo.md").write_text("\n".join(lines), encoding="utf-8")
    print("Wrote", OUT_DIR / "explainability_demo.md", "| examples:", [e["case"] for e in demo])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
