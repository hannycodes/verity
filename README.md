# Verity — Multilingual Intelligent Online Scam Detection System

Verity is a machine learning application that analyzes digital messages and identifies potential online scams. It is a university software engineering project.

**Current status (end of Day 2):** English data download, EDA, leakage audit, shared preprocessing, and TF-IDF baseline training and evaluation are complete. No Amharic model exists. The interface is not built yet.

## Language scope

| Language | Role | Status |
|---|---|---|
| English | Primary | Dataset downloaded and verified. Model planned for Day 2. |
| Amharic | Secondary | Experimental. No public labeled Amharic scam dataset was found. See `docs/amharic_strategy.md`. |

**Afaan Oromo was removed from the project scope on 2026-12-26** and is not part of this project. The language list is defined in one place: `configs/languages.yaml`.

We do not claim that Amharic detection works. An Amharic model exists only after labeled Amharic data is collected, verified, and evaluated.

## Day 1 results (verified on this machine)

Dataset: **Scam Shield** (`rasheq/scam-shield-sms` on Hugging Face), CC BY 4.0, revision `596ea9aab799041e8629e77b22e43909c008bc36`.

| Split | Rows | Safe | Spam | Scam | Origins |
|---|---|---|---|---|---|
| Train | 44,130 | 18,343 | 4,247 | 21,540 | 17,003 real, 21,899 written (AI), 5,228 translated |
| Validation | 2,126 | 738 | 241 | 1,147 | 2,126 real |
| Test | 2,126 | 740 | 240 | 1,146 | 2,126 real |

Key facts: the test set contains only real messages. In the training set, 61.5% of messages are AI-written (49.6%) or translated (11.8%), so training and test data are different in origin. This is documented in the EDA notebook and must be considered when reading model scores.

Full details: `docs/dataset_registry.md`, `reports/eda_summary.md`, `notebooks/01_eda_english.ipynb`.

## Day 2 results: TF-IDF baselines (English, tested on real messages)

Features: TF-IDF word 1-2 grams plus character 3-5 grams, fit on train only. Models: Logistic Regression and Linear SVM. Models were chosen on validation macro F1. The test split (2,126 real messages) was used once.

| Task | Selected model | Accuracy | Macro F1 | Scam precision | Scam recall | Scam F1 |
|---|---|---|---|---|---|---|
| 3-class (safe / spam / scam) | Linear SVM, C=1 | 0.9407 | 0.9211 | 0.9481 | 0.9564 | 0.9522 |
| Binary (scam vs not_scam) | Linear SVM, C=0.25 | 0.9421 | 0.9418 | 0.9491 | 0.9433 | 0.9462 |

- 3-class test errors: 126 of 2,126 (5.9%). Per-class F1: safe 0.9459, spam 0.8653, scam 0.9522.
- Training origin matters: the same logistic regression scored macro F1 0.9073 with all train rows, 0.9210 with real-only rows (17,003), and 0.5794 with only AI-written and translated rows (27,127). Test is 100% real, so all test scores above are real-message scores.
- The leakage audit found 0 exact or normalized duplicates across splits and 33 test messages (1.55%) with a training neighbor at character similarity >= 0.90.

Full details: `reports/baseline_report.md`, `docs/preprocessing_decisions.md`.

## Project structure

```
verity/
  app.py                  # Streamlit interface (later milestone)
  configs/
    languages.yaml        # approved language scope and status
  data/
    raw/                  # downloaded data (git-ignored)
    processed/            # cleaned data (git-ignored)
    splits/               # saved split indices (later milestone)
  docs/
    dataset_registry.md
    preprocessing_decisions.md
    amharic_strategy.md
  data/splits/             # split manifest with content hashes
  notebooks/
    01_eda_english.ipynb
  src/verity/
    config.py             # paths and language config loader
    data/                 # download, loading, split audit
    preprocessing/        # shared normalize_text(text, language)
    models/               # TF-IDF baseline definitions, later models
    evaluation/           # metrics and report builders
    explanation/          # indicators and feature attribution (later milestone)
  scripts/
    download_datasets.py
    run_notebook.py
    train_baseline.py
    build_baseline_report.py
  models/                 # model artifacts (git-ignored)
  reports/                # EDA and baseline results, figures, reports
  tests/                  # unit tests
```

## Setup (Windows, Git Bash)

Python 3.12 is required.

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
```

## Run Day 1 steps

```bash
# 1. Download the dataset and verify SHA-256 hashes
python scripts/download_datasets.py

# 2. Run the EDA notebook (writes figures and reports/eda_summary.md)
python scripts/run_notebook.py notebooks/01_eda_english.ipynb
```

The download uses plain HTTPS (no Hugging Face account or API key). The raw data stays in `data/raw/` and is not committed.

## Run Day 2 steps

```bash
# Train and evaluate the TF-IDF baselines (CPU only, about 6-10 minutes)
python scripts/train_baseline.py

# Rebuild the markdown report from saved results (fast)
python scripts/build_baseline_report.py

# Run unit tests
python -m unittest discover -s tests
```

Saved models go to `models/baseline/` (git-ignored). Results go to `reports/baseline/` and `reports/baseline_report.md`.

## Approved roadmap (summary)

- **Day 1:** structure, dataset download and verification, EDA. Done.
- **Day 2:** leakage audit, shared preprocessing, TF-IDF baselines, per-class and per-origin evaluation. Done.
- **Day 3:** error analysis, improvements, Amharic data collection kit.
- **Day 4:** multilingual transformer fine-tuning test (CPU-aware).
- **Day 5:** category model, indicators, explanations.
- **Day 6:** analysis service, Streamlit UI, SQLite history.
- **Day 7:** evaluation report, documentation, final checks.

## Documentation

- `docs/dataset_registry.md` — source, license, revision, hashes, verified counts, provenance, known issues.
- `docs/preprocessing_decisions.md` — Day 1 data decisions and planned preprocessing.
- `docs/amharic_strategy.md` — dataset investigation result and responsible collection plan.
- `reports/eda_summary.md` — EDA findings written by the notebook from real data.
- `reports/baseline_report.md` — Day 2 TF-IDF baseline setup, per-class results, origin ablation, confusion matrices, error analysis.

## Responsible use

Verity is an automated aid, not a guarantee. A legitimate message can be marked suspicious, and a scam can pass the filter. Users must not send money, passwords, or codes because of a message.

## Data credit

Scam Shield is built from public research corpora. See the dataset card (stored at `data/raw/scam_shield_sms/README.md`) for credits and per-source licenses: IMC 2025, Mishra & Soni, NCSU, Nazario, Enron-Spam.
