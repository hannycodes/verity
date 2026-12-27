# Inference Contract (v1)

This document is the agreement between the prediction engine (`src/verity/inference/`) and any caller (tests, scripts, or the Streamlit interface in `app.py`).

## Entry points

```python
from verity.inference import VerityEngine

engine = VerityEngine()  # default: saved models under models/
result = engine.predict(text, language="auto", mode="primary")

# Convenience wrapper (pass an engine to reuse loaded models):
from verity.inference import predict_message
result = predict_message(text, language="en", mode="binary")
```

`VerityEngine(models_dir=None, model_paths=None)`:
- `models_dir`: optional folder that contains the same relative model paths as `models/`.
- `model_paths`: optional overrides like `{"en_binary": Path("...")}` for tests or custom deployment. Unknown keys raise `InferenceError`.
- Models load lazily and are cached per engine instance.

## Input parameters

### `text` (required)

- Must be a `str`. `None`, numbers, bytes, and lists raise `InvalidInputError`.
- Must be valid Unicode (UTF-8 encodable; lone surrogates are rejected).
- Must not contain C0 control characters other than tab, newline, and carriage return (for example `\x00` is rejected).
- Must not be empty or whitespace-only after stripping. Zero-width-only text is rejected after normalization.
- Length limit: **10,000 characters** raw and after normalization. Longer input raises `InvalidInputError`.
- URLs and email addresses are preserved. No masking or deletion is applied at inference.

### `language`

| Value | Meaning |
|---|---|
| `"auto"` (default) | Script heuristic: `am` when Ethiopic characters exist and are at least max(1, 10% of Latin letters); otherwise `en`. Not a trained detector. |
| `"en"` | English; routes to English models. |
| `"am"` | Amharic; routes to the experimental Amharic model. |

Case and surrounding spaces are ignored (`"EN"` works). Other values raise `UnsupportedLanguageError`. `"om"` (Afaan Oromo) is rejected as out of scope.

### `mode`

| Language | `mode` | Result `mode` | Model key |
|---|---|---|---|
| `en` | `"primary"` (default) | `three_class` | `en_three_class` |
| `en` | `"three_class"` | `three_class` | `en_three_class` |
| `en` | `"binary"` | `binary` | `en_binary` |
| `am` | `"primary"` (default) | `experimental_binary` | `am_experimental` |
| `am` | `"binary"` | `experimental_binary` | `am_experimental` |
| `am` | `"three_class"` | error: `UnsupportedModeError` | - |

Unknown mode values raise `UnsupportedModeError`. The English three-class model is the primary English mode; the English binary model gives a separate simplified result. The Amharic model is binary ham/spam only.

## Preprocessing contract

For every prediction, in order:

1. `validate_raw_input(text)` — type, Unicode health, control characters, non-empty, raw length <= 10,000.
2. `resolve_language(text, language)` — choose `en` or `am`.
3. `normalize_message(text, language)`:
   - calls shared `normalize_text(text, language)`: Unicode NFKC, zero-width characters replaced by spaces, lowercase for `en` only, whitespace collapsed, stripped;
   - rejects empty normalized text and normalized length > 10,000.
4. `resolve_route(language, mode)` — choose result mode and model key.
5. The saved pipeline receives **only the normalized string**. The predictor rejects empty input and never normalizes.

Consequences:
- The model never receives raw text.
- Raw and pre-normalized input give the same prediction.
- Amharic is not lowercased; English is lowercased including Latin parts of URLs.
- No stopword removal and no link masking are done by the engine.

## Output schema

`predict()` returns a JSON-serializable `dict`. Top-level keys are fixed for contract v1:

| Field | Type | Meaning |
|---|---|---|
| `language` | `"en"` or `"am"` | Resolved language. |
| `language_name` | string | `"English"` or `"Amharic"`. |
| `mode` | string | `"three_class"`, `"binary"`, or `"experimental_binary"`. |
| `experimental` | bool | `true` only for the Amharic experimental route. |
| `model` | object | `key`, `display_name`, `role` (`primary` / `simplified` / `experimental`), `file` (relative path), `experimental`. |
| `classification` | object | `label` (model label string) and `display` (human label, e.g. `Scam`, `Ham (not spam)`). |
| `risk` | object | `category`, `display`, `description`, `review_recommended` (bool), `probability_based` (always `false`). |
| `explanation` | object | `summary` (plain text), `model_evidence`, `indicators`, `indicators_note`. |
| `recommended_action` | object | `title` and `steps` (list of strings). |
| `warnings` | list of strings | Experimental or conflict warnings. Empty for normal English results. |
| `limitations` | list of strings | Scope limits for the language. |

### `explanation.model_evidence`

```json
{
  "note": "Word-level evidence from the linear model. ... These are linear contributions, not probabilities, and they do not prove fraud.",
  "toward_prediction": [{"word": "bank", "contribution": 0.297049}],
  "against_prediction": [{"word": "http", "contribution": -0.099773}]
}
```

- Only word-level features are included (no character fragments).
- `contribution` is the exact linear decomposition value for the predicted class. It is not a probability and is not comparable across messages as a confidence score.
- Raw class decision scores, margins, and probability-like values are not part of the output.

### `explanation.indicators`

List of English rule matches from Day 3:

```json
{
  "rule_id": "explicit_link",
  "category": "link",
  "description": "Contains a web link",
  "matches": ["http://secure-bank-check.example.com"]
}
```

`indicators_note` states that rules are simple pattern checks, are separate from the model evidence, and do not prove fraud. For Amharic, `indicators` is `[]` and the note says rules are English-only in this version.

### Risk categories

Risk categories are labels, not calibrated probabilities.

| `risk.category` | Meaning | `review_recommended` |
|---|---|---|
| `high` | English model predicts `scam`. | `false` |
| `medium` | English three-class model predicts `spam`. | `false` |
| `low` | English model predicts `safe` / `not_scam` and fewer than two rule categories matched. | `false` |
| `needs_review` | Amharic experimental route (any label), or English model predicts low risk but rule checks match two or more categories. | `true` |

For Amharic, the classification label still distinguishes `ham` and `spam`, but the risk category is always `needs_review` because the model is not validated. `warnings` always includes the experimental warning and the "do not mix with English" warning.

## Error classes

All inherit from `verity.inference.InferenceError`.

| Error | When |
|---|---|
| `InvalidInputError` | Non-string, malformed Unicode, control characters, empty/whitespace-only, too long, empty after normalization. |
| `UnsupportedLanguageError` | Language not `auto`, `en`, or `am`; includes a clear rejection for `om`. |
| `UnsupportedModeError` | Unknown mode, or `three_class` with Amharic. |
| `ModelNotFoundError` | Required model file does not exist. |
| `ModelLoadError` | Model file cannot be loaded, is not a pipeline, lacks `features`/`clf`, lacks linear coefficients, or has wrong class labels. |
| `InferenceError` | Other prediction or explanation failure, or unexpected return value from a model. |

Model validation happens at load time. Expected class **sets** are:
- `en_three_class`: `{"safe", "spam", "scam"}` (saved order is `safe`, `scam`, `spam`; names are used, not positions).
- `en_binary`: `{"not_scam", "scam"}`.
- `am_experimental`: `{"ham", "spam"}`.

## Example (English primary, abridged)

```json
{
  "language": "en",
  "language_name": "English",
  "mode": "three_class",
  "experimental": false,
  "model": {
    "key": "en_three_class",
    "display_name": "English three-class model (safe / spam / scam)",
    "role": "primary",
    "file": "final/final_3class.joblib",
    "experimental": false
  },
  "classification": {"label": "scam", "display": "Scam"},
  "risk": {
    "category": "high",
    "display": "High concern - possible scam",
    "description": "The model classified this message as Scam. This is a warning sign, not proof of fraud.",
    "review_recommended": false,
    "probability_based": false
  },
  "explanation": {
    "summary": "The English three-class model (safe / spam / scam) classified this message as Scam. ...",
    "model_evidence": {
      "note": "Word-level evidence from the linear model. ... These are linear contributions, not probabilities, and they do not prove fraud.",
      "toward_prediction": [{"word": "bank", "contribution": 0.297049}],
      "against_prediction": [{"word": "http", "contribution": -0.099773}]
    },
    "indicators": [
      {"rule_id": "explicit_link", "category": "link", "description": "Contains a web link", "matches": ["http://secure-bank-check.example.com"]}
    ],
    "indicators_note": "Rule-based indicators are simple pattern checks. They are separate from the model evidence and do not prove that a message is fraudulent."
  },
  "recommended_action": {"title": "Protect your money and personal details", "steps": ["..."]},
  "warnings": [],
  "limitations": ["..."]
}
```

Amharic results have `"experimental": true`, `"language": "am"`, `"mode": "experimental_binary"`, a ham/spam classification, `"risk.category": "needs_review"`, and non-empty experimental warnings.

## Stability rules

- Any change to top-level fields, risk categories, routing, or error classes needs a matching update to this document and to `tests/test_day5.py`.
- Never add probability, confidence percentage, or raw decision-score fields to the result without a separate approved calibration step and documentation.
- Never mix English and Amharic models, labels, warnings, or metrics in one result.
