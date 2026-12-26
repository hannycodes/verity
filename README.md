# Verity — Multilingual Intelligent Online Scam Detection System

Verity is a machine learning application that analyzes digital messages and identifies potential online scams. It is a university software engineering project.

**Current status (end of Day 5):** English data download, EDA, leakage audit, TF-IDF baselines, validation experiments, final English models, and explainability tools are complete. The **official English test set is frozen**. Day 4 added an **experimental Amharic track** with a verified Zenodo dataset, leakage-safe split, and small binary baseline. Day 5 added the **unified prediction engine** (`src/verity/inference/`) for the saved English three-class, English binary, and experimental Amharic models, with input checks, explanations, risk wording, and mandatory limits. The Amharic data has strong shortcuts and label-scope problems, so its results are **not** evidence of real-world Amharic scam detection. No transformer was trained. The Streamlit interface is not built yet.

## Language scope

| Language | Role | Status |
|---|---|---|
| English | Primary | TF-IDF models selected on validation (Days 2-3) and integrated in the prediction engine (Day 5). Three-class is the primary mode; binary is a simplified mode. Test set frozen. |
| Amharic | Secondary | Experimental binary ham/spam model integrated with mandatory warnings (Day 5). One small Zenodo candidate only; not validated for real-world detection. See `docs/amharic_strategy.md`. |

**Afaan Oromo was removed from the project scope on 2026-12-26** and is not part of this project. The language list is defined in one place: `configs/languages.yaml`.

We do not claim that Amharic detection works. The Amharic numbers on the Zenodo file are dataset-internal experiments only. A trustworthy Amharic model needs real labeled data collected with consent.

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

Full details: `reports/baseline_report.md`, `docs/preprocessing_decisions.md`. The Day 2 test results above are historical; the test split is now frozen.

## Day 3 results: validation-only improvements (English)

All numbers below are validation numbers (2,126 real messages). No test data was loaded on Day 3.

| Model (selected on validation) | Accuracy | Macro F1 | Scam precision | Scam recall | Scam F1 |
|---|---|---|---|---|---|
| 3-class final: baseline features, balanced weights, real-only train (17,003 rows) | 0.9506 | 0.9365 | 0.9529 | 0.9695 | 0.9611 |
| Binary final: baseline features, real-only train (17,003 rows) | 0.9581 | 0.9578 | 0.9576 | 0.9651 | 0.9614 |
| Day 2 chosen baseline, for comparison (all train, 44,130 rows) | 3-class 0.9407 / binary 0.9468 | 3-class 0.9250 / binary 0.9466 | 0.9500 / 0.9559 | 0.9616 / 0.9451 | 0.9558 / 0.9505 |

Key findings:
- Real-only training beat all-train training on validation for both views (3-class macro F1 0.9365 vs 0.9250; binary 0.9578 vs 0.9466). Written/translated-only training was much worse.
- Balanced class weights helped the 3-class model (spam recall 0.830 -> 0.859). No feature change beat the baseline features (word 1-2 + char 3-5).
- Error analysis: false positives are mostly prize/giveaway wording and real service messages with links; missed scams are usually delivery-phishing emails with unrelated appended text and messages with few scam indicators.
- Explainability: exact linear feature contributions (word features) plus separate rule-based indicators; linear scores are not probabilities and are not proof of fraud.

Full details: `reports/day3_report.md`, `docs/experiments_day3.md`, `reports/day3/`.

## Amharic status (experimental, end of Day 4)

Dataset: **Amharic Phishing Dataset for Ethiopian Fintech Context** (Zenodo DOI `10.5281/zenodo.15300349`, CC BY 4.0, raw file SHA-256 verified, stored unchanged in `data/raw/amharic_zenodo/`). Raw: 2,540 rows. Cleaned: 1,533 messages (ham 773 / spam 760) after removing 1,007 duplicate rows, grouped into 996 related-message groups, split 1,069 / 233 / 231 (train / val / test, seed 42) with no group crossing splits.

All numbers below are experimental and dataset-internal only. Validation n=233, test n=231.

| System | Val accuracy | Val macro F1 | Test accuracy | Test macro F1 |
|---|---|---|---|---|
| Majority (ham) | 0.5021 | 0.3343 | 0.5065 | 0.3362 |
| Length only (>= 66 chars) | 0.9270 | 0.9270 | 0.9048 | 0.9047 |
| URL presence only | 0.7468 | 0.7288 | 0.7100 | 0.6824 |
| TF-IDF + Linear SVM (C=1, no weights) | 0.9871 | 0.9871 | 0.9610 | 0.9610 |

Key limits: one simple length rule reaches 0.9047 test macro F1; the labels mix warnings/official broadcasts into spam and real service messages into ham; the file looks templated or synthetic; the collection method is unknown. **Do not use these numbers as real-world Amharic detection quality.** No transformer was trained. Full details: `reports/day4_report.md`, `docs/experiments_day4.md`, `reports/day4/`, `docs/amharic_strategy.md`.

## Unified prediction engine (end of Day 5)

Code: `src/verity/inference/`. Contract: `docs/inference_contract.md`. Design: `docs/architecture.md`. No UI, database, or service exists yet.

| Language | Mode | Saved model | Output labels | Status |
|---|---|---|---|---|
| English | `primary` / `three_class` | `models/final/final_3class.joblib` | `safe`, `spam`, `scam` | Primary English mode. Validation macro F1 0.9365 (Day 3); test not re-evaluated. |
| English | `binary` | `models/final/final_binary.joblib` | `not_scam`, `scam` | Separate simplified result. Validation macro F1 0.9578. |
| Amharic | `primary` / `binary` -> `experimental_binary` | `models/amharic/final_amharic.joblib` | `ham`, `spam` | Experimental only. Always warns and asks for human review. |

What the engine does:
- Validates input: must be text, non-empty, clean Unicode, no control characters, at most 10,000 characters.
- Selects language with `auto` (simple Ethiopic/Latin script check), or uses explicit `en` / `am`. Afaan Oromo is rejected.
- Normalizes with the shared `normalize_text(text, language)` before every prediction. URLs and emails are preserved.
- Routes to the right saved model. Class labels are read by name from the saved pipeline (the saved 3-class order is `safe`, `scam`, `spam`, not the report order).
- Returns classification, risk category, plain explanation, word-level model evidence, rule-based indicators (English only), recommended user action, warnings, and limitations.
- Keeps model evidence separate from rule checks. Does **not** output probabilities, confidence percentages, or raw Linear SVM scores. Risk categories are descriptive labels, not calibrated probabilities.
- Uses `needs_review` when the model says low risk but rule checks find two or more indicator categories, and always for Amharic experimental results.

Limits to state clearly in any future UI:
- Not proof of fraud. A legitimate message can be flagged, and a scam can pass.
- English models were trained on public data (Scam Shield). Real service messages with links are a known weak point. The dataset authors replaced many links, emails, and numbers with mask tokens such as `<url>`; the engine preserves real URLs and emails, so requests with real links differ from some training examples.
- Amharic is an unvalidated experiment on a small, template-heavy dataset with mixed labels. It must never be shown as real-world Amharic scam detection, and its numbers are never mixed with English.
- Rule-based indicators exist for English only in this version.

```python
from verity.inference import VerityEngine

engine = VerityEngine()
result = engine.predict("Dear customer, your bank account is blocked. Verify at http://example.com", language="en")
print(result["classification"], result["risk"]["category"])
```

Model artifact note: the English joblib files come from Day 3. Day 4 did not save an Amharic joblib file, so Day 5 created `models/amharic/final_amharic.joblib` once with the exact approved Day 4 settings using `scripts/save_amharic_inference_model.py` (fit on the train split; checked against stored validation metrics only; test split not used). Model files are git-ignored; rebuild the Amharic artifact with that script after a fresh clone.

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
    architecture.md       # Day 5 prediction engine architecture
    inference_contract.md # Day 5 input/output contract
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
    experiments/          # fixed feature configurations for validation experiments
    explanation/          # linear feature evidence and rule-based indicators
    amharic/              # experimental Amharic track (download, cleaning, grouping, baselines)
    inference/            # Day 5 unified prediction engine (models, preprocessing, explanation, risk)
  scripts/
    download_datasets.py
    run_notebook.py
    train_baseline.py
    build_baseline_report.py
    run_feature_experiments.py
    run_origin_experiment.py
    analyze_validation_errors.py
    select_and_save_final.py
    explain_examples.py
    download_amharic.py
    run_amharic_dataset.py
    run_amharic_baselines.py
    save_amharic_inference_model.py  # rebuilds the git-ignored experimental Amharic joblib
  models/                 # model artifacts (git-ignored): baseline/, final/, amharic/
  reports/                # EDA, baseline, Day 3 validation, and Day 4 Amharic results/reports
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

## Run Day 3 steps (validation only; test set frozen)

```bash
python scripts/analyze_validation_errors.py   # validation error analysis
python scripts/run_feature_experiments.py     # feature configs + class weights (about 14 min)
python scripts/run_origin_experiment.py       # training-origin comparison (about 4 min)
python scripts/select_and_save_final.py       # pick by validation and save final models
python scripts/explain_examples.py            # explainability demo on validation examples
```

Outputs go to `reports/day3/`. Final models: `models/final/final_3class.joblib`, `models/final/final_binary.joblib` (git-ignored). Inference must call `normalize_text(text, 'en')` before the saved pipeline.

## Run Day 4 steps (Amharic experimental; English test stays frozen)

```bash
python scripts/download_amharic.py       # download raw file, verify SHA-256 and MD5
python scripts/run_amharic_dataset.py    # audit, deduplicate, group related messages, split
python scripts/run_amharic_baselines.py  # heuristic + ML baselines and diagnostics (a few seconds of compute)
```

Outputs go to `reports/day4/`, the cleaned dataset to `data/processed/amharic_zenodo/`, and the split to `data/splits/amharic_zenodo/`. Day 4 code never loads the English splits. Tests for this track: `python -m unittest discover -s tests -p "test_day4.py"` (27 tests).

## Run Day 5 steps (prediction engine; no UI)

```bash
# Only needed if models/amharic/final_amharic.joblib is missing (fresh clone):
python scripts/save_amharic_inference_model.py   # Day 4 approved settings; train + validation only

# Inference engine tests (saved models; no retraining)
python -m unittest discover -s tests -p "test_day5.py"
```

Example:

```python
from verity.inference import VerityEngine

engine = VerityEngine()
print(engine.predict("Hi mum, see you at dinner tonight.")["classification"])
print(engine.predict("TeleBirr: ማስጠንቀቂያ! አካውንትዎ በቅርቡ ይዘጋል።", language="am")["risk"])
```

No Streamlit app, database, or API service exists yet. The engine never loads the frozen test splits and never retrains models.

## Approved roadmap (summary)

- **Day 1:** structure, dataset download and verification, EDA. Done.
- **Day 2:** leakage audit, shared preprocessing, TF-IDF baselines, per-class and per-origin evaluation. Done.
- **Day 3:** validation error analysis, feature/class-weight and training-origin experiments, final English models selected on validation, explainability tools, Amharic dataset research. Done (test set frozen).
- **Day 4:** Amharic dataset verification, audit, cleaning, leakage-safe split, shortcut baselines, and experimental ML baseline. Done. Transformer not trained (not justified by the baseline evidence).
- **Day 5:** unified prediction engine: model loading, input checks, language routing, explanations, risk wording, and tests. Done (no UI yet).
- **Day 6:** analysis service, Streamlit UI, SQLite history (next).
- **Day 7:** evaluation report, documentation, final checks.

## Documentation

- `docs/dataset_registry.md` — source, license, revision, hashes, verified counts, provenance, known issues.
- `docs/preprocessing_decisions.md` — Day 1 data decisions and planned preprocessing.
- `docs/amharic_strategy.md` — dataset investigation result and responsible collection plan.
- `reports/eda_summary.md` — EDA findings written by the notebook from real data.
- `reports/baseline_report.md` — Day 2 TF-IDF baseline setup, per-class results, origin ablation, confusion matrices, error analysis.
- `reports/day3_report.md` — Day 3 validation error analysis, experiments, final model comparison, explainability, Amharic progress.
- `docs/experiments_day3.md` — all Day 3 configurations and validation result tables.
- `reports/day4_report.md` — Day 4 Amharic audit, cleaning, split, shortcut baselines, ML baseline, shortcut evidence, limits, and recommendation.
- `docs/experiments_day4.md` — all Day 4 Amharic experiment details and tables.
- `docs/architecture.md` — Day 5 prediction engine modules, data flow, models, evidence, risk logic.
- `docs/inference_contract.md` — Day 5 input/output contract, routing, error classes, guarantees.

## Responsible use

Verity is an automated aid, not a guarantee. A legitimate message can be marked suspicious, and a scam can pass the filter. Users must not send money, passwords, or codes because of a message.

## Data credit

Scam Shield is built from public research corpora. See the dataset card (stored at `data/raw/scam_shield_sms/README.md`) for credits and per-source licenses: IMC 2025, Mishra & Soni, NCSU, Nazario, Enron-Spam.

The experimental Amharic dataset is "Amharic Phishing Dataset for Ethiopian Fintech Context" by Murad Tadesse, Zenodo DOI `10.5281/zenodo.15300349`, CC BY 4.0. Local raw and cleaned copies are not redistributed in git. Its data-quality limits are documented in `docs/dataset_registry.md`.
