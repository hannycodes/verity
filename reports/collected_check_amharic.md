# Self-collected Amharic check set: saved model result

This is a separate check only. The collected rows are not used for training.
The test split and the training data were not loaded or changed.

- Model: saved Amharic Naive Bayes (am_naive_bayes), loaded from `models/amharic/amharic_naive_bayes.joblib`.
- Text was normalized with the same Amharic cleanup as the app (`normalize_message`).
- Links, names, phone numbers, and codes were already replaced with placeholders in the sheet.
- Mapping for this check: collected safe -> safe; spam -> spam; scam -> scam.
- Rows scored: 114 unique messages.
- Rows with a confirmed label (safe/spam/scam): 111.
- Rows with label `check` (unconfirmed): 3. These are scored but not counted.

## Result

**28 of 111 labels match (25.2%).**

| Collected label -> model label | Messages | Correct |
|---|---:|---:|
| safe -> safe | 11 | 0 |
| spam -> spam | 99 | 28 |
| scam -> scam | 1 | 0 |

### Counts (rows = collected label, columns = model label)

| Collected -> model | safe | spam | scam |
|---|---:|---:|---:|
| safe | 0 | 1 | 10 |
| spam | 1 | 28 | 70 |
| scam | 0 | 1 | 0 |

## Limits

- The set is small and mostly ads (spam). It has few confirmed scams and few safe service messages.
- The Amharic model was trained on the public Zenodo file, which is template-heavy and has only 38 safe training rows after cleanup.
- The spam and scam labels in training come from keyword rules, so this check is not a test of human scam labels.
- The labels in the sheet are proposed labels. They are not confirmed by a native speaker yet.
