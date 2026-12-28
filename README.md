# Verity — Multilingual Online Scam Detection

Verity is a local message-screening application built as a university software engineering project. It examines SMS, email, and chat messages using saved TF-IDF + Linear SVM models, separates model word evidence from deterministic rule checks, and presents plain-language explanations without uploading or automatically storing submitted messages.

**Status:** Complete local application. English three-class and binary models are the primary models (official English test set remains frozen after the Day 2 baseline evaluation). Amharic binary (`ham` / `spam`) support is **experimental only**, always shows an experimental warning, and recommends human review. **Afaan Oromo** was removed from scope on 2026-12-26 (`configs/languages.yaml`). No transformer was trained.

## Language Scope

| Language | Role | Modes | Saved Model | Status |
|---|---|---|---|---|
| English (`en`) | Primary | `three_class` (`safe`, `spam`, `scam`), `binary` (`scam`, `not_scam`) | `models/final/final_3class.joblib`, `models/final/final_binary.joblib` | Selected on validation (n=2,126). Official test split remains frozen. |
| Amharic (`am`) | Experimental | `experimental_binary` (`ham`, `spam`) | `models/amharic/final_amharic.joblib` | Dataset-internal feasibility model only. Not production-ready. Always flags `needs_review`. |

## Key Results Summary

### English (Scam Shield 2.0.0, CC BY 4.0)

**Day 2 historical test results** (official test split, n=2,126 real messages; trained on all 44,130 rows):

| Task | Model | Accuracy | Macro F1 | Scam P | Scam R | Scam F1 |
|---|---|---|---|---|---|---|
| Three-class | `LinearSVC(C=1.0)` | 0.9407 | 0.9211 | 0.9481 | 0.9564 | 0.9522 |
| Binary | `LinearSVC(C=0.25)` | 0.9421 | 0.9418 | 0.9491 | 0.9433 | 0.9462 |

**Day 3 final selected models** (validation only, n=2,126 real messages; trained on 17,003 real-only rows; official test split **not** re-evaluated):

| Model | Config | Val Accuracy | Val Macro F1 | Scam P | Scam R | Scam F1 |
|---|---|---|---|---|---|---|
| Three-class (primary) | `LinearSVC(C=1.0, class_weight="balanced")` | 0.9506 | 0.9365 | 0.9529 | 0.9695 | 0.9611 |
| Binary (simplified) | `LinearSVC(C=0.25)` | 0.9581 | 0.9578 | 0.9576 | 0.9651 | 0.9614 |

### Amharic Experimental (Zenodo DOI `10.5281/zenodo.15300349`, CC BY 4.0)

Dataset-internal only (1,533 deduplicated messages: 1,069 train / 233 val / 231 test). **Not** evidence of real-world Amharic scam detection.

| System | Val Macro F1 | Test Macro F1 |
|---|---|---|
| Majority (`ham`) | 0.3343 | 0.3362 |
| Length rule (`>= 66` chars) | 0.9270 | 0.9047 |
| URL presence rule | 0.7288 | 0.6824 |
| `LinearSVC(C=1.0)`, unweighted | 0.9871 | 0.9610 |

Full methodology, diagrams, error analyses, and limitations are consolidated in [`docs/final_report.md`](docs/final_report.md).

## Running Locally

Requires **Python 3.12**.

```bash
# Install dependencies
python -m pip install -r requirements.txt

# Launch the Streamlit app (binds 127.0.0.1:8501)
python -m streamlit run app.py
```

Open **http://127.0.0.1:8501** in your browser. The app uses a light paper theme by default. Use the moon button in the header to switch to the dark theme, and the sun button to switch back.

### Fresh Clone Model Rebuild

Model artifacts (`models/`) and raw/processed datasets (`data/raw/`, `data/processed/`) are git-ignored:

```bash
python scripts/download_datasets.py
python scripts/select_and_save_final.py
python scripts/download_amharic.py
python scripts/run_amharic_dataset.py
python scripts/save_amharic_inference_model.py
```

### Tests

Run tests without touching the frozen English or Amharic test splits:

```bash
python -m unittest tests.test_preprocessing tests.test_day3 tests.test_day5 tests.test_day6 -v
```

### Python Engine Usage

```python
from verity.inference import VerityEngine

engine = VerityEngine()
result = engine.predict(
    "Dear customer, your bank account has been blocked. Verify at http://example.com",
    language="en",
)
print(result["classification"]["display"], result["risk"]["category"])
```

## Privacy and Limitations

- Submitted messages are processed locally and are **not stored automatically**.
- No external message-processing API, external font, script, or analytics service is used. Streamlit usage stats are disabled in `.streamlit/config.toml`.
- Optional metadata-only SQLite history (`data/ui_history/verity_history.sqlite3`, git-ignored) is **off by default** and never stores message text or evidence words.
- Predictions are **not proof of fraud** and are **never shown as probabilities or confidence percentages**.
- Models can misclassify legitimate service messages with links and miss scams with few typical keywords.
- Amharic support is experimental only (`needs_review` always) and has no rule-based indicators.

## Repository Structure

```text
verity/
  app.py                     # Single-page Streamlit frontend
  .streamlit/config.toml     # Light theme, loopback binding, telemetry off
  configs/languages.yaml     # Canonical language scope registry
  docs/
    final_report.md          # Consolidated technical documentation + Mermaid diagrams
    architecture.md          # Engine and UI module architecture
    inference_contract.md    # VerityEngine v1 input/output contract
    dataset_registry.md      # Sources, licenses, SHA-256 hashes, verified counts
    preprocessing_decisions.md
    amharic_strategy.md      # Amharic audit, caveats, responsible collection plan
    experiments_day3.md      # Full English validation experiment tables
    experiments_day4.md      # Full Amharic experimental tables and diagnostics
  data/
    raw/                     # Downloaded source files (git-ignored)
    processed/               # Cleaned files (git-ignored)
    splits/                  # Split manifests and group-stratified split table
    ui_history/              # Opt-in metadata-only SQLite DB (git-ignored)
  models/                    # Saved joblib pipelines (git-ignored)
  notebooks/
    01_eda_english.ipynb     # Reproducible English EDA notebook
  reports/
    eda_summary.md           # Generated EDA summary
    baseline_report.md       # Generated Day 2 baseline report
    eda/, baseline/, day3/, day4/  # Metrics JSON, CSVs, figures, error logs
  scripts/                   # Download, audit, train, export, and report CLI scripts
  src/verity/                # Library package (inference, preprocessing, explanation, ui, ...)
  tests/                     # Unit and AppTest integration tests
```

## Documentation Index

- [`docs/final_report.md`](docs/final_report.md) — Complete system documentation, results, limitations, and Mermaid diagrams (recommended starting point for project defense/review).
- [`docs/architecture.md`](docs/architecture.md) — Inference engine and Streamlit frontend structure.
- [`docs/inference_contract.md`](docs/inference_contract.md) — `VerityEngine.predict()` contract and error classes.
- [`docs/dataset_registry.md`](docs/dataset_registry.md) — Sources, licenses, SHA-256 checksums, verified counts, and caveats.
- [`docs/preprocessing_decisions.md`](docs/preprocessing_decisions.md) — Logged preprocessing, splitting, and feature decisions.
- [`docs/amharic_strategy.md`](docs/amharic_strategy.md) — Amharic investigation and responsible data-collection plan.
- [`docs/experiments_day3.md`](docs/experiments_day3.md) — Complete English Day 3 validation tables.
- [`docs/experiments_day4.md`](docs/experiments_day4.md) — Complete Amharic Day 4 experimental tables.
- [`reports/eda_summary.md`](reports/eda_summary.md) — Generated EDA summary from the notebook.
- [`reports/baseline_report.md`](reports/baseline_report.md) — Generated Day 2 baseline report.

## Data Credits

- **Scam Shield 2.0.0** (`rasheq/scam-shield-sms`, CC BY 4.0) built from IMC 2025, Mishra & Soni, NCSU, Nazario, and Enron-Spam.
- **Amharic Phishing Dataset for Ethiopian Fintech Context** by Murad Tadesse (Zenodo DOI `10.5281/zenodo.15300349`, CC BY 4.0). Raw and cleaned copies are not redistributed in Git.
