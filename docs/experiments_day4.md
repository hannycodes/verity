# Experiments Day 4: Amharic Experimental Baseline

Status: Day 4 complete (experimental track). The English test set was not loaded, inspected, or evaluated. No English models or selection were changed. No Amharic/English metrics are mixed. No commit or push.

All code is in `src/verity/amharic/` and `scripts/*amharic*.py`. Machine-readable outputs are in `reports/day4/`. The consolidated summary is in `docs/final_report.md`.

## 1. Source and raw file verification

| Item | Value |
|---|---|
| Dataset | Amharic Phishing Dataset for Ethiopian Fintech Context |
| Creator | Murad Tadesse (Addis Ababa University) |
| DOI | `10.5281/zenodo.15300349` (concept DOI `10.5281/zenodo.15300348`) |
| Record | https://zenodo.org/records/15300349 |
| Published / version | 2025-04-29, version 1.0 |
| License | CC BY 4.0 |
| File | `amharic_phishing.csv`, 428,137 bytes |
| SHA-256 (pinned in code) | `1999d954f206ac68f5f32f20c60a78a579cd35f173a29e28813939994085ac5a` |
| MD5 (Zenodo checksum) | `62aa89d572eb9b7df8e0c329844c26fe` |
| Raw location | `data/raw/amharic_zenodo/amharic_phishing.csv` (unchanged, git-ignored) |
| Downloaded / verified on | Day 4 (see `download_manifest.json` for date) |

`python scripts/download_amharic.py` downloads the file and record JSON, checks size, SHA-256, and MD5. If the raw file already exists with the wrong hash, it raises an error and leaves the file untouched (covered by a test).

The record description says the messages were "collected from anonymized real user messages, social media incidents, and institutional security teams". It gives no collection method, dates, annotators, or consent details.

## 2. Raw audit and cleaning

Command: `python scripts/run_amharic_dataset.py`. Output: `reports/day4/dataset_audit.json`.

**Raw file:** 2,540 rows, labels `ham` 1,270 / `spam` 1,270; 0 empty messages; 2,530 raw messages contain Ethiopic characters, 10 are Latin-only; 1,007 exact duplicate rows beyond the first; 0 label conflicts on normalized text.

**Cleaning steps:** normalize with `normalize_text(text, "am")` (NFKC, remove zero-width characters, collapse whitespace, strip; no lowercasing); drop empty rows; drop any normalized text with conflicting labels; remove exact duplicates on normalized text (keep first raw row).

| Statistic | Value |
|---|---|
| Raw rows | 2,540 |
| Raw labels | ham 1,270 / spam 1,270 |
| Empty rows removed | 0 |
| Label-conflict messages removed | 0 |
| Duplicate rows removed | 1,007 (ham 497 / spam 510) |
| Cleaned unique messages | 1,533 |
| Cleaned labels | ham 773 / spam 760 |

Cleaned dataset: `data/processed/amharic_zenodo/amharic_cleaned.csv` (git-ignored). Columns: `message_id,label,message,template_key,char_length,url_count,has_url,group_id,group_size,split`.

### 2.1 Cleaned-data profile

| Measure | ham | spam |
|---|---|---|
| Messages | 773 | 760 |
| Character length: min / median / mean / max | 9 / 31 / 35.9 / 164 | 45 / 115 / 115.8 / 246 |
| Share >= 60 chars | 9.4% | 95.5% |
| Share >= 64 chars | 7.2% | 93.4% |
| With any URL or bare domain | 8 (1.0%) | 399 (52.5%) |
| With explicit `http`/`www` | 6 (0.8%) | 394 (51.8%) |
| With email address | 0 | 12 |
| With Ethiopic script | 773 (100%) | 750 (98.7%) |
| Latin-only | 0 | 10 |
| Ham slash gender variant (ham only) | 342 of 773 (44.2%) | - |

**URLs and domains:** 414 URL mentions, 279 distinct domains. Top domains: `alphagenuine.com` 9 mentions (5 in spam); then 3 mentions each for `secure-billing-portal.com`, `ethio-investment-group.biz`, `password-reset-service.net`, `coopbankoromia.com`, `apple-icloud-upgrade.info`, `neaea-gov-et-result.org`, `berhan-mobile-alert.net`, `eih-careers-portal.com`, `amazon-order-cancel-support.com`, `telegram-update-v9.apk-download.site`. Endings: `com` 145, `net` 74, `org` 57, `info` 32, `online` 22, `et` 20, `xyz` 17, `apk` 10, `site` 10, `co` 8.

**URL definition:** a link with a scheme or `www.`, or a bare domain with a common ending. Domain strings inside email addresses (for example `gmail.com`) are not counted as links.

## 3. Related-message grouping

Related messages are grouped by union-find using:
- the same masked template key: emails -> `<email>`, links -> `<url>`, digit runs -> `<num>`, and
- `char_wb` 3-5 TF-IDF cosine similarity >= **0.65**, joined transitively.

Grouping uses text only, never labels. Sensitivity check (similarity edges only; at 0.65 template-key union adds no extra merges on this data):

| Threshold | Pairs >= threshold | Groups | Largest group | Mean size | Rows in multi-message groups | Mixed-label groups |
|---|---|---|---|---|---|---|
| 0.60 | 701 | 970 | 9 | 1.58 | 930 | 0 |
| **0.65** | **647** | **996** | **5** | **1.539** | **900** | **0** |
| 0.70 | 568 | 1,045 | 5 | 1.467 | 836 | 0 |
| 0.75 | 486 | 1,098 | 4 | 1.396 | 757 | 0 |
| 0.80 | 354 | 1,202 | 3 | 1.275 | 588 | 0 |
| 0.85 | 229 | 1,314 | 3 | 1.167 | 401 | 0 |
| 0.90 | 104 | 1,431 | 3 | 1.071 | 193 | 0 |
| 0.95 | 28 | 1,505 | 3 | 1.019 | 55 | 0 |

At 0.65 the 1,533 messages form **996 groups**: 633 singletons, 202 pairs, 152 triples, 5 groups of 4, 4 groups of 5. 900 messages (58.7%) are in multi-message groups. 7 template keys are shared by 2 messages each (14 rows); most related pairs are found by similarity.

The 647 pairs at or above 0.65 are all within-label (ham-ham 334, spam-spam 313), all in the same group, and all in the same split (`reports/day4/near_duplicate_pairs.csv`). Pair similarity ranges 0.650-0.982. Sampled pairs in the 0.60-0.70 band are still clear template variants (for example a short message and the same message with one extra sentence). The maximum similarity between any ham and spam message is **0.408**.

## 4. Split and leakage audit

Split: whole groups, stratified by group label (each group has one label), fractions 70/15/15, seed 42. Test and validation get whole groups until their target message counts are reached; the rest go to train.

| Split | Messages | Share | ham | spam | Groups |
|---|---|---|---|---|---|
| train | 1,069 | 0.6973 | 539 | 530 | 702 |
| val | 233 | 0.1520 | 117 | 116 | 143 |
| test | 231 | 0.1507 | 117 | 114 | 151 |

Leakage audit (`leakage_audit` in cleaning.py, on text similarity computed across all cleaned messages):
- Duplicate message overlap: 0 for every split pair.
- Template-key overlap: 0 for every split pair.
- Group overlap: 0 for every split pair; 0 groups span more than one split.
- Cross-split pairs at or above the grouping threshold: 0 (threshold 0.65). Maximum cross-split similarity: 0.6478. Maximum within-split similarity: 0.9817.
- Residual relatedness below the threshold still crosses splits: pairs >= 0.60: 14; >= 0.55: 35; >= 0.50: 54; >= 0.45: 107. These are mostly shared Amharic phrases and short conversational messages, below the grouping rule. This is a known residual risk, mostly for the many short ham messages.

The test split was used once, for the selected ML model and the fixed heuristics, after all settings were fixed on train/validation.

## 5. Heuristic shortcut baselines

All heuristics use train only where a choice is needed.

- **Majority:** predict the most frequent train label (`ham`).
- **Length only:** predict spam if normalized length >= **66 characters**. The threshold is chosen on train (maximum train macro F1; ties to smaller threshold).
- **URL presence only:** predict spam if the message contains any URL/bare domain (not counting email domains).

Definitions: validation n=233, test n=231. Per-class metrics for each baseline are in `reports/day4/baseline_results.json`.

| Baseline | Split | Accuracy | Macro P | Macro R | Macro F1 | Weighted F1 | Spam P | Spam R | Spam F1 |
|---|---|---|---|---|---|---|---|---|---|
| Majority (ham) | val | 0.5021 | 0.2511 | 0.5000 | 0.3343 | 0.3357 | 0.0000 | 0.0000 | 0.0000 |
| Majority (ham) | test | 0.5065 | 0.2532 | 0.5000 | 0.3362 | 0.3406 | 0.0000 | 0.0000 | 0.0000 |
| Length only (>= 66) | val | 0.9270 | 0.9279 | 0.9269 | 0.9270 | 0.9270 | 0.9459 | 0.9052 | 0.9251 |
| Length only (>= 66) | test | 0.9048 | 0.9049 | 0.9046 | 0.9047 | 0.9047 | 0.9107 | 0.8947 | 0.9027 |
| URL presence | val | 0.7468 | 0.8324 | 0.7457 | 0.7288 | 0.7291 | 1.0000 | 0.4914 | 0.6590 |
| URL presence | test | 0.7100 | 0.8085 | 0.7063 | 0.6824 | 0.6837 | 0.9796 | 0.4211 | 0.5890 |

Per-class detail:
- Length only, val: ham P 0.9098, R 0.9487, F1 0.9289; spam as above. Confusion matrix `[[111, 6], [11, 105]]`.
- Length only, test: ham P 0.8992, R 0.9145, F1 0.9068. Confusion matrix `[[107, 10], [12, 102]]`.
- URL only, val: ham P 0.6648, R 1.0000, F1 0.7986. Confusion matrix `[[117, 0], [59, 57]]`.
- URL only, test: ham P 0.6374, R 0.9915, F1 0.7759. Confusion matrix `[[116, 1], [66, 48]]`.

Length alone reaches 0.9047 test macro F1. URL presence alone reaches 0.6824. The dataset has strong shortcuts baked into class formatting.

## 6. TF-IDF + Linear SVM baseline

Features: TF-IDF word 1-2 grams (max 30,000) + `char_wb` 3-5 grams (max 150,000), `min_df=2`, `sublinear_tf=True`, `lowercase=True` (lowers Latin only; Ethiopic is unaffected). Vectorizer fit on train only: 5,081 word features and 24,004 char features. Standardize text with `normalize_text(text, "am")` before the pipeline.

Classifier: `LinearSVC`, binary `ham` vs `spam`. Grid fixed in advance: C in {0.25, 1.0, 4.0} x class_weight in {none, balanced}. Selection: highest validation macro F1; ties: higher spam F1, smaller C, then no class weight.

### 6.1 Validation grid (model selection only)

| C | class_weight | Validation accuracy | Validation macro F1 | Validation spam F1 |
|---|---|---|---|---|
| 0.25 | none | 0.9828 | 0.9828 | 0.9826 |
| 0.25 | balanced | 0.9828 | 0.9828 | 0.9826 |
| 1.0 | none | 0.9871 | 0.9871 | 0.9870 |
| 1.0 | balanced | 0.9871 | 0.9871 | 0.9870 |
| 4.0 | none | 0.9871 | 0.9871 | 0.9870 |
| 4.0 | balanced | 0.9871 | 0.9871 | 0.9870 |

**Selected:** C=1.0, class_weight=none (tie with C=4.0 and balanced broken by the fixed rule: smaller C, then no class weight). Vectorization took 1.1 s; each fit took 0.1-0.2 s (8 CPU cores).

### 6.2 Selected model, validation and test

| Split | n | Accuracy | Macro P | Macro R | Macro F1 | Weighted F1 |
|---|---|---|---|---|---|---|
| Validation | 233 | 0.9871 | 0.9872 | 0.9871 | 0.9871 | 0.9871 |
| Test | 231 | 0.9610 | 0.9612 | 0.9612 | 0.9610 | 0.9610 |

Per-class:
- Validation: ham P 0.9831, R 0.9915, F1 0.9872 (117); spam P 0.9913, R 0.9828, F1 0.9870 (116). Confusion matrix `[[116, 1], [2, 114]]` (rows: true ham, true spam; columns: predicted ham, predicted spam).
- Test: ham P 0.9737, R 0.9487, F1 0.9610 (117); spam P 0.9487, R 0.9737, F1 0.9610 (114). Confusion matrix `[[111, 6], [3, 111]]`.

Test errors: 6 ham -> spam, 3 spam -> ham (9 of 231). Validation errors: 3 of 233 (1 ham -> spam, 2 spam -> ham).

## 7. Shortcut and error diagnostics

### 7.1 Top word features (selected model, spam direction positive)

Spam-side top weights: `http` 1.1127, `የኢትዮጵያ` ("of Ethiopia") 0.9431, `መተዋወቅ` 0.6738, `com` 0.6400, `ባንክ` ("bank") 0.6390, `እና` ("and") 0.6005, `ሰላም` ("hello/peace") 0.5513, `ከኢትዮጵያ` ("from Ethiopia") 0.5459, `ይህን` 0.4892, `ያግኙ` ("contact/find") 0.4363, `ሚኒስቴር` ("ministry") 0.4229, `አስቸኳይ` ("urgent") 0.4133, `ብር` ("birr") 0.4023, `የእርስዎ` ("your") 0.4007, `ዋጋው ስንት` ("how much is the price") 0.4005.

Ham-side top negative weights: `እሺ` ("OK") -0.6259, `እስቲ` -0.4306, `አሁን` ("now") -0.4300, `ዛሬ` ("today") -0.4258, `ምን` ("what") -0.4092, `ነው` ("is") -0.4076, `ነገ` ("tomorrow") -0.3714, `ሺው` -0.3672, `ነበር` ("was") -0.3670, `ነገር` ("thing") -0.3630, `ሻል` -0.3628, `ይሄንን` -0.3476, `መልካም` ("good") -0.3429, `ያለው` -0.3422, `ሆኗል` -0.3354.

These are mostly topic and register words: formal announcement/institution/fintech wording vs short conversational wording. They are not specific scam actions. Some are general words ("and", "hello/peace"), which is a warning sign for generalization.

### 7.2 Slice accuracy (selected model)

| Slice | Val n | Val model accuracy (errors) | Test n | Test model accuracy (errors) |
|---|---|---|---|---|
| All | 233 | 0.9871 (3) | 231 | 0.9610 (9) |
| Has URL | 57 | 1.0000 (0) | 49 | 1.0000 (0) |
| No URL | 176 | 0.9830 (3) | 182 | 0.9505 (9) |
| Short (< 66 chars) | 122 | 0.9836 (2) | 119 | 0.9580 (5) |
| Long (>= 66 chars) | 111 | 0.9910 (1) | 112 | 0.9643 (4) |
| Length rule wrong | 17 | 0.9412 (1) | 22 | 0.7727 (5) |
| URL rule wrong | 59 | 0.9661 (2) | 67 | 0.9552 (3) |
| Both heuristic rules wrong | 11 | 0.9091 (1) | 12 | 0.8333 (2) |

The "both heuristic rules wrong" slice has only 11/12 messages, all spam (no ham): messages that are short enough for the length rule to call ham and have no link for the URL rule to call spam. The ML model gets 10 of 11 and 10 of 12 right. This is evidence that ML catches some wording patterns beyond the two simple rules, but the subset is too small to support a strong claim.

### 7.3 URL ablation (retrain the same settings with links changed)

| Text variant | Val accuracy | Val macro F1 | Test accuracy | Test macro F1 | Test spam F1 |
|---|---|---|---|---|---|
| Full text (selected model) | 0.9871 | 0.9871 | 0.9610 | 0.9610 | 0.9610 |
| Link replaced by `<url>` (presence kept, domain hidden) | 0.9828 | 0.9828 | 0.9610 | 0.9610 | 0.9610 |
| Links deleted from text | 0.9785 | 0.9785 | 0.9394 | 0.9394 | 0.9397 |

Domain identity adds nothing (masked result equals full result). Deleting link text costs 2.2 points test macro F1, so some signal comes from the word `http`/`com` and the words around links, but most of the score remains without links (0.9394 vs length-only 0.9047). The model is not only a URL detector.

### 7.4 What the errors show (label scope issues)

Validation errors:
- 2 spam -> ham: "this post is fake, do not believe it, do not click the link, it is a virus" (warning/PSA posts, one with #FakeNews #ScamAlert).
- 1 ham -> spam: "Ethiopian Coffee Club won today's match" (news-like result).

Test errors:
- 6 ham -> spam: two taxi-arrival service notices (Zayride), two "(403 Forbidden) you do not have permission to reach this page" system messages, a school-fee payment receipt, and an emergency blood-donation appeal.
- 3 spam -> ham: three variants of a casual photo-comment template ("what is in this photo... you have changed a lot?") labelled spam.

These are mostly label-scope disagreements, not simple model failures. The `spam` label includes warnings and casual template messages; `ham` includes real-looking service and transactional messages. The model learned "formal/service/announcement style = spam", which mislabels legitimate service messages in this file.

## 8. Decision on a transformer

No transformer was trained. Reasons:
- After deduplication the dataset has 1,533 unique messages (1,069 train, 233 validation, 231 test), all from one source with unknown methodology.
- Shortcut baselines are very strong, and the label scope is mixed. Fine-tuning a large pretrained model would mostly learn the same templated patterns and could not be validated as real Amharic scam detection.
- The Day 4 baseline therefore does not demonstrate sufficient value to justify CPU transformer training.

## 9. Reproduce

```bash
python scripts/download_amharic.py       # download and verify
python scripts/run_amharic_dataset.py    # audit, clean, group, split
python scripts/run_amharic_baselines.py  # heuristics + ML + diagnostics (a few seconds of compute)
```

Generated outputs:
- `data/raw/amharic_zenodo/` (raw CSV, record JSON, manifest)
- `data/processed/amharic_zenodo/amharic_cleaned.csv`
- `data/splits/amharic_zenodo/amharic_split.csv`
- `reports/day4/dataset_audit.json`, `near_duplicate_pairs.csv`, `baseline_results.json`, `ml_grid.csv`, `baseline_summary.csv`

Environment: Python 3.12.7, Windows 11, 8 CPU cores, numpy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0. No new dependencies.

Tests: `tests/test_day4.py` has 27 tests (preprocessing, dedup, grouping, split/leakage, shortcut helpers, raw-file protection, English isolation guard, real-file invariants).
