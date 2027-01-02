# Verity — Message Scam Check

Verity is a web app for checking SMS, email, and chat messages. It is a
university software engineering project. It gives a simple label, shows the
words that affected the result, and checks common warning signs with simple
rules. Messages stay on the device and are not stored by default.

## Two languages, one simple model each

| Language | Labels | Status |
|---|---|---|
| English | Safe, Spam, Scam | Main model |
| Amharic | Safe, Spam, Scam | Same three-label model |

**What the labels mean**

- **Safe** — a normal or legitimate message (receipt, OTP code, bank alert, work or personal mail).
- **Spam** — an unwanted promotion or advertisement. Not always fraud.
- **Scam** — a message that tries to trick you for money, passwords, or personal details.

For Amharic, the dataset's normal label (`ham`) maps to **Safe**. The dataset has
no scam label, so its spam rows are split into **Spam** and **Scam** with a
keyword rule (see `src/verity/amharic/weak_labels.py`). These are rule-based
weak labels, not human scam labels. Prize, lottery, and donation wording alone
stays **Spam**, because many real promotions use those words.

Each language has one model.

## Model

Both models use **Naive Bayes on word counts** (bag of words):

1. Count the words in the message.
2. Compare those counts with the words seen for each label in training.
3. Pick the most likely label.

There is no TF-IDF and no support vector machine. The app never shows
confidence percentages or probabilities. Word scores are shown only as simple
evidence, not as probabilities.

### Validation results

| Language | Training rows | Validation rows | Validation accuracy |
|---|---:|---:|---:|
| English | 42,373 | 2,098 | 87.8% |
| Amharic | 568 | 118 | 84.8%* |

English scam recall on validation is 92.4% (the model caught 1,060 of 1,147 scam
messages). *Amharic validation is scored against the keyword-rule spam/scam
labels and has only 2 Safe messages after cleanup, so its accuracy is not
meaningful. Full details are in [`reports/model_report.md`](reports/model_report.md).

## Data

| Dataset | Source | License | Local path |
|---|---|---|---|
| Scam Shield 2.0.0 | Hugging Face `rasheq/scam-shield-sms` | CC BY 4.0 | `data/raw/scam_shield_sms/` |
| Amharic Phishing Dataset | Zenodo DOI `10.5281/zenodo.15300349` | CC BY 4.0 | `data/raw/amharic_zenodo/` and `data/processed/amharic_zenodo/` |

Raw and processed data files are git-ignored.

### Normal conversation removed (English and Amharic)

Rows that are ordinary chat or short greetings (for example "how are you")
were removed from training and validation in both languages.

English (Safe rows):

| Split | Before | Removed | After |
|---|---:|---:|---:|
| Train | 44,130 | 1,757 | 42,373 |
| Validation | 2,126 | 28 | 2,098 |

Service messages and work/personal mail stay as Safe examples. The clean copy is
at `data/processed/scam_shield_sms/english_clean.csv`.

Amharic (ham rows):

| Split | Before | Removed (personal chat) | After |
|---|---:|---:|---:|
| Train | 1,069 | 501 | 568 |
| Validation | 233 | 115 | 118 |

Most ham messages in the Amharic dataset are personal chat (greetings, lunch
plans, family talk). Only service notices stay as Safe (bank alerts,
deliveries, orders, reminders). The clean copy is at
`data/processed/amharic_zenodo/amharic_clean_train_val.csv`. The test split is
never loaded, changed, or scored by the training script.

A small readable small-talk rule marks clear English and Amharic greetings as
Safe at run time. Messages that mention offers, links, money, codes, or accounts
are never caught by this rule.

## Live app

Open **https://verity-check.streamlit.app/** in a browser.

## Run the app locally

Requires **Python 3.12**.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open **http://127.0.0.1:8501**.

## Rebuild the models from a fresh clone

```bash
python scripts/download_datasets.py
python scripts/download_amharic.py
python scripts/run_amharic_dataset.py
python scripts/train_simple_models.py
```

This writes the two model files to `models/final/english_naive_bayes.joblib`
and `models/amharic/amharic_naive_bayes.joblib`, and writes
`reports/model_report.md` and `reports/model_report.json`.

## Tests

```bash
python -m unittest tests.test_preprocessing tests.test_data_and_metrics tests.test_day3 tests.test_day4 tests.test_day5 tests.test_day6 -v
```

## Python usage

```python
from verity.inference import VerityEngine

engine = VerityEngine()
result = engine.predict(
    "Congratulations! You won a prize. Click http://example.com to claim it.",
    language="en",
)
print(result["classification"]["display"], result["risk"]["category"])
```

## Privacy and limits

- Messages are processed in memory and are **not stored automatically**.
- The hosted app runs on Streamlit Community Cloud. Messages go to that server for analysis only.
- Optional metadata-only history is off by default and never stores message text.
- A label is a warning sign, not proof of fraud. A Safe label is not a guarantee.
- Genuine service messages with links can be marked as spam or scam.
- Scams with few common words can be missed.
- Amharic is trained on a small public dataset with repeated templates. Its
  Spam and Scam labels come from keyword rules, not human scam labels.

## Repository structure

```text
verity/
  app.py                       # Streamlit single-page app
  configs/languages.yaml       # English and Amharic scope
  docs/
    final_report.md            # Short technical report
    dataset_registry.md        # Sources, licenses, hashes, counts
    amharic_strategy.md        # Amharic limits and data-collection checklist
  data/
    raw/                       # Downloaded source files (git-ignored)
    processed/                 # Cleaned data and English clean copy (git-ignored)
    splits/                    # Amharic split table
  models/                      # Saved joblib models (English and Amharic Naive Bayes)
  notebooks/01_eda_english.ipynb
  reports/
    model_report.md            # Model, cleaning, and validation results
    eda_summary.md             # Dataset exploration summary
  scripts/
    download_datasets.py       # English download + hash check
    download_amharic.py        # Amharic download + hash check
    run_amharic_dataset.py     # Amharic cleaning, grouping, split
    train_simple_models.py     # Clean English data + train both Naive Bayes models
    run_notebook.py            # Run the EDA notebook
  src/verity/                  # App logic, inference engine, UI, data helpers
  tests/                       # Unit and app tests
```

## Docs

- [`docs/final_report.md`](docs/final_report.md) — short technical report and module map.
- [`docs/dataset_registry.md`](docs/dataset_registry.md) — data sources, hashes, and known issues.
- [`docs/amharic_strategy.md`](docs/amharic_strategy.md) — Amharic audit and a checklist for collecting real messages.
- [`reports/model_report.md`](reports/model_report.md) — what the model is, data cleanup, and validation scores.

## Data credits

- **Scam Shield 2.0.0** (`rasheq/scam-shield-sms`, CC BY 4.0), built from IMC 2025, Mishra & Soni, NCSU, Nazario, and Enron-Spam.
- **Amharic Phishing Dataset for Ethiopian Fintech Context** by Murad Tadesse (Zenodo DOI `10.5281/zenodo.15300349`, CC BY 4.0).
