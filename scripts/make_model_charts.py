"""Make charts for the saved Naive Bayes model.

Reads:
  models/final/english_naive_bayes.joblib
  reports/model_report.json

Writes to reports/charts/:
  fig_model_confusion_en.png   - English validation confusion matrix (counts)
  fig_model_scores_en.png      - English validation precision, recall, F1 by label
  fig_word_scores_en_scam.png  - words that push toward or away from Scam
  word_scores_en_scam.csv      - the word score table used in the chart

The word score is the Naive Bayes log-probability of the word in Scam minus its
average log-probability in the other labels. Positive scores support Scam.
Negative scores support another label. These scores are not probabilities.

Usage:
    python scripts/make_model_charts.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from verity.config import MODELS_DIR, REPORTS_DIR  # noqa: E402

EN_MODEL = MODELS_DIR / "final" / "english_naive_bayes.joblib"
REPORT = REPORTS_DIR / "model_report.json"
OUT = REPORTS_DIR / "charts"

INK = "#26332B"
SOFT = "#5E6A60"
ACCENT = "#455C49"
PAPER = "#F8F7F2"
TINT = "#E8E5DC"

plt.rcParams.update(
    {
        "figure.dpi": 130,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "font.size": 10,
        "figure.facecolor": PAPER,
        "axes.facecolor": PAPER,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": SOFT,
        "ytick.color": SOFT,
    }
)


def confusion_chart(metrics: dict, labels: list[str], title: str, path: Path) -> None:
    """Draw the validation confusion matrix as a table of counts."""
    cm = np.array(metrics["confusion_matrix"]["matrix"])
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.imshow(cm, cmap="Greens", vmin=0, vmax=cm.max())
    for i in range(len(labels)):
        for j in range(len(labels)):
            value = int(cm[i, j])
            ax.text(
                j,
                i,
                f"{value:,}",
                ha="center",
                va="center",
                fontsize=11,
                fontweight="bold",
                color=PAPER if value > cm.max() * 0.55 else INK,
            )
    ax.set_xticks(range(len(labels)), [l.capitalize() for l in labels])
    ax.set_yticks(range(len(labels)), [l.capitalize() for l in labels])
    ax.set_xlabel("Predicted label")
    ax.set_ylabel("True label")
    ax.set_title(title)
    ax.grid(False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def scores_chart(metrics: dict, path: Path) -> None:
    """Draw precision, recall, and F1 for each English label."""
    labels = [c["label"].capitalize() for c in metrics["per_class"]]
    precision = [c["precision"] for c in metrics["per_class"]]
    recall = [c["recall"] for c in metrics["per_class"]]
    f1 = [c["f1"] for c in metrics["per_class"]]
    x = np.arange(len(labels))
    width = 0.26
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    for i, (name, values, color) in enumerate(
        [
            ("Precision", precision, ACCENT),
            ("Recall", recall, "#7D9480"),
            ("F1", f1, "#B9A27E"),
        ]
    ):
        bars = ax.bar(x + (i - 1) * width, values, width, label=name, color=color)
        ax.bar_label(bars, fmt="%.2f", fontsize=8, padding=2, color=SOFT)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title("English validation scores by label")
    ax.legend(frameon=False, loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def word_scores(pipeline, target_label: str, top_k: int = 8) -> pd.DataFrame:
    """Return the top words for and against one label."""
    try:
        features = pipeline.named_steps["features"]
        classifier = pipeline.named_steps["clf"]
        names = np.asarray(features.get_feature_names_out(), dtype=object)
        classes = [str(label) for label in classifier.classes_]
        target = classes.index(target_label)
        log_prob = np.asarray(classifier.feature_log_prob_, dtype=float)
        others = [i for i in range(len(classes)) if i != target]
        difference = log_prob[target] - log_prob[others].mean(axis=0)
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"Could not read the model word scores: {exc}") from exc

    order = np.argsort(difference)
    rows = []
    for position in order[::-1][:top_k]:
        rows.append({"word": str(names[position]), "score": round(float(difference[position]), 3)})
    for position in order[:top_k]:
        rows.append({"word": str(names[position]), "score": round(float(difference[position]), 3)})
    return pd.DataFrame(rows)


def word_scores_chart(scores: pd.DataFrame, target_label: str, path: Path) -> None:
    """Draw words that push toward (positive) or away from (negative) one label."""
    ordered = scores.sort_values("score")
    colors = [ACCENT if s > 0 else "#B07A6A" for s in ordered["score"]]
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    bars = ax.barh(ordered["word"], ordered["score"], color=colors)
    ax.bar_label(bars, fmt="%.2f", fontsize=7, padding=2, color=SOFT)
    ax.axvline(0, color=INK, linewidth=0.8)
    ax.set_xlabel("Word score (not a probability)")
    ax.set_title(f"English model: words that push toward or away from {target_label}")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    if not EN_MODEL.exists():
        print(f"Model not found: {EN_MODEL}. Run scripts/train_simple_models.py first.")
        return 1
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    metrics = report["english"]["validation"]
    labels = metrics["confusion_matrix"]["labels"]
    OUT.mkdir(parents=True, exist_ok=True)

    confusion_chart(
        metrics,
        labels,
        f"English validation confusion matrix (n={metrics['n']:,})",
        OUT / "fig_model_confusion_en.png",
    )
    scores_chart(metrics, OUT / "fig_model_scores_en.png")

    pipeline = joblib.load(EN_MODEL)
    scores = word_scores(pipeline, "scam")
    scores.to_csv(OUT / "word_scores_en_scam.csv", index=False)
    word_scores_chart(scores, "Scam", OUT / "fig_word_scores_en_scam.png")

    print(f"Wrote charts to {OUT}")
    for name in (
        "fig_model_confusion_en.png",
        "fig_model_scores_en.png",
        "fig_word_scores_en_scam.png",
        "word_scores_en_scam.csv",
    ):
        print(" ", name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
