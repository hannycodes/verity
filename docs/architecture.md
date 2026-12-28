# Verity Architecture

Scope: the unified prediction engine (`src/verity/inference/`) for saved English and experimental Amharic models, plus the single-page local Streamlit interface (`app.py`, `src/verity/ui/`). The engine turns message text into a checked, explained, and safely worded result. The interface calls the engine and never trains models or loads test data. For the consolidated defense-ready system overview with Mermaid diagrams, see [`docs/final_report.md`](final_report.md).

## Principles

1. **Simple modules.** Plain Python, scikit-learn, and joblib. No web framework, agent framework, or extra dependency.
2. **Separated responsibilities.** Model loading, input validation, language selection, prediction, rule indicators, explainability, risk wording, and result formatting live in separate files.
3. **Saved models only.** The engine never fits or changes a model. It never loads training or test splits.
4. **Shared preprocessing.** Every prediction calls `normalize_text(text, language)` before the saved pipeline. The pipeline contains only TF-IDF features and the classifier.
5. **Evidence, not proof.** Word-level model evidence and rule-based indicators are separate fields. Linear SVM decision scores are never shown as probabilities or confidence percentages.
6. **Experimental Amharic stays separate.** Amharic has its own model, its own binary labels, mandatory warnings, and always recommends human review. Its results and metrics are never mixed with English.
7. **Honest ambiguity.** Risk categories are descriptive labels, not calibrated probabilities. Ambiguous cases ask for human review.

## File structure

```
src/verity/inference/
  __init__.py        # public exports: VerityEngine, predict_message, errors, MAX_INPUT_CHARS
  engine.py          # orchestration: validate -> language -> normalize -> route -> predict -> explain -> format
  errors.py          # InferenceError and subclasses (input, language, mode, model errors)
  models.py          # model registry, lazy loading, validation of saved pipelines, class-name checks
  preprocessing.py   # input validation, length limit, Unicode checks, shared normalize_text call
  language.py        # language selection ('auto' script heuristic, 'en', 'am') and mode routing
  predictor.py       # run pipeline.predict on already-normalized text and validate the label
  indicators.py      # English rule-based indicators wrapper; Amharic returns empty list + note
  explain.py         # word-level model evidence wrapper around Day 3 linear explainer
  risk.py            # risk categories, recommended actions, warnings, limitations
  formatter.py       # build the final JSON-serializable result dictionary and summary text
```

Related existing code:
- `src/verity/preprocessing/text.py` — shared `normalize_text(text, language)`.
- `src/verity/explanation/linear.py` — exact linear contribution explanation (Day 3).
- `src/verity/explanation/rules.py` — deterministic English indicators (Day 3).
- `src/verity/amharic/` — Day 4 data and baseline code (not imported by the engine).

## Request flow

```
text, language, mode
        |
        v
[preprocessing.validate_raw_input]  type, Unicode, control chars, empty, <= 10,000 chars
        |
        v
[language.resolve_language]         'en', 'am', or script heuristic for 'auto'
        |
        v
[preprocessing.normalize_message]   normalize_text(text, language)
        |
        v
[language.resolve_route]            (language, mode) -> model key
        |
        v
[models.ModelStore.get]             lazy load + validate saved pipeline (cached)
        |
        v
[predictor.predict_label]           predict one label from normalized text only
        |
        +--> [explain.build_model_evidence]  word-level linear evidence
        +--> [indicators.collect_indicators] English rule checks (or note for Amharic)
        |
        v
[formatter.build_result]            risk category + action + summary + warnings + limits
```

`engine.VerityEngine` owns a `ModelStore` and exposes one method: `predict(text, language="auto", mode="primary")`. The full input/output contract is in `docs/inference_contract.md`.

## Saved models

| Key | Language | Mode | File (git-ignored) | Labels (actual class order on disk) | Role |
|---|---|---|---|---|---|
| `en_three_class` | English | `three_class` | `models/final/final_3class.joblib` | `safe`, `scam`, `spam` | Primary English model |
| `en_binary` | English | `binary` | `models/final/final_binary.joblib` | `not_scam`, `scam` | Simplified English result |
| `am_experimental` | Amharic | `experimental_binary` | `models/amharic/final_amharic.joblib` | `ham`, `spam` | Experimental Amharic model |

**Class ordering.** The saved English three-class pipeline stores classes as `['safe', 'scam', 'spam']`, which is not the report order `['safe', 'spam', 'scam']`. Model loading checks the **set** and number of class names, and prediction always uses the label string returned by the pipeline. No code assumes a position.

**Artifact provenance.**
- English models: saved by Day 3 (`scripts/select_and_save_final.py`); not modified on Day 5.
- Amharic model: Day 4 selected and evaluated this model in memory but did not save a joblib file. Day 5 created `models/amharic/final_amharic.joblib` once with the exact approved Day 4 settings by running `scripts/save_amharic_inference_model.py` (fit on the train split only; checked against the stored Day 4 validation metrics; frozen test split not used). If the git-ignored `models/` folder is rebuilt from a fresh clone, run that script again after the Day 4 data and results exist.

## Preprocessing boundary

The saved pipelines do **not** contain text normalization. The engine always does:
1. Validate raw input (`validate_raw_input`).
2. Normalize with the shared `normalize_text(text, language)`.
3. Pass only the normalized string to `predict_label`.

`predict_label` refuses empty input and never normalizes itself. Explainability receives the same normalized text (it calls the shared normalizer again, which is idempotent). Tests patch the prediction call to confirm the model receives normalized text, not raw text.

URLs and email addresses are preserved. English is lowercased and whitespace is collapsed; Amharic keeps its form. No masking of links is added at inference time, so the model sees real URLs. This differs from part of the English training data, where the dataset authors replaced links, emails, and numbers with mask tokens such as `<url>`; it is a known limitation. Amharic messages are not URL-masked at inference either, though the Day 4 diagnostics tested URL masking as an ablation only.

## Evidence and indicators

- **Model evidence** (`explain.py`): from `explain_prediction`; keeps only word-level features (`toward_prediction`, `against_prediction`) with their linear contribution and an explanatory note. Raw class decision scores and margins are dropped from the output. Contributions are linear decomposition values, not probabilities.
- **Rule indicators** (`indicators.py`): from the Day 3 English rules (`detect_indicators`), with rule id, category, description, and matched strings. Amharic returns an empty list and a note that rules are English-only in this version.
- **Explanation summary** (`formatter.py`): plain-language text that says what the model predicted, which words supported or opposed it, and what the rules found. It states that rules are separate and not proof of fraud. Amharic summaries always include the experimental warning.

## Risk and review logic

Risk categories are descriptive labels: `high`, `medium`, `low`, `needs_review`. Every result has `risk.probability_based = False`, and no probability or confidence field exists.

| Language / mode | Predicted label | Risk category |
|---|---|---|
| English three-class | `scam` | `high` |
| English three-class | `spam` | `medium` |
| English three-class | `safe` | `low` (becomes `needs_review` if rule checks find >= 2 categories) |
| English binary | `scam` | `high` |
| English binary | `not_scam` | `low` (becomes `needs_review` if rule checks find >= 2 categories) |
| Amharic experimental | `ham` or `spam` | `needs_review` always |

`needs_review` sets `review_recommended = True` and adds a warning. Each category has plain recommended steps in `risk.recommended_action`. High-risk steps say not to click links, pay, or share secrets, and to verify through an official channel. Amharic steps say not to rely on the model result and to review the message themselves. The wording avoids saying that a message is proven fraud.

## Errors and failure behavior

All errors inherit from `InferenceError`:
- `InvalidInputError` — not text, malformed Unicode, control characters, empty/whitespace-only, too long.
- `UnsupportedLanguageError` — language not in scope (`om` is rejected with a clear message).
- `UnsupportedModeError` — unknown mode, or `three_class` requested for Amharic.
- `ModelNotFoundError` — saved model file missing.
- `ModelLoadError` — file cannot be loaded, is not a pipeline, has missing steps, or has wrong class labels.
- `InferenceError` — prediction/explanation failure or an unexpected model label.

Models load lazily on first use of that route and are cached in `ModelStore`. A broken model does not break routes that do not use it.

## Deliberate non-goals (Day 5 engine)

- No probability calibration and no numeric confidence output.
- No transformer, no retraining, no new model selection.
- No loading of the frozen English or Amharic test sets.
- No logging or storage of submitted messages.

## Streamlit Frontend

The UI is a thin single-page layer over `VerityEngine`. It uses only the engine's public `predict()` output; no ML logic lives in UI modules.

```
app.py                  # Streamlit entry: header, hero, workspace, result, sections, callbacks
.streamlit/config.toml  # Light theme, 127.0.0.1 binding, usage stats off
src/verity/ui/
  presentation.py       # pure helpers: input status, sample messages, escaped HTML sections
  theme.py              # local-only CSS (warm ivory default, optional dark theme, 32px grid, sage accents, responsive nav)
  history.py            # opt-in SQLite history store (metadata only, never message text)
tests/test_day6.py      # AppTest interface tests, history tests, presentation tests (no test sets)
```

Interface flow:
1. Single-row responsive header places the Verity logo/wordmark on the left, anchor navigation links (`Home`, `How It Works`, `About`, `Privacy`) centered in the middle, and a moon / sun theme icon button on the right (collapsible `<details>` menu on mobile `<= 720px`). The light theme is the default; the theme choice lasts for the browser session only.
2. Hero (`#home`) and detection workspace sit at the top of the page. Language (`auto`, `en`, `am`) and model view (English three-class or binary; Amharic fixed experimental binary) adjust dynamically.
3. The UI validates the text box immediately (empty, hidden-only, control characters, malformed Unicode, 10,000-character limit) and disables Analyze until ready. The engine remains the final validator.
4. On Analyze, the UI calls `VerityEngine.predict()`. Engine errors are caught and shown as plain messages without crashing. Predictions are never hardcoded.
5. Results render classification, risk level, resolved language, mode/category status, warnings, explanation summary, suspicious indicators and word-level model evidence side by side, suggested next steps, and limitations. All HTML values are escaped. No probability, confidence percentage, or raw score is shown.
6. Amharic results keep the experimental warning banner, `needs_review` status, and no Amharic rule indicators.
7. Informational anchor sections (`#how-it-works`, `#about`, `#privacy`) explain the actual six-step pipeline, model differences, supported languages, privacy design, and limitations.

Privacy:
- No network calls or external assets in the app; drafts stay in session state for the open browser tab only.
- Optional metadata-only history toggle (collapsed under the Privacy and limits section) is **off by default**. Only when enabled does the app create `data/ui_history/verity_history.sqlite3` (git-ignored) and insert timestamp, language, mode, label, label display, risk category, risk display, review flag, and model key. Message text and evidence words are never stored.

Environment overrides (used by tests): `VERITY_MODELS_DIR` changes the model directory for the engine; `VERITY_HISTORY_DB` changes the history SQLite path. Neither is required for normal use.
