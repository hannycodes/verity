# Verity — Day 3 Report: Model Improvement, Validation, and Error Analysis

**Date:** 2026-12-26. **Language:** English. **Split used:** train (fitting) and validation (experiments and selection) only.

**Test-set freeze:** The official test set was not loaded by any Day 3 script. No Day 3 test metrics exist. The Day 2 test results remain unchanged and historical. All numbers in this report are validation numbers, except where earlier Day 2 validation numbers are quoted for comparison.

## 1. Files created or modified

| Area | Files |
|---|---|
| Feature experiments | `src/verity/experiments/feature_configs.py`, `scripts/run_feature_experiments.py`, `reports/day3/feature_experiments.json`, `.csv` (+ partial JSONL from the run; not needed) |
| Origin experiment | `scripts/run_origin_experiment.py`, `reports/day3/origin_experiment.json`, `.csv` |
| Final selection | `scripts/select_and_save_final.py`, `reports/day3/final_model_selection.json`, `models/final/final_3class.joblib`, `models/final/final_binary.joblib` (models are git-ignored) |
| Validation error analysis | `scripts/analyze_validation_errors.py`, `reports/day3/validation_error_analysis.md`, `.json`, `validation_errors_3class.csv`, `validation_errors_binary.csv` |
| Explainability | `src/verity/explanation/rules.py`, `src/verity/explanation/linear.py`, `scripts/explain_examples.py`, `reports/day3/explainability_demo.md`, `.json` |
| Shared code changes | `src/verity/models/baseline.py` (configurable vectorizer and class weight; defaults unchanged), `src/verity/data/loading.py` (added `load_development_splits()` that never loads test) |
| Tests | `tests/test_day3.py` (12 new tests) |
| Docs | `docs/experiments_day3.md` (full result tables), `docs/amharic_strategy.md` (Day 3 update), `docs/dataset_registry.md` (new Amharic candidate row), `README.md` |

No dataset split was changed. No commit or push was made.

## 2. Validation error analysis

Models analysed: the saved Day 2 selected pipelines (`baseline_3class_linear_svc_C1`, `baseline_binary_linear_svc_C0.25`), on the validation split (2,126 real messages). Full version: `reports/day3/validation_error_analysis.md`.

Validation error counts:

| Group | Count |
|---|---|
| 3-class errors (total) | 126 of 2,126 (5.9%) |
| scam → safe | 37 |
| scam → spam | 7 |
| spam → scam | 21 |
| spam → safe | 20 |
| safe → scam | 37 |
| safe → spam | 4 |
| Binary false positives (not_scam → scam) | 50 |
| Binary false negatives (scam → not_scam) | 63 |

Findings:

- **Scam missed as safe (37) and benign messages flagged as scam (37) are equal in number.** The main risk is two-sided. In the binary view, missed scams (63) are slightly more common than false alarms (50).
- **Common false positives:** promotions and giveaways that use prize wording ("urgent! we are trying to contact u todays draw shows that you have won a £800 prize guaranteed... claim"), and real service messages that contain a link and a generic greeting. Example: a genuine vaccination-certificate SMS ("dear shashank ... download your vaccination certificate from - https://<url> - cowin") was marked scam. Rule rates in binary false positives: link 30.0% vs contact 18.0%; URL placeholder 30.0% vs only 2.6% in true negative messages. Matched phrases include `<url>` (15), `<phone_number>` (8), `won` (4), `account` (3), `claim` (3).
- **Common false negatives:** messages with few scam indicators. Binary false negatives have urgency 0.0%, finance 14.3%, impersonation 6.3%, against 10.7%, 55.4%, and 22.2% in correctly caught scams. Representative examples are "sorry we missed you! schedule your next delivery date" delivery-phishing emails from Nazario whose bodies also contain long unrelated text, and a short "try tesler on its first trial run and become millionaire => p5wq.com" SMS that the model calls spam/safe. Rule rates show these messages lack the usual finance/urgency words.
- **Spam confused with scams (spam → scam, 21):** giveaway/prize promotions ("you have won ?2,000 cash or a ?5,000 prize! to claim, call..."). These look like scams by wording and are labelled spam. In this dataset, promotion spam with prize language is hard to separate from scam. Spam → safe (20) are mostly Enron bulk emails with no scam cues.
- **Scam confused with spam (scam → spam, 7):** examples such as a "breaking news!! new law lets banks seize your retirement accounts ... reply yes now" message. These look like marketing.
- **URL, phone, email, financial keywords:** in true-positive scams, finance indicators appear in 55.4% and links in 35.6%. In binary false negatives, links appear in 19.0% and finance in 14.3%. Masked email placeholders appear in 10.4% of caught scams but 0.0% of false negatives and false positives, so missing email placeholders is a notable missed-scam sign. `<url>` is common in false positives (30.0%), showing that the link token alone is not reliable evidence.
- **Short messages:** 271 messages have 10 words or fewer. Binary error rate is 5.9% vs 5.2% for longer messages; 3-class error rate 6.6% vs 5.8%. They are 14.2% of binary errors. The effect is small on this split.
- **Unusual formatting and obfuscation:** 188 messages contain repeated characters (3+) or spaced-out single letters. Their binary error rate is 3.2% (3-class 3.7%), lower than the overall 5.3%/5.8%. No evidence on this split that such obfuscation is a major failure source; character n-grams likely help. Some repeated-character messages still fail (examples in the error markdown).
- **Caveat about the labels:** some validation "scam" emails (Nazario) contain unrelated appended text; some "safe" messages are real service notices reported as scams (IMC). These label issues limit achievable precision. Represent examples were cleaned (emails, links, long digit runs masked; text shortened).

## 3. Feature engineering experiments

Full tables: `docs/experiments_day3.md`; data: `reports/day3/feature_experiments.json`. Six configurations, two class-weight settings, both views (24 runs). Classifiers fixed to the Day 2 selected Linear SVM settings.

- **Best 3-class:** baseline features with **balanced class weights**: macro F1 0.9286 (Day 2: 0.9250), accuracy 0.9421 (0.9407). Spam recall 0.8589 (0.8299), spam F1 0.8942 (0.8850). Scam recall 0.9590 (0.9616).
- **Best binary:** baseline features without class weights, unchanged: macro F1 0.9466.
- Word + character features beat word-only (3-class macro F1 0.9020) and character-only (0.9129). Word-only binary macro F1 0.9315.
- `min_df=1`, larger feature caps (F4: 287,751 features), and wider n-grams (F5) gave no validation gain and took more time. `min_df` had no effect at all (same scores as baseline). No larger search was done.

## 4. Model comparison (validation only)

| View | Model | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | Scam P | Scam R | Scam F1 |
|---|---|---|---|---|---|---|---|---|---|
| 3-class | Day 2 baseline (all train, no weights) | 0.9407 | 0.9408 | 0.9120 | 0.9250 | 0.9403 | 0.9500 | 0.9616 | 0.9558 |
| 3-class | Best features + weights (all train) | 0.9421 | 0.9379 | 0.9203 | 0.9286 | 0.9419 | 0.9532 | 0.9590 | 0.9561 |
| 3-class | **Final: real-only + balanced** | **0.9506** | **0.9443** | **0.9293** | **0.9365** | **0.9504** | **0.9529** | **0.9695** | **0.9611** |
| Binary | Day 2 baseline (all train) | 0.9468 | 0.9462 | 0.9470 | 0.9466 | 0.9469 | 0.9559 | 0.9451 | 0.9505 |
| Binary | **Final: real-only** | **0.9581** | **0.9582** | **0.9575** | **0.9578** | **0.9581** | **0.9576** | **0.9651** | **0.9614** |

Final 3-class per-class validation:

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| safe | 0.9549 | 0.9472 | 0.9510 | 738 |
| spam | 0.9251 | 0.8714 | 0.8974 | 241 |
| scam | 0.9529 | 0.9695 | 0.9611 | 1,147 |

3-class confusion matrix (rows = true safe/spam/scam, columns = predicted): `[[699, 4, 35], [11, 210, 20], [22, 13, 1112]]`.

Final binary per-class validation: not_scam P 0.9588, R 0.9499, F1 0.9543 (979); scam P 0.9576, R 0.9651, F1 0.9614 (1,147). Confusion matrix `[[930, 49], [40, 1107]]`.

Interpretation: the final models catch more scams (3-class recall 0.9616 → 0.9695 on validation) and raise accuracy. The binary final model reduces missed scams to 40 of 1,147 and false alarms to 49 of 979 on validation. Both final models were chosen and evaluated on validation only. Their performance on the official test set is not known yet.

## 5. Training-origin findings (validation only)

Same features and classifiers, each variant fitted on its own rows (`docs/experiments_day3.md` §3):

| View | all_train (44,130) | real_only (17,003) | written_or_translated (27,127) |
|---|---|---|---|
| 3-class macro F1 | 0.9250 | **0.9365** | 0.6031 |
| 3-class scam recall | 0.9616 | **0.9756** | 0.8134 |
| Binary macro F1 | 0.9466 | **0.9578** | 0.7863 |
| Binary scam recall | 0.9451 | **0.9651** | 0.7951 |

Excluding AI-written and translated training rows improved validation performance for both views, independent of the old test results. Training on synthetic/translated rows only was much worse. The final models therefore use the 17,003 real training rows only. This increases the risk of overfitting to fewer examples, so the separate test evaluation later matters.

## 6. Explainability findings

Modules: `src/verity/explanation/linear.py` (linear feature contributions) and `src/verity/explanation/rules.py` (deterministic indicators). Demo: `reports/day3/explainability_demo.md`; checked on validation examples only.

- **Exact score decomposition works.** For a linear model, the decision score is `intercept + sum(feature value x coefficient)`. The module returns the largest positive and negative contributions to the predicted class; the check `score_matches_signed_sum` passed for every demo case and in unit tests.
- **Readable word evidence is practical.** Examples from the demo: a caught scam was pushed toward scam by `card` (+0.156), `bank` (+0.154), `account` (+0.139), `your` (+0.108), `login` (+0.108), `url` (+0.101); a safe work email was pushed toward safe by `the company` (+0.205) and `booking` (+0.057). Character n-grams contribute but are hard to read, so show word features first.
- **Global word patterns per class are sensible.** Scam pushes toward: `card`, `bank`, `url`, `your`, `fund`, `alert`, `pay`, `account`, `kindly`. Safe pushes toward: `the company`, `verification code`, `links`, `booking`, `questions`. Binary scam pushes toward: `your`, `url`, `card`, `bank`, `alert`, `pay`, `account`.
- **The evidence shows limits.** The false positive vaccination SMS was pushed to scam by `https`, `url`, `dear`, `you have`. A missed scam was pushed to safe by generic polite phrases (`are currently`, `apologies for`, `we will`). These are word patterns, not understanding.
- **Rules and model evidence are different things and must stay separate.** In the demo, the caught scam had link/finance/credential/impersonation rule matches; the missed scam and the safe email had no rule matches; the false alarm had only a link rule. Rules are transparent but can be absent or misleading; model evidence is data-driven but can reflect dataset quirks.
- **Interface guidance:** show model word evidence and rule observations in separate labelled blocks; do not show linear SVM scores as probabilities (use margins, or calibrate on validation later); phrase evidence as "raised/lowered the model score", never as proof of fraud. Note that `verification code` pushes toward safe (legitimate OTP messages) while the rule "credential request" warns; the interface must show both without contradiction.

## 7. Amharic research progress

Full detail: `docs/amharic_strategy.md`.

- **New candidate found:** "Amharic Phishing Dataset for Ethiopian Fintech Context" on Zenodo, DOI `10.5281/zenodo.15300349`, creator Murad Tadesse, published 2025-04-29, version 1.0. Metadata checked against the Zenodo API: license **CC BY 4.0**, open access, one file `amharic_phishing.csv` (428,137 bytes), 2,540 Amharic SMS with binary labels: 1,270 `ham` and 1,270 `spam` (phishing/spam) focused on Ethiopian fintech (TeleBirr, CBE). **The file was not downloaded, and no Amharic model was trained or evaluated.**
- **Caveats:** binary labels only (`spam` mixes phishing and promotion spam), small single-source dataset, no official split (we must make a leakage-safe one), anonymization claim unverified by us.
- **Model candidates:** `Davlan/afro-xlmr-mini` (117M) or `afro-xlmr-base` (270M), `castorini/afriberta_small` (97M) or `afriberta_base` (111M), `rasyosef/bert-small-amharic` (about 25.7M), `FacebookAI/xlm-roberta-base` (about 280M). A TF-IDF + linear SVM with character n-grams is the fast CPU baseline.
- **Feasibility:** on 8 CPU cores, about 16 GB RAM, no confirmed GPU: TF-IDF baseline on 2,540 messages takes seconds to minutes; fine-tuning a 100M–270M transformer on CPU fits in memory but is likely slow, so time one epoch first. No functionality is claimed until implemented and evaluated.

## 8. Tests performed

- `python -m unittest discover -s tests` → **27 tests, all pass**. New Day 3 tests cover: rule indicators, exact linear explanation for 3-class and binary, `class_weight` pass-through, unique feature configs, baseline config equals Day 2 defaults, development loader has no test split, and Day 3 scripts contain no call that loads the test split.
- Feature experiments: 24 runs completed, exit 0 (about 14 minutes on CPU).
- Origin experiment: completed, exit 0 (about 4 minutes).
- Final selection and save: completed, exit 0; final validation metrics computed.
- Explainability demo: ran on 4 validation examples; score check passed for all.
- Notebook/README: not changed (no need).

## 9. Known limitations

- **No Day 3 test metrics.** Validation is 2,126 real messages; differences of 0.01 macro F1 are small and may not hold on the frozen test set. The final models have not been evaluated there.
- **Final models train on real-only data (17,003 rows)**, about 39% of the original training set. More overfitting risk; test evaluation is needed before any strong claim.
- **Fixed classifier settings:** only the Day 2 selected Linear SVM settings were used; C was not retuned after feature weighting. This keeps the comparison clean but is not a full search.
- **Small `spam` class** (241 validation rows) makes spam scores noisy.
- **Label noise and shortcuts:** some scam emails include unrelated appended text; safe email is older than scam email; source and age patterns can be learned. Dataset limitations from Day 1 remain.
- **Rules are English-only patterns.** No Amharic rules; rules can miss scams (FNs had none) and give no proof.
- **Linear SVM scores are not calibrated probabilities.** Interface must not show them as percentages yet.
- **Text normalization is outside the saved pipeline.** Inference must call `normalize_text(text, "en")` first.
- **Amharic:** candidate dataset metadata only; nothing verified or trained.

## 10. Recommended Day 4 plan

1. **Keep the English test set frozen.** No English test evaluation unless the user explicitly approves one later.
2. **Amharic experimental track (first real Amharic work):**
   - Verify and download the Zenodo dataset (pin file hash), confirm text is Amharic, check quality, duplicates, and label noise; add its registry entry with verified counts.
   - Build a leakage-safe split (deduplicate, near-duplicate check, fixed train/validation; keep a held-out test untouched until one final approved evaluation).
   - Run a character/word TF-IDF + linear baseline on Amharic as the experimental first result.
   - Time a small transformer (AfroXLMR-mini or AfriBERTa-small) on CPU before promising full fine-tuning; try a short fine-tune only if the timing is practical.
   - Report everything as **experimental binary ham vs spam**, never as full Amharic support, and never mix with English numbers.
3. **English optional improvement (validation only):** probability calibration for the final models (Platt/isotonic fitted on validation) for interface confidence; inspect a few hard validation errors after real-only training. Keep choices on validation.
4. **Prepare Day 5/6 foundations:** map message families to scam categories only where validation counts are large enough; define the analysis service contract using `normalize_text` + final pipelines + rules + linear explanations.
5. **Do not move to the UI until the Amharic experiment scope and category mapping are approved.**

Waiting for review before Day 4.
