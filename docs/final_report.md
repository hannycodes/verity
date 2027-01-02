# Verity — Technical Report

**Project:** Verity — Message Scam Check  
**Languages:** English and Amharic  
**App:** Streamlit web page (hosted at https://verity-check.streamlit.app/) over a Python inference engine

## 1. What Verity does

Verity checks SMS, email, and chat messages for signs of scam or spam. It runs
as a Streamlit web app (also runnable on a local computer), shows a simple
label, lists the words that affected the result, and adds simple rule checks
(links, urgency, money, password requests, fake sender wording). It never shows
confidence percentages or probabilities, and it never stores messages by
default.

## 2. Labels

| Label | Meaning |
|---|---|
| Safe | Normal or legitimate message |
| Spam | Unwanted promotion or advertisement |
| Scam | Tries to trick the user for money or personal details |

Both languages use the same three labels. For Amharic, the dataset's normal label
(`ham`) maps to Safe. The dataset has no scam label, so its spam rows are split
into Spam and Scam with a keyword rule (`src/verity/amharic/weak_labels.py`).
These are rule-based weak labels, not human scam labels. Prize, lottery, and
donation wording alone stays Spam, because many real promotions use those
words.

## 3. Model

Both languages use one **Naive Bayes** model on **word counts** (bag of words).

1. The message text is cleaned (Unicode form fixed, hidden characters removed,
   spaces collapsed, English lowercased).
2. A `CountVectorizer` counts single words seen at least twice in training
   (up to 30,000 words).
3. `MultinomialNB` compares the word counts with the word counts seen for each
   label in training and picks the most likely label.

TF-IDF and support vector machines are not used. The saved pipeline is
`features` + `clf`, loaded from `models/`. The test split is not used for
training or validation.

For each prediction, the app shows word scores from the Naive Bayes word
probabilities. These scores are not probabilities and are never shown as
percentages.

## 4. Data

| Dataset | Source | License | Rows used |
|---|---|---|---|
| Scam Shield 2.0.0 | `rasheq/scam-shield-sms` on Hugging Face | CC BY 4.0 | 42,373 train / 2,098 validation after cleanup |
| Amharic Phishing Dataset | Zenodo `10.5281/zenodo.15300349` | CC BY 4.0 | 568 train / 118 validation / 231 test |

English cleanup: Safe rows that are ordinary chat or short greetings (for
example "how are you") were removed from train (1,757 rows) and validation
(28 rows). Service messages and work/personal mail remain as Safe examples.
The test split is never loaded by `scripts/train_simple_models.py`.

Amharic cleanup: ham rows that are personal chat (greetings, lunch plans, family
talk) were removed from train (501 rows) and validation (115 rows). Service
notices (bank alerts, deliveries, orders, reminders) remain as ham examples.
The test split is unchanged.

Amharic data: raw 2,540 rows, 1,533 after removing exact duplicates. The data is
small and template-heavy. Its original Spam label mixes scams, promotions, and
official announcements; the weak-label rule splits it into Spam and Scam.

Full data details and hashes are in [`dataset_registry.md`](dataset_registry.md).

## 5. Results (validation only)

| Language | Accuracy | Notes |
|---|---:|---|
| English | 87.8% | Scam recall 92.4%; Safe recall 82.0%; Spam recall 82.6% |
| Amharic | 84.8% | Scored against keyword-rule Spam/Scam labels; only 2 Safe validation rows after cleanup; not evidence of real-world Amharic scam detection |

A separate check on 111 self-collected Amharic Telegram messages (proposed
labels, not confirmed by a native speaker) matched **50 of 111 (45.0%)**. Most
of the wrong results are Safe service notices marked as Scam. The collected
sheet is not used for training. Details are in
[`../reports/collected_check_amharic.md`](../reports/collected_check_amharic.md).

See [`../reports/model_report.md`](../reports/model_report.md) for the full
per-label table and confusion counts.

## 6. Runtime flow

1. Validate input (text type, Unicode, control characters, empty text, 10,000-character limit).
2. Pick the language: user choice (`en`, `am`) or a simple Ethiopic/Latin script check (`auto`).
3. Clean the text with the shared `normalize_text(text, language)`.
4. Collect English rule indicators (links, urgency, finance, credentials, impersonation).
5. If the message is clear English or Amharic small talk with no rule indicators, mark it Safe.
6. Otherwise load the saved model for that language and predict one label.
7. Build word evidence and a non-probabilistic risk level.
8. Show the result, recommended steps, warnings, and limits.

## 7. Module map

| Path | Role |
|---|---|
| `app.py` | Streamlit page: input, language choice, samples, result panels, optional history |
| `src/verity/inference/` | Validation, language routing, model loading, prediction, evidence, risk, result formatting |
| `src/verity/preprocessing/` | Shared text cleaning and the small-talk helper |
| `src/verity/explanation/rules.py` | Simple English pattern rules |
| `src/verity/ui/` | Presentation helpers, CSS theme, optional metadata-only SQLite history |
| `src/verity/data/` | English split loading and download/audit helpers |
| `src/verity/amharic/` | Amharic download, deduplication, grouping, split helpers, and the weak-label rule |
| `scripts/` | Download, Amharic data build, English cleanup + training, notebook runner |
| `tests/` | Unit and app tests |

## 8. Privacy and limits

- Messages are processed in memory and are not stored automatically. The hosted app runs on Streamlit Community Cloud.
- Optional history stores metadata only (time, language, label, risk); no message text.
- A label is not proof of fraud. Real service messages with links can be flagged.
- Scams with few common words can be missed.
- Small talk detection is a simple rule, not a trained model.
- Amharic is trained on a small public dataset with repeated templates. Its Spam and Scam labels come from keyword rules, so it must not be presented as real-world scam detection.

## 9. Next step: real messages collected by students

The current data is public and licensed. To answer a request for self-collected
data, collect a small set of real messages with consent, remove personal
details, label them by hand with the three labels, and score them with the
saved model as a separate check. Do not retrain on them unless the project
scope is changed. A checklist is in [`amharic_strategy.md`](amharic_strategy.md).
