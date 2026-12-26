# Verity Day 4 Report: Amharic Experimental Track

Status: Day 4 complete. The English test split stayed frozen and was not loaded, inspected, or evaluated. No English model or selection was changed. English and Amharic numbers are kept separate. No commit or push. No UI work started.

**Main finding:** the Zenodo Amharic dataset can run through a full pipeline and a model beats the shortcut rules on its own split, but the dataset is **not suitable as evidence of real-world Amharic scam detection**. It has heavy duplication, class-separating length and link shortcuts, an unknown collection method, signs of template/synthetic generation, and label-scope problems. It is usable only as a small internal feasibility exercise. No transformer was trained.

All detailed tables are in `docs/experiments_day4.md`. Raw outputs are in `reports/day4/`. Code is in `src/verity/amharic/` and `scripts/*amharic*.py`.

## 1. Dataset audit

| Item | Verified value |
|---|---|
| Dataset | Amharic Phishing Dataset for Ethiopian Fintech Context |
| Creator | Murad Tadesse (Addis Ababa University) |
| Source | Zenodo record 15300349, https://zenodo.org/records/15300349 |
| DOI | `10.5281/zenodo.15300349` (concept DOI `10.5281/zenodo.15300348`) |
| Published / version | 2025-04-29, version 1.0 |
| License | CC BY 4.0 (checked in the Zenodo API record) |
| File | `amharic_phishing.csv`, 428,137 bytes, UTF-8 without BOM, columns `label,message` |
| SHA-256 | `1999d954f206ac68f5f32f20c60a78a579cd35f173a29e28813939994085ac5a` |
| MD5 (Zenodo checksum) | `62aa89d572eb9b7df8e0c329844c26fe` |
| Download check | All three checks passed; raw file kept unchanged in `data/raw/amharic_zenodo/` |
| Download script | `python scripts/download_amharic.py` (pinned hash; refuses to overwrite a mismatching file) |

The record description says the SMS were "collected from anonymized real user messages, social media incidents, and institutional security teams" for Ethiopian fintech threats, with PII anonymized. The record provides **no collection dates, method, annotator process, or consent details**.

Raw file facts: 2,540 rows, labels `ham` 1,270 / `spam` 1,270; no empty messages; 2,530 of 2,540 contain Ethiopic script; 10 are Latin-only. 1,007 rows (39.6%) are exact copies of an earlier row. 41 rows are recorded for reference below after cleaning.

## 2. Cleaning and deduplication statistics

Steps: normalize with `normalize_text(text, "am")` (NFKC, remove zero-width characters, collapse whitespace; no lowercasing); drop empty rows; drop normalized texts with conflicting labels; remove exact duplicates on normalized text. Raw file stays unchanged; the cleaned dataset is separate (`data/processed/amharic_zenodo/amharic_cleaned.csv`).

| Statistic | Value |
|---|---|
| Raw rows | 2,540 (ham 1,270 / spam 1,270) |
| Empty rows removed | 0 |
| Label-conflict messages removed | 0 |
| Duplicate rows removed | 1,007 (ham 497 / spam 510) |
| Cleaned unique messages | 1,533 |
| Cleaned labels | ham 773 / spam 760 |

**Related messages (normalized duplicates, repeated templates, near-duplicates).** After exact deduplication, messages are grouped when they share a masked template key (emails, links, digits replaced) or when their `char_wb` 3-5 TF-IDF cosine similarity is at least 0.65, joined transitively. Grouping uses text only, not labels. Result: **996 groups**; 633 single messages, 202 pairs, 152 triples, 5 groups of 4, 4 groups of 5. 900 messages (58.7%) are in multi-message groups. **No group has both labels.** 647 pairs are at or above 0.65; all are same-label, same-group, and same-split (`reports/day4/near_duplicate_pairs.csv`). Threshold sensitivity: 970 groups at 0.60, 996 at 0.65, 1,045 at 0.70, 1,202 at 0.80, 1,505 at 0.95; mixed-label groups are 0 at every threshold (0.60-0.95). The maximum similarity between a ham and a spam message is 0.408.

**Cleaned-data profile:**

| Measure | ham | spam |
|---|---|---|
| Messages | 773 | 760 |
| Length (characters): min / median / mean / max | 9 / 31 / 35.9 / 164 | 45 / 115 / 115.8 / 246 |
| Share >= 60 characters | 9.4% | 95.5% |
| With any URL or bare domain | 8 (1.0%) | 399 (52.5%) |
| With Ethiopic script | 100% | 98.7% (10 Latin-only) |
| Slash gender variants (ham only) | 342 of 773 (44.2%) | - |

URLs/domains: 414 URL mentions, 279 distinct domains. Top: `alphagenuine.com` (9), then many lookalike domains with 3 mentions (`secure-billing-portal.com`, `ethio-investment-group.biz`, `password-reset-service.net`, `coopbankoromia.com`, `apple-icloud-upgrade.info`, `neaea-gov-et-result.org`, `berhan-mobile-alert.net`, `eih-careers-portal.com`, `amazon-order-cancel-support.com`, `telegram-update-v9.apk-download.site`). Endings: `com` 145, `net` 74, `org` 57, `info` 32, `online` 22, `et` 20, `xyz` 17, `apk` 10, `site` 10. (Email domains such as `gmail.com` are not counted as links.)

**Patterns that suggest synthetic or template-generated content:** exact copies repeated up to 4 times; 44% of ham using slash gender variants; repeated official-style announcement templates; generated-looking lookalike domains and `.apk` endings; complete label separation by wording and length; and no overlap between the classes' vocabulary (maximum cross-label similarity 0.408). The record does not admit synthetic generation and we cannot prove the origin, but the file does not look like naturally collected SMS. This is a major limit on what any score means.

## 3. Split methodology

Whole related-message groups are split into train/val/test at 70/15/15, stratified by group label (all groups are single-label), seed 42. Groups were assigned to test and validation until target counts were reached; the rest went to train. No duplicates or related messages cross splits.

| Split | Messages | Share | ham | spam | Groups |
|---|---|---|---|---|---|
| train | 1,069 | 0.6973 | 539 | 530 | 702 |
| val | 233 | 0.1520 | 117 | 116 | 143 |
| test | 231 | 0.1507 | 117 | 114 | 151 |

Leakage audit: duplicate-text overlap 0, template-key overlap 0, group overlap 0 for all split pairs; 0 groups span more than one split; 0 cross-split pairs at or above 0.65; maximum cross-split similarity 0.6478. **Residual risk:** lower-similarity related pairs still cross splits (14 pairs >= 0.60, 35 >= 0.55, 54 >= 0.50), mostly shared short phrases and conversational ham. Test was used once, after settings were fixed on train/validation.

## 4. Heuristic baseline comparison

- **Majority:** predict train majority label `ham`.
- **Length only:** spam if normalized length >= 66 characters. The threshold was chosen on train only (maximum train macro F1).
- **URL presence only:** spam if the message has a link or bare domain (email domains excluded).

Validation n=233, test n=231.

| Baseline | Split | Accuracy | Macro P | Macro R | Macro F1 | Weighted F1 | Spam P / R / F1 |
|---|---|---|---|---|---|---|---|
| Majority (ham) | val | 0.5021 | 0.2511 | 0.5000 | 0.3343 | 0.3357 | 0 / 0 / 0 |
| Majority (ham) | test | 0.5065 | 0.2532 | 0.5000 | 0.3362 | 0.3406 | 0 / 0 / 0 |
| Length only (>= 66 chars) | val | 0.9270 | 0.9279 | 0.9269 | 0.9270 | 0.9270 | 0.9459 / 0.9052 / 0.9251 |
| Length only (>= 66 chars) | test | 0.9048 | 0.9049 | 0.9046 | 0.9047 | 0.9047 | 0.9107 / 0.8947 / 0.9027 |
| URL presence only | val | 0.7468 | 0.8324 | 0.7457 | 0.7288 | 0.7291 | 1.0000 / 0.4914 / 0.6590 |
| URL presence only | test | 0.7100 | 0.8085 | 0.7063 | 0.6824 | 0.6837 | 0.9796 / 0.4211 / 0.5890 |

Per-class (ham):
- Length only: val P 0.9098, R 0.9487, F1 0.9289, CM `[[111, 6], [11, 105]]`; test P 0.8992, R 0.9145, F1 0.9068, CM `[[107, 10], [12, 102]]`.
- URL only: val P 0.6648, R 1.0000, F1 0.7986, CM `[[117, 0], [59, 57]]`; test P 0.6374, R 0.9915, F1 0.7759, CM `[[116, 1], [66, 48]]`.

One simple length rule already scores 0.9047 test macro F1. The class construction has a large built-in length shortcut. URL presence alone is weaker because only 52.5% of spam has a link.

## 5. ML baseline results

Features: TF-IDF word 1-2 (max 30,000) + `char_wb` 3-5 (max 150,000), `min_df=2`, `sublinear_tf`, fit on train only. Classifier: `LinearSVC`, binary `ham`/`spam`. Grid fixed in advance: C in {0.25, 1.0, 4.0} x class_weight in {none, balanced}. Selection: highest validation macro F1; ties: higher spam F1, smaller C, no class weight.

Validation grid: C=0.25 scored 0.9828 accuracy / 0.9828 macro F1 (both weight settings); C=1.0 and C=4.0 scored 0.9871 / 0.9871 (both weight settings). **Selected: C=1.0, class_weight=none.** Vectorization 1.1 s, fits 0.1-0.3 s each.

| Split | n | Accuracy | Macro P | Macro R | Macro F1 | Weighted F1 |
|---|---|---|---|---|---|---|
| Validation | 233 | 0.9871 | 0.9872 | 0.9871 | 0.9871 | 0.9871 |
| Test | 231 | 0.9610 | 0.9612 | 0.9612 | 0.9610 | 0.9610 |

Per-class and confusion matrices:
- Validation: ham P 0.9831, R 0.9915, F1 0.9872 (117); spam P 0.9913, R 0.9828, F1 0.9870 (116); CM `[[116, 1], [2, 114]]`.
- Test: ham P 0.9737, R 0.9487, F1 0.9610 (117); spam P 0.9487, R 0.9737, F1 0.9610 (114); CM `[[111, 6], [3, 111]]`.

(Customary note: rows are true ham, true spam; columns are predicted ham, predicted spam.)

On this split the ML model beats length-only by 14 messages on validation (3 vs 17 errors) and 13 messages on test (9 vs 22 errors), about +6.0 and +5.6 accuracy points. With only 231 test messages, one message changes accuracy by 0.43 points.

## 6. Evidence of shortcut learning or its absence

**Evidence that shortcuts matter:**
- Length alone reaches 0.9047 test macro F1. The model's extra gain over length is 5.6 points on test (13 messages).
- On the 22 test messages where the length rule is wrong (10 ham, 12 spam), the model is right on 17 (accuracy 0.7727). On the 12 messages where **both** rules are wrong (all spam), the model is right on 10 (accuracy 0.8333). So the model does learn some cues beyond the two rules.
- Deleting all link text and retraining costs 2.2 points test macro F1 (0.9610 -> 0.9394). Hiding domains behind `<url>` costs nothing. Most of the score remains without links (0.9394, still above length-only 0.9047), and the URL-presence rule is weak by itself.
- Top word weights are mostly topic/register words: spam side `http`, "of Ethiopia", "bank", "and", "hello/peace", "ministry", "urgent", "birr", "your"; ham side "OK", "now", "today", "what", "tomorrow", "good", "is", "was". These separate formal announcement/fintech style from short chat style. They are not specific scam actions, and some are general words.
- No ham and spam pair is similar (maximum cross-label similarity 0.408); there are no long legitimate bank/service messages in the ham class to act as hard negatives.

**Evidence about what the model gets wrong (label-scope issues):**
- Validation: 2 of 3 errors are "this post is fake, do not believe it, do not click the link, it is a virus" (warning/PSA posts) labelled spam; 1 is a football result (ham) predicted spam.
- Test: 6 ham -> spam errors include taxi-arrival notices, 403 Forbidden page messages, a school-fee payment receipt, and an emergency blood-donation appeal. 3 spam -> ham errors are casual photo-comment template variants labelled spam.
- These errors show the label itself is mixed: `spam` includes phishing, promotions, institutional announcements, warnings, and casual templates; `ham` includes real service/transactional messages. The model learned "formal/service style = spam", which mislabels legitimate service messages in this file.

**Conclusion:** the ML model learns real dataset-internal patterns beyond the two simple rules (especially on short or link-free spam), but those patterns are register, topic, and template cues in a small, heavily templated, one-source file with label-scope noise. The evidence does **not** support claiming meaningful real-world Amharic scam detection.

## 7. Limitations and recommendation

**Limitations:**
- Small: 1,533 unique messages after deduplication; 1,069 train / 233 validation / 231 test. Results have wide uncertainty.
- Single source with unknown collection method; signs of synthetic/template generation (4x repeats, slash variants, generated domains, complete label separation).
- Very strong shortcuts: length (0.9047 test macro F1 alone), links (52.5% of spam vs 1.0% of ham), and formal vs chat register.
- Label scope noise: spam includes warnings and institutional info; ham includes legitimate service notices. Binary labels only; no separate scam vs spam class and no scam categories.
- Residual leakage risk below the 0.65 grouping threshold (14 cross-split pairs >= 0.60).
- No real-world or external evaluation; only one random split. No transformer trained. No claim of Amharic production readiness.

**Recommendation:**
1. Treat the Zenodo dataset as an **internal feasibility benchmark only**. Do not show its scores as Amharic detection quality, and do not cite them as evidence the product detects Amharic scams.
2. Do **not** train a transformer on this dataset now. It would mostly learn the same templated shortcuts and could not be validated.
3. Do not deploy an Amharic model. Amharic stays experimental with no user-facing model.
4. For a trustworthy Amharic model: collect real labeled messages with consent, separate legitimate service/bank notices from scam in the annotation guide, use two native-speaker annotators, keep synthetic data separate, and evaluate on an independent real test set (plan in `docs/amharic_strategy.md`).
5. English work is unchanged: English test split still frozen, English models and selection unchanged, metrics never mixed with Amharic.

**Reproduce:**
```bash
python scripts/download_amharic.py       # download raw file, verify SHA-256/MD5
python scripts/run_amharic_dataset.py    # audit, deduplicate, group, split
python scripts/run_amharic_baselines.py  # heuristic + ML baselines and diagnostics
```

**Tests:** 27 new tests in `tests/test_day4.py` pass. They cover Amharic preprocessing, deduplication, template/near-duplicate grouping, whole-group split and no-leakage checks, deterministic split, shortcut helpers, raw-file overwrite protection, an English-isolation guard (Day 4 code must not reference English loaders), and dataset invariants on the real files. Existing English-test-loading integrity test was not run, to keep the English test split unloaded; tests that touch only validation or synthetic data were run.
