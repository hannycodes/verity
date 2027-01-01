# Self-collected Amharic check set: saved model result

This is a separate check only. The collected rows are not used for training.
The test split and the training data were not loaded or changed.

- Model: saved Amharic Naive Bayes (am_naive_bayes), loaded from `models/amharic/amharic_naive_bayes.joblib`.
- Text was normalized with the same Amharic cleanup as the app (`normalize_message`).
- Links, names, phone numbers, and codes were already replaced with placeholders in the sheet.
- Mapping for this check: collected safe -> ham (Not spam); collected spam and scam -> spam.
- Rows scored: 114 unique messages.
- Rows with a confirmed label (safe/spam/scam): 111.
- Rows with label `check` (unconfirmed): 3. These are scored but not counted.

## Result

**98 of 111 labels match (88.3%).**

| Collected label -> model label | Messages | Correct |
|---|---:|---:|
| safe -> ham (Not spam) | 11 | 0 |
| spam/scam -> spam | 100 | 98 |

### Counts (rows = collected label, columns = model label)

| Collected -> model | ham | spam |
|---|---:|---:|
| safe -> ham | 0 | 11 |
| spam/scam -> spam | 2 | 98 |

## Limits

- The set is small and mostly ads (spam). It has few clear scams and few safe service messages.
- The Amharic model was trained on the public Zenodo file, which is template-heavy and has only 38 ham training rows after cleanup.
- The labels in the sheet are proposed labels. They are not confirmed by a native speaker yet.
- This result does not show real-world Amharic scam detection. The experimental warning stays on.
