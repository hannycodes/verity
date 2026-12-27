# Verity — Final Technical Documentation

**Project:** Verity — Multilingual Intelligent Online Scam Detection System  
**Scope:** English (primary) and Amharic (experimental)  
**Out of scope:** Afaan Oromo (removed from project scope on 2026-12-26)  
**Application:** Local single-page Streamlit web interface over a modular Python inference engine

---

## 1. Project Overview and Objectives

Verity analyzes SMS, email, and chat messages locally to help users recognize suspected online scams and understand the wording cues behind each flag. It was developed as a university software engineering project prioritizing reproducibility, honest evaluation, transparent explanations, and user privacy over black-box complexity.

### Objectives

1. Build a reproducible, leakage-audited data pipeline for English scam classification using public, properly licensed data.
2. Train and evaluate interpretable linear baselines (TF-IDF + Linear SVM / Logistic Regression) with strict separation between validation tuning and frozen test data.
3. Investigate Amharic feasibility honestly without exaggerating results or mixing Amharic and English metrics.
4. Provide a clean inference engine that enforces shared preprocessing, explicit input validation, non-probabilistic risk labels, and separated rule-based vs model-based explanations.
5. Deliver a local, privacy-preserving web interface where submitted messages are never uploaded or automatically stored.

---

## 2. System Architecture

Verity separates offline research/training scripts from runtime inference and the web interface. The UI never imports training loaders, fits models, or touches test splits.

```mermaid
flowchart TD
    User["User (Desktop or Mobile Browser)"]
    UI["Streamlit Frontend<br/>app.py + src/verity/ui/"]
    Engine["VerityEngine<br/>src/verity/inference/engine.py"]
    Pre["Input Validation &<br/>normalize_text()"]
    Lang["Language Routing<br/>auto / en / am"]
    Store["ModelStore (lazy cache)<br/>src/verity/inference/models.py"]
    EN3["final_3class.joblib<br/>(safe / spam / scam)"]
    EN2["final_binary.joblib<br/>(scam / not_scam)"]
    AM["final_amharic.joblib<br/>(ham / spam, experimental)"]
    Explain["Linear Word Evidence<br/>src/verity/explanation/linear.py"]
    Rules["English Rule Indicators<br/>src/verity/explanation/rules.py"]
    Risk["Risk & Action Formatter<br/>risk.py + formatter.py"]
    Hist["Optional SQLite History<br/>(OFF by default, metadata only)"]

    User --> UI
    UI --> Engine
    Engine --> Pre --> Lang --> Store
    Store --> EN3
    Store --> EN2
    Store --> AM
    EN3 --> Explain
    EN2 --> Explain
    AM --> Explain
    Pre --> Rules
    Explain --> Risk
    Rules --> Risk
    Risk --> UI
    UI -.->|"opt-in only"| Hist
```

### Module Layout

| Layer | Path | Responsibility |
|---|---|---|
| Entrypoint | `app.py` | Thin Streamlit web app, session state, workspace controls, error handling |
| UI helpers | `src/verity/ui/presentation.py` | Pure input status checks, sample messages, escaped HTML section builders |
| UI theme | `src/verity/ui/theme.py` | Local CSS (Stille-inspired ivory/grid/sage aesthetic), responsive layout |
| Optional history | `src/verity/ui/history.py` | Metadata-only SQLite store, strictly off by default |
| Inference engine | `src/verity/inference/` | Validation, routing, lazy model loading, prediction, explanation, risk, formatting |
| Shared preprocessing | `src/verity/preprocessing/text.py` | Single `normalize_text(text, language)` used across training, evaluation, and inference |
| Explainability | `src/verity/explanation/` | Exact linear coefficient contributions (`linear.py`) and English regex rules (`rules.py`) |
| Offline English pipeline | `src/verity/data/`, `models/`, `evaluation/`, `experiments/` | Download, audit, TF-IDF baselines, metrics, validation experiments |
| Offline Amharic track | `src/verity/amharic/` | Zenodo download verification, dedup, template/similarity grouping, baselines |
| Config | `configs/languages.yaml`, `.streamlit/config.toml` | Language scope registry and local Streamlit theme/server config |
| Scripts | `scripts/*.py` | Reproducible CLI steps for downloading, auditing, training, exporting, reporting |
| Tests | `tests/*.py` | Unit and integration tests covering preprocessing, experiments, engine, and UI |

---

## 3. Technology Stack and Rationale

| Technology | Version | Why Selected |
|---|---|---|
| Python | 3.12 | Standard scientific ecosystem with broad typing and tooling support |
| scikit-learn | 1.10.0 | Fast, transparent TF-IDF vectorizers and linear SVM/logistic regression pipelines |
| numpy / pandas / scipy | 2.5.5 / 3.1.2 / 1.18.1 | Efficient tabular audits, sparse matrix handling, deterministic splits |
| joblib | 1.6.0 | Compact serialization and fast local loading of scikit-learn pipelines |
| PyYAML | 6.0.5 | Single source of truth for language scope (`configs/languages.yaml`) |
| Streamlit | 1.69.0 | Lightweight local Python frontend bound strictly to `127.0.0.1:8501` |
| SQLite (stdlib) | Built-in | Zero-dependency local store for optional metadata-only history |
| matplotlib / nbclient | 3.11.2 / 0.11.0 | Reproducible EDA notebook execution and static evaluation figures |

**Why linear models instead of deep transformers?**  
CPU-only hardware, small clean datasets (especially Amharic with 1,069 training rows), fast inference latency, zero external GPU/API requirements, and exact word-level interpretability (`intercept + sum(x_i * w_i)`). The Day 4 Amharic baseline confirmed strong template/length shortcuts and mixed labels, so fine-tuning a 100M–280M transformer on that file was not justified.

---

## 4. Dataset Sources, Licenses, and Verification

Full hashes, manifests, and rejected candidate logs are maintained in [`docs/dataset_registry.md`](dataset_registry.md).

### 4.1 English: Scam Shield 2.0.0 (`scam_shield_sms`)

- **Source:** Hugging Face `rasheq/scam-shield-sms`, pinned revision `596ea9aab799041e8629e77b22e43909c008bc36`
- **License:** CC BY 4.0 (underlying corpora retain original terms: IMC 2025, Mishra & Soni, NCSU, Nazario, Enron-Spam)
- **Download script:** `scripts/download_datasets.py` (plain HTTPS + SHA-256 verification)
- **Local path:** `data/raw/scam_shield_sms/` (git-ignored)

| Split | Rows | Safe | Spam | Scam | Real | Translated | Written (AI) |
|---|---|---|---|---|---|---|---|
| Train | 44,130 | 18,343 | 4,247 | 21,540 | 17,003 | 5,228 | 21,899 |
| Validation | 2,126 | 738 | 241 | 1,147 | 2,126 | 0 | 0 |
| Test (frozen) | 2,126 | 740 | 240 | 1,146 | 2,126 | 0 | 0 |

**Key findings from EDA (`reports/eda_summary.md`):**
- 61.5% of the full training split is AI-written (49.6%) or translated (11.8%), while validation and test are 100% real messages.
- Zero exact or normalized duplicates cross split boundaries. Near-duplicate screening (char 4–5 gram cosine ≥ 0.90) flagged 33 of 2,126 test rows (1.55%); manual inspection of the closest 10 found 1 likely duplicate, 8 shared templates/email threads, and 1 unrelated bulk-format pair.
- Test split channels: 1,558 SMS, 568 email, 0 chat.
- Dataset authors masked URLs, phones, emails, and long digits with tokens such as `<URL>`, `<PHONE_NUMBER>`, `<EMAIL_ADDRESS>`, and `<NUMBER>`.

### 4.2 Amharic (Experimental): Ethiopian Fintech Dataset (`amharic_zenodo`)

- **Source:** Zenodo record `15300349`, DOI `10.5281/zenodo.15300349` (Murad Tadesse, Addis Ababa University, v1.0, 2025-04-29)
- **License:** CC BY 4.0
- **Download script:** `scripts/download_amharic.py` (pinned SHA-256 and MD5 checks; refuses to overwrite mismatching files)
- **Local paths:** `data/raw/amharic_zenodo/` and `data/processed/amharic_zenodo/` (git-ignored)

| Stage | Rows | Ham | Spam | Notes |
|---|---|---|---|---|
| Raw CSV | 2,540 | 1,270 | 1,270 | UTF-8, 0 empty, 0 label conflicts |
| Deduplicated | 1,533 | 773 | 760 | 1,007 exact duplicates removed (39.6%) |
| Train split | 1,069 | 539 | 530 | 702 related-message groups |
| Validation split | 233 | 117 | 116 | 143 related-message groups |
| Test split (frozen) | 231 | 117 | 114 | 151 related-message groups |

**Data-quality limits:**
- Collection dates, methodology, annotator process, and consent details are undocumented.
- Heavy duplication and templating (342/773 ham rows contain slash gender variants such as `አደርክ/ሽ`; 414 URL mentions across 279 domains with synthetic-looking endings).
- Strong shortcuts: ham median length is 31 chars vs spam median 115 chars; URLs appear in 52.5% of spam vs 1.0% of ham.
- Mixed label scope: `spam` mixes phishing, promotions, institutional announcements, and anti-scam warnings; `ham` includes real service/receipt messages. Maximum cross-label cosine similarity is 0.408.

---

## 5. Data-Processing and Training Pipeline

All preprocessing decisions are logged in [`docs/preprocessing_decisions.md`](preprocessing_decisions.md).

```mermaid
flowchart LR
    Raw["Raw Downloaded CSV<br/>(SHA-256 verified)"]
    Norm["Shared normalize_text()<br/>NFKC, strip zero-width,<br/>lowercase EN only, collapse spaces"]
    Audit["Deduplication &<br/>Leakage Audit"]
    Split["Leakage-Safe Splits<br/>EN: author splits kept<br/>AM: group-stratified 70/15/15"]
    Vec["TF-IDF Vectorizer (train only)<br/>word 1-2 (30k) + char_wb 3-5 (150k)<br/>min_df=2, sublinear_tf=True"]
    Clf["LinearSVC Fit<br/>(validation-only selection)"]
    Save["Saved Joblib Pipeline<br/>models/final/ & models/amharic/"]

    Raw --> Norm --> Audit --> Split --> Vec --> Clf --> Save
```

### Shared Normalization (`src/verity/preprocessing/text.py`)

Both training and inference call `normalize_text(text, language)`:
1. Convert `None` to empty string.
2. Apply Unicode `NFKC` normalization.
3. Replace zero-width characters (`\u200b`, `\u200c`, `\u200d`, `\u2060`, `\ufeff`) with spaces.
4. Lowercase **English only** (Ethiopic script has no case; Amharic preserves original characters).
5. Collapse repeated whitespace and strip edges.
6. Preserve mask tokens (lowercased to `<url>`, `<phone_number>`, etc.) and do **not** remove stopwords.

### Feature Extraction

Every final model uses the same two-block `FeatureUnion` fit **only on the training split**:
- **Word n-grams:** `TfidfVectorizer(ngram_range=(1, 2), max_features=30000, min_df=2, sublinear_tf=True)`
- **Character n-grams:** `TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=150000, min_df=2, sublinear_tf=True)`
- Output dtype: `float32`, L2-normalized.

---

## 6. Model Training, Selection, and Experimental Results

All English Day 3 selection and final fitting used **validation only**; the official English test split remains frozen after Day 2 baseline evaluation. English and Amharic metrics are **never** combined.

### 6.1 English Day 2 Baselines (Historical Official Test Split, n = 2,126 real rows)

Full details: [`reports/baseline_report.md`](../reports/baseline_report.md). Trained on all 44,130 train rows.

| Task | Selected Model | Accuracy | Macro F1 | Scam P | Scam R | Scam F1 |
|---|---|---|---|---|---|---|
| Three-class | `LinearSVC(C=1.0)` | 0.9407 | 0.9211 | 0.9481 | 0.9564 | 0.9522 |
| Binary | `LinearSVC(C=0.25)` | 0.9421 | 0.9418 | 0.9491 | 0.9433 | 0.9462 |

- 3-class test per-class F1: `safe` 0.9459 (740), `spam` 0.8653 (240), `scam` 0.9522 (1,146). Errors: 126 of 2,126 (5.9%).
- Training-origin ablation (`LogisticRegression`, alpha=1.0) on real test split: `all_train` (44,130 rows) macro F1 **0.9073**, `real_only` (17,003 rows) **0.9210**, `written_or_translated` (27,127 rows) **0.5794**.

### 6.2 English Day 3 Validation Experiments and Final Models (Validation Only, n = 2,126)

Full tables: [`docs/experiments_day3.md`](experiments_day3.md). Error analysis: [`reports/day3/validation_error_analysis.md`](../reports/day3/validation_error_analysis.md).

24 feature/class-weight runs (word+char vs word-only vs char-only vs `min_df=1` vs larger caps vs wider n-grams) confirmed that the baseline word 1–2 + char 3–5 combination outperformed word-only (3-class macro F1 0.9020) and char-only (0.9129), while larger feature caps and wider n-grams added compute time without validation gains. Training-origin experiments confirmed that `real_only` (17,003 rows) outperformed `all_train` on validation for both views (+0.0115 macro F1 3-class; +0.0112 binary).

| Model Key | View | Config | Train Rows | Val Acc | Val Macro F1 | Scam P | Scam R | Scam F1 |
|---|---|---|---|---|---|---|---|---|
| `en_three_class` | Primary (3-class) | `LinearSVC(C=1.0, class_weight="balanced")`, real-only | 17,003 | 0.9506 | 0.9365 | 0.9529 | 0.9695 | 0.9611 |
| `en_binary` | Simplified (binary) | `LinearSVC(C=0.25)`, real-only | 17,003 | 0.9581 | 0.9578 | 0.9576 | 0.9651 | 0.9614 |

- Final 3-class validation per-class: `safe` P 0.9549 / R 0.9472 / F1 0.9510 (738); `spam` P 0.9251 / R 0.8714 / F1 0.8974 (241); `scam` P 0.9529 / R 0.9695 / F1 0.9611 (1,147).
- Final 3-class confusion matrix (`safe`, `spam`, `scam`): `[[699, 4, 35], [11, 210, 20], [22, 13, 1112]]`.
- Final binary confusion matrix (`not_scam`, `scam`): `[[930, 49], [40, 1107]]`.
- Saved artifacts: `models/final/final_3class.joblib` (actual class order on disk: `['safe', 'scam', 'spam']`) and `models/final/final_binary.joblib`.
- **Important:** The final Day 3 models have **not** been evaluated on the frozen English test split.

### 6.3 Amharic Day 4 Experimental Baseline (Dataset-Internal Only)

Full tables: [`docs/experiments_day4.md`](experiments_day4.md). Strategy: [`docs/amharic_strategy.md`](amharic_strategy.md).  
Validation n = 233, test n = 231. **Do not cite these scores as real-world Amharic scam detection.**

| System | Val Acc | Val Macro F1 | Test Acc | Test Macro F1 |
|---|---|---|---|---|
| Majority (`ham`) | 0.5021 | 0.3343 | 0.5065 | 0.3362 |
| Length only (`>= 66` chars) | 0.9270 | 0.9270 | 0.9048 | 0.9047 |
| URL presence only | 0.7468 | 0.7288 | 0.7100 | 0.6824 |
| `LinearSVC(C=1.0)`, unweighted | 0.9871 | 0.9871 | 0.9610 | 0.9610 |

- URL ablation (test macro F1): full text 0.9610, `<url>` masked 0.9610, links removed 0.9394.
- Test errors (9 of 231): 6 `ham` → `spam` (taxi arrival notices, 403 errors, school receipt, blood-donation appeal) and 3 `spam` → `ham` (casual photo-comment templates labeled spam).
- Saved artifact: `models/amharic/final_amharic.joblib` (rebuilt once with approved Day 4 train-only settings via `scripts/save_amharic_inference_model.py`, verified against stored validation metrics; manifest in `models/amharic/model_manifest.json`).

---

## 7. English vs. Amharic Model Differences

| Aspect | English Three-Class | English Binary | Amharic Binary (Experimental) |
|---|---|---|---|
| Model key | `en_three_class` | `en_binary` | `am_experimental` |
| Role | Primary | Simplified | Experimental only |
| Output labels | `safe`, `spam`, `scam` | `not_scam`, `scam` | `ham`, `spam` |
| Dataset | Scam Shield (real-only train, 17,003 rows) | Scam Shield (real-only train, 17,003 rows) | Zenodo fintech (1,069 train rows) |
| Classifier | `LinearSVC(C=1.0, class_weight="balanced")` | `LinearSVC(C=0.25)` | `LinearSVC(C=1.0)` |
| Lowercasing | Yes | Yes | No (Ethiopic has no case) |
| Rule indicators | 8 deterministic regex rules | 8 deterministic regex rules | None in current version |
| Default risk behavior | `low` / `medium` / `high` (or `needs_review`) | `low` / `high` (or `needs_review`) | Always `needs_review` + warning |
| Production readiness | Primary prototype model | Simplified prototype model | **Not production-ready** |

---

## 8. Inference Pipeline, Language Detection, Risk, and Explainability

Full API contract: [`docs/inference_contract.md`](inference_contract.md).

```mermaid
flowchart TD
    In["Input: text, language, mode"]
    Val["validate_raw_input()<br/>type, UTF-8, control chars,<br/>non-empty, <= 10,000 chars"]
    Lang["resolve_language()<br/>explicit en/am or auto script check"]
    Norm["normalize_message()<br/>calls normalize_text(text, language)"]
    Route["resolve_route()<br/>(language, mode) -> model_key"]
    Pred["predict_label()<br/>pipeline.predict([normalized])[0]<br/>label matched by name, not index"]
    Ev["build_model_evidence()<br/>top word contributions (+ / -)"]
    Ind["collect_indicators()<br/>EN regex rules / AM empty + note"]
    Risk["assess_risk()<br/>descriptive category, probability_based=False"]
    Out["JSON-serializable Result Dict"]

    In --> Val --> Lang --> Norm --> Route --> Pred
    Pred --> Ev --> Risk
    Norm --> Ind --> Risk
    Risk --> Out
```

### Language Detection (`src/verity/inference/language.py`)

When `language="auto"`, Verity uses a deterministic script heuristic (not a trained language detector):
- Count Ethiopic characters (`U+1200–U+137F`) and ASCII Latin letters (`A–Z`, `a–z`).
- Route to `am` if `ethiopic > 0` and `ethiopic >= max(1.0, 0.10 * latin)`.
- Otherwise route to `en`.
- Reject `om` (Afaan Oromo) with `UnsupportedLanguageError`.

### Risk Assessment (`src/verity/inference/risk.py`)

Risk categories are descriptive labels, **never calibrated probabilities** (`risk.probability_based = False`):

| Route | Predicted Label | Rule Categories | Risk Category | Review Flag |
|---|---|---|---|---|
| English 3-class | `scam` | Any | `high` | `false` |
| English 3-class | `spam` | Any | `medium` | `false` |
| English 3-class | `safe` | 0–1 | `low` | `false` |
| English 3-class | `safe` | ≥ 2 | `needs_review` | `true` |
| English binary | `scam` | Any | `high` | `false` |
| English binary | `not_scam` | 0–1 | `low` | `false` |
| English binary | `not_scam` | ≥ 2 | `needs_review` | `true` |
| Amharic experimental | `ham` or `spam` | N/A | `needs_review` | `true` (always) |

### Explainability (`src/verity/explanation/`)

Two distinct, strictly separated evidence sources:
1. **Word-level model evidence (`linear.py`):** Exact linear decomposition `intercept + sum(feature_value * weight)` for the predicted class. Only readable word n-grams are surfaced (`toward_prediction` and `against_prediction`). Raw SVM margins and probability-like numbers are omitted.
2. **Rule-based suspicious indicators (`rules.py`):** 8 deterministic English regex rules across 5 categories (`link`, `contact`, `urgency`, `finance`, `credentials`, `impersonation` — 6 category labels). Rules do not alter the model prediction, though matching ≥ 2 categories triggers `needs_review` when the English model predicts low risk.

---

## 9. Application Architecture and Privacy Design

The completed Streamlit interface (`app.py`, `src/verity/ui/`) is a single-page website with:
- **Stille-inspired visual system:** warm ivory background (`#F8F7F2`) with a subtle 32px square-grid paper pattern, white cards (`#FFFFFF`), delicate borders (`#E8E5DC`), serif display headings, clean sans-serif body text, and muted sage/forest-green accents (`#738675` / `#455C49`).
- **Single-row responsive header:** Verity logo mark and wordmark on the left, horizontal anchor links (`Home`, `How It Works`, `About`, `Privacy`) on the right on desktop; collapsible `<details>` navigation drawer on mobile screens (`<= 720px`). No JavaScript hacks or external fonts/CDNs.
- **Website sections:** Hero (`#home`), Detection Workspace, Results (shown dynamically after inference), How It Works (`#how-it-works`), About Verity (`#about`), Privacy and Limitations (`#privacy`), and minimalist status footer.
- **Privacy guarantees:**
  - All inference runs locally on the user's machine; no external message-processing API is called.
  - Draft messages stay only in browser session memory until cleared or closed.
  - Streamlit usage statistics are disabled in `.streamlit/config.toml`.
  - Server binds to loopback only (`127.0.0.1:8501`).
  - Optional metadata-only SQLite history (`data/ui_history/verity_history.sqlite3`) is **off by default** and never stores message text or evidence words.
- **Security:** All engine-derived and user-derived text injected into HTML templates is escaped with `html.escape(..., quote=True)`.

---

## 10. Installation and Running Locally

Requires **Python 3.12**.

```powershell
# 1. Install dependencies
python -m pip install -r requirements.txt

# 2. (Fresh clone only) Download datasets and rebuild git-ignored models
python scripts/download_datasets.py
python scripts/select_and_save_final.py
python scripts/download_amharic.py
python scripts/run_amharic_dataset.py
python scripts/save_amharic_inference_model.py

# 3. Run safe unit & UI tests (does not load frozen English or Amharic test splits)
python -m unittest tests.test_preprocessing tests.test_day3 tests.test_day5 tests.test_day6 -v

# 4. Launch the Streamlit application
python -m streamlit run app.py
```

Open **`http://127.0.0.1:8501`**.

---

## 11. Limitations

1. **No final test evaluation for Day 3 English models.** The final real-only models were selected on validation (n = 2,126); the official English test split remains frozen.
2. **Bag-of-n-grams linear models.** They rely on lexical and character patterns and cannot reason about broader intent or novel phrasing.
3. **Training/inference masking gap.** Scam Shield masks many links/emails/numbers as `<url>` or `<email_address>`, while runtime inference preserves real URLs and emails.
4. **Legitimate service messages with links** can trigger false positives, and phishing emails with unrelated appended text can evade detection.
5. **No probability calibration** and no fine-grained scam subcategory classifier (e.g., phishing vs investment vs fake job).
6. **Experimental Amharic support only.** Small, templated dataset with strong shortcuts and mixed labels; no Amharic rule-based indicators.
7. **Heuristic language detection.** `auto` checks Ethiopic-vs-Latin script counts only; mixed-language or short ambiguous messages can be misrouted.

---

## 12. Future Improvements

1. Collect a real, consented, native-speaker-annotated Amharic dataset (separating legitimate bank/telecom notices from scams and promotions) following [`docs/amharic_strategy.md`](amharic_strategy.md).
2. Add Amharic rule-based indicators covering local fintech brands, urgent Ethiopic phrases, and suspicious links/APK downloads.
3. Evaluate probability calibration (e.g., Platt scaling or isotonic regression fitted strictly on validation) before displaying any numeric confidence.
4. Perform one controlled, pre-registered final evaluation of the Day 3 English models on the frozen test set if approved for publication/defense.
5. Expand scam-subcategory classification once labeled subcategory counts are sufficient.
6. Test compact multilingual transformers (e.g., `Davlan/afro-xlmr-mini` or `rasyosef/bert-small-amharic`) only after trustworthy real Amharic data is collected.
