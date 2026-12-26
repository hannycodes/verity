# Preprocessing Decisions

This file records data and text preprocessing choices. Each choice must say why it was made and which stage applies.

## Day 1 decisions (data handling and EDA)

| ID | Decision | Reason |
|---|---|---|
| D1-01 | Keep the author splits (`train.csv`, `val.csv`, `test.csv`) unchanged. | The authors already removed duplicates and kept template twins in one split. Changing splits would break comparability and could add leakage. |
| D1-02 | Use the original `label`, `origin`, `source`, `channel`, and `family` columns as given. | They let us report results by message origin and source, not only overall. |
| D1-03 | Do not mask or rewrite the text during EDA. | EDA must describe the real data. Masking is already done by the dataset authors (`<URL>`, `<PHONE_NUMBER>`, `<EMAIL_ADDRESS>`, `<NUMBER>`). |
| D1-04 | Treat `origin` as a primary evaluation dimension: `real`, `translated`, `written`. | Train and test differ in origin. Scores on the real test split must be separated from any score that includes synthetic train rows. |
| D1-05 | Read CSV files with `keep_default_na=False`. | Text such as "NA" or "null" must stay text, not become a missing value. |
| D1-06 | Use plain HTTPS download with a pinned revision and SHA-256 verification. | Reproducibility without extra dependencies or accounts. |

## Day 2 decisions (implemented)

The shared function is `src/verity/preprocessing/text.py::normalize_text(text, language)`. Training, evaluation and future inference must call this function. It is covered by `tests/test_preprocessing.py`.

| ID | Decision | Reason |
|---|---|---|
| D2-01 | English normalization: Unicode NFKC, remove zero-width characters, lowercase, collapse whitespace, strip. | Reduces spelling variants and hidden characters. NFKC also works for Ethiopic text. |
| D2-02 | Keep mask tokens (`<URL>`, `<PHONE_NUMBER>`, etc.) and only lowercase them (`<url>`, ...). | EDA shows they are strong signals (for example `<url>` appears in 32% of test scam messages and 0.8% of safe messages). Removing them loses information. |
| D2-03 | Do not remove stopwords. | Scam language uses short words ("you", "your", "now"). Removing them can remove signals. |
| D2-04 | Features: TF-IDF word 1–2 grams (max 30,000) plus `char_wb` 3–5 grams (max 150,000), `min_df=2`, `sublinear_tf=True`. Fit on the training split only. | Character n-grams catch misspellings and obfuscation. Fitting on train only avoids leakage. |
| D2-05 | Model pipeline = one vectorizer + one classifier. The fit vectorizer is reused for validation, test and saved artifacts. | The same transformation runs in training and inference. Vectorizer fit time is paid once. |
| D2-05a | Inference must call `normalize_text(text, "en")` before the saved pipeline. | The saved pipeline holds only the vectorizer and classifier; it does not contain text normalization. Calling the shared function keeps inference identical to training. |
| D2-06 | 3-class view (`safe`, `spam`, `scam`) and binary view (`scam` vs `not_scam`; `safe` and `spam` are both `not_scam`). Report both and name them clearly. | A promotion is unwanted but is not fraud. Both questions matter. |
| D2-07 | Tune on the validation split only. Use the test split once for the final numbers. | Keeps the final evaluation honest. |
| D2-08 | Keep the author splits unchanged. Audit them with exact, normalized, and character n-gram near-duplicate checks. | The authors already removed duplicates and kept template twins together. A custom split is not needed. |
| D2-09 | Report the training-origin ablation (all train vs real-only vs written-or-translated-only), with a separate vectorizer fit per variant. | Validation and test are 100% real, so this is how we measure the effect of synthetic and translated training rows. |
| D2-10 | scikit-learn 1.10: Logistic Regression uses `alpha` (inverse regularization), not `C`. | The installed version deprecates `C`. Using `alpha` avoids warnings and future breakage. |
| D2-11 | Amharic: keep Ethiopic text as-is for now; do not apply lowercase or English stopword lists. | No Amharic model or Amharic training data exists yet. Rest of Amharic preprocessing is deferred until data is collected. **Superseded by D4-01 to D4-03 on Day 4.** |

## Day 4 decisions (Amharic experimental track, implemented)

The Amharic track is separate from the English pipeline. Day 4 code does not import the English data loaders and never loads the frozen English test split. Choices are covered by `tests/test_day4.py`.

| ID | Decision | Reason |
|---|---|---|
| D4-01 | Normalize Amharic with the shared `normalize_text(text, "am")`: Unicode NFKC, remove zero-width characters, collapse whitespace and strip. Do not lowercase; do not remove stopwords. | Keeps one shared normalizer for both languages. Ethiopic has no case; lowercasing is not useful. The TF-IDF vectorizer lowercases Latin parts later. |
| D4-02 | Keep the raw Zenodo file unchanged under `data/raw/amharic_zenodo/`. Write a separate cleaned dataset to `data/processed/amharic_zenodo/amharic_cleaned.csv`. | Raw data must stay reproducible and provable by hash. Cleaning removes duplicates and adds derived columns, so it needs its own file. |
| D4-03 | Remove duplicates after normalization, before any split. If one normalized text has two labels, drop that text and count it. | Duplicate rows (1,007 of 2,540) would leak across splits and inflate scores. No label conflicts were found. |
| D4-04 | Group related messages: same masked template key (emails -> `<email>`, links -> `<url>`, digits -> `<num>`) or `char_wb` 3-5 TF-IDF cosine similarity >= 0.65, joined transitively. Grouping uses text only, not labels. | Repeated templates and near-duplicates are common. At 0.65 no group has both labels, the largest group has 5 messages, and sampled pairs at 0.60-0.70 are still clear template variants. Sensitivity from 0.60 to 0.95 is reported. |
| D4-05 | Split whole groups into train/val/test at 70/15/15, stratified by group label, seed 42. | Related messages must not cross split boundaries. Fixed seed makes the split reproducible. |
| D4-06 | A URL is a link with a scheme or `www.`, or a bare domain with a common ending. Domains inside email addresses are not URLs. | Email addresses are not links; counting `gmail.com` as a link would make the URL shortcut baseline wrong. |
| D4-07 | Shortcut baselines: majority class; length-only with threshold chosen on train (66 characters); URL-presence-only; then TF-IDF + Linear SVM. | Heuristics must be measured before ML, so we can see if ML adds anything beyond obvious shortcuts. |
| D4-08 | ML features: word 1-2 (max 30,000) + `char_wb` 3-5 (max 150,000), `min_df=2`, `sublinear_tf=True`, `lowercase=True`. Linear SVM, C in {0.25, 1, 4} and class weights {none, balanced}. Choose on validation macro F1; test split used once. | Reuses the approved English feature setup. Adaptation to a small dataset: `min_df=2` keeps only repeated features. |
| D4-09 | Diagnostics: top word weights, slice accuracy (URL present/absent, short/long, shortcut-wrong subsets), and URL-masked / URL-removed retraining. | Shows where the score comes from and whether it depends on links or length. |
| D4-10 | Do not train a transformer. Report Amharic numbers separately from English. | After cleaning the data is small (1,533 messages, 1,069 train) with template and label-scope concerns. The baseline does not justify CPU transformer training, and English and Amharic results must not be mixed. |
