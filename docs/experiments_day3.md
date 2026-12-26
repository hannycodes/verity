# Day 3 Experiments — Configuration and Results Record

All Day 3 work uses **train for fitting and validation for comparison only**. The official test split was not loaded by any Day 3 script. The Day 2 test results stay unchanged and historical.

Artifacts: `reports/day3/feature_experiments.json`, `reports/day3/feature_experiments.csv`, `reports/day3/origin_experiment.json`, `reports/day3/origin_experiment.csv`, `reports/day3/final_model_selection.json`.

Validation split: 2,126 real messages (safe 738, spam 241, scam 1,147).

## 1. Fixed settings for the feature experiments

- Classifiers fixed to the Day 2 selected linear SVM settings: 3-class `LinearSVC(C=1.0)`, binary `LinearSVC(C=0.25)`. Only features and class weights changed.
- Selection target: validation macro F1. Scam precision/recall are checked for every row.
- All configurations use normalized text (`normalize_text(text, "en")`: NFKC, zero-width removal, lowercase, whitespace collapse).

| ID | Configuration | Word features | Char features | min_df | Features after fit | Vectorize time (s) |
|---|---|---|---|---|---|---|
| F0_baseline | Day 2 baseline | word 1-2 grams, max 30,000 | char_wb 3-5 grams, max 150,000 | 2 | 180,000 | 60.9 |
| F1_word_only | No character features | word 1-2, max 30,000 | none | 2 | 30,000 | 19.7 |
| F2_char_only | No word features | none | char_wb 3-5, max 150,000 | 2 | 150,000 | 65.5 |
| F3_min_df_1 | Keep rare terms | word 1-2, max 30,000 | char_wb 3-5, max 150,000 | 1 | 180,000 | 87.3 |
| F4_more_features | Larger feature caps | word 1-2, max 50,000 | char_wb 3-5, max 300,000 | 2 | 287,751 | 91.2 |
| F5_wider_ngrams | Wider n-gram ranges | word 1-3, max 30,000 | char_wb 3-6, max 200,000 | 2 | 230,000 | 129.4 |

`sublinear_tf=True`, L2 normalization, dtype float32 in all cases. Class weights tried: none and `balanced`.

## 2. Feature experiment results (validation)

### 3-class (safe / spam / scam)

| Config | Class weight | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | Scam precision | Scam recall | Scam F1 |
|---|---|---|---|---|---|---|---|---|---|
| F0_baseline | none (Day 2 baseline) | 0.9407 | 0.9408 | 0.9120 | 0.9250 | 0.9403 | 0.9500 | 0.9616 | 0.9558 |
| F0_baseline | balanced | 0.9421 | 0.9379 | 0.9203 | **0.9286** | 0.9419 | 0.9532 | 0.9590 | 0.9561 |
| F1_word_only | none | 0.9196 | 0.9190 | 0.8890 | 0.9020 | 0.9192 | 0.9437 | 0.9355 | 0.9396 |
| F1_word_only | balanced | 0.9196 | 0.9126 | 0.8947 | 0.9026 | 0.9194 | 0.9476 | 0.9303 | 0.9388 |
| F2_char_only | none | 0.9327 | 0.9335 | 0.8971 | 0.9129 | 0.9321 | 0.9465 | 0.9555 | 0.9510 |
| F2_char_only | balanced | 0.9346 | 0.9318 | 0.9093 | 0.9195 | 0.9344 | 0.9519 | 0.9494 | 0.9507 |
| F3_min_df_1 | none | 0.9407 | 0.9408 | 0.9120 | 0.9250 | 0.9403 | 0.9500 | 0.9616 | 0.9558 |
| F3_min_df_1 | balanced | 0.9421 | 0.9379 | 0.9193 | 0.9280 | 0.9419 | 0.9524 | 0.9599 | 0.9561 |
| F4_more_features | none | 0.9398 | 0.9399 | 0.9083 | 0.9224 | 0.9393 | 0.9492 | 0.9616 | 0.9554 |
| F4_more_features | balanced | 0.9421 | 0.9379 | 0.9183 | 0.9274 | 0.9419 | 0.9524 | 0.9599 | 0.9561 |
| F5_wider_ngrams | none | 0.9389 | 0.9388 | 0.9108 | 0.9235 | 0.9385 | 0.9515 | 0.9582 | 0.9548 |
| F5_wider_ngrams | balanced | 0.9384 | 0.9325 | 0.9146 | 0.9229 | 0.9381 | 0.9514 | 0.9555 | 0.9535 |

Best: **F0_baseline with balanced class weights**, macro F1 0.9286 (vs 0.9250 Day 2 baseline). The gain comes from spam recall (0.830 → 0.859) and spam F1 (0.885 → 0.894). Scam recall changes from 0.9616 to 0.9590. Accuracy rises from 0.9407 to 0.9421.

### Binary (scam vs not_scam)

| Config | Class weight | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | Scam precision | Scam recall | Scam F1 |
|---|---|---|---|---|---|---|---|---|---|
| F0_baseline | none (Day 2 baseline) | 0.9468 | 0.9462 | 0.9470 | **0.9466** | 0.9469 | 0.9559 | 0.9451 | 0.9505 |
| F0_baseline | balanced | 0.9464 | 0.9459 | 0.9463 | 0.9461 | 0.9464 | 0.9527 | 0.9477 | 0.9502 |
| F1_word_only | none | 0.9318 | 0.9309 | 0.9324 | 0.9315 | 0.9319 | 0.9473 | 0.9250 | 0.9360 |
| F1_word_only | balanced | 0.9318 | 0.9309 | 0.9324 | 0.9315 | 0.9319 | 0.9473 | 0.9250 | 0.9360 |
| F2_char_only | none | 0.9389 | 0.9382 | 0.9389 | 0.9385 | 0.9389 | 0.9480 | 0.9381 | 0.9430 |
| F2_char_only | balanced | 0.9407 | 0.9402 | 0.9406 | 0.9404 | 0.9407 | 0.9474 | 0.9425 | 0.9449 |
| F3_min_df_1 | none | 0.9468 | 0.9462 | 0.9470 | 0.9466 | 0.9469 | 0.9559 | 0.9451 | 0.9505 |
| F3_min_df_1 | balanced | 0.9464 | 0.9458 | 0.9463 | 0.9461 | 0.9464 | 0.9535 | 0.9468 | 0.9501 |
| F4_more_features | none | 0.9464 | 0.9458 | 0.9464 | 0.9461 | 0.9464 | 0.9543 | 0.9459 | 0.9501 |
| F4_more_features | balanced | 0.9464 | 0.9459 | 0.9463 | 0.9461 | 0.9464 | 0.9527 | 0.9477 | 0.9502 |
| F5_wider_ngrams | none | 0.9464 | 0.9457 | 0.9465 | 0.9461 | 0.9464 | 0.9551 | 0.9451 | 0.9500 |
| F5_wider_ngrams | balanced | 0.9464 | 0.9458 | 0.9463 | 0.9461 | 0.9464 | 0.9535 | 0.9468 | 0.9501 |

Best: **F0_baseline with no class weights** (same as Day 2 baseline), macro F1 0.9466. No feature change improved the binary model. Balanced weights change spam/safe handling slightly inside not_scam but do not improve macro F1.

Observations:
- Word and character features together beat either block alone, for both views. Word-only is the weakest.
- `min_df=1` and larger feature caps add time and no meaningful validation gain.
- Wider n-grams (word 1-3, char 3-6) add time and no gain.

## 3. Training-origin experiment (validation only)

Configuration: F0_baseline features, no class weights, 3-class `LinearSVC(C=1.0)`, binary `LinearSVC(C=0.25)`. Each variant fits its own vectorizer and classifiers on its own rows only. Selection rule: highest validation macro F1 (tie-break: scam F1, then more rows).

| View | Training rows | Rows | Accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | Scam precision | Scam recall | Scam F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| 3-class | all_train | 44,130 | 0.9407 | 0.9408 | 0.9120 | 0.9250 | 0.9403 | 0.9500 | 0.9616 | 0.9558 |
| 3-class | **real_only** | 17,003 | 0.9511 | 0.9510 | 0.9240 | **0.9365** | 0.9507 | 0.9491 | 0.9756 | 0.9622 |
| 3-class | written_or_translated | 27,127 | 0.7220 | 0.7361 | 0.5887 | 0.6031 | 0.7051 | 0.7743 | 0.8134 | 0.7934 |
| Binary | all_train | 44,130 | 0.9468 | 0.9462 | 0.9470 | 0.9466 | 0.9469 | 0.9559 | 0.9451 | 0.9505 |
| Binary | **real_only** | 17,003 | 0.9581 | 0.9582 | 0.9575 | **0.9578** | 0.9581 | 0.9576 | 0.9651 | 0.9614 |
| Binary | written_or_translated | 27,127 | 0.7874 | 0.7860 | 0.7867 | 0.7863 | 0.7875 | 0.8078 | 0.7951 | 0.8014 |

Origin row counts: all_train = real 17,003 + translated 5,228 + written 21,899. real_only = 17,003 real rows. written_or_translated = 27,127 rows.

Conclusion (validation only, independent of the old test numbers): **excluding AI-written and translated rows improved validation performance for both views.** Real-only training gave +0.0115 macro F1 for 3-class and +0.0112 for binary, with higher accuracy and higher scam recall. Training on synthetic/translated rows only transferred poorly.

## 4. Final Day 3 model selection

Rule (documented in `scripts/select_and_save_final.py`):
1. Best features and class weight per view from the feature experiment: validation macro F1.
2. Best training origin per view from the origin experiment: validation macro F1.
3. Refit the chosen configuration on the chosen rows; evaluate on validation; save.

| View | Features | Class weight | Training origin | Rows | Saved model |
|---|---|---|---|---|---|
| 3-class | F0_baseline (word 1-2 + char 3-5) | balanced | real_only | 17,003 | `models/final/final_3class.joblib` |
| Binary | F0_baseline (word 1-2 + char 3-5) | none | real_only | 17,003 | `models/final/final_binary.joblib` |

Final validation results:
- **3-class:** accuracy 0.9506, macro precision 0.9443, macro recall 0.9293, macro F1 0.9365, weighted F1 0.9504.
  - safe: P 0.9549, R 0.9472, F1 0.9510 (738)
  - spam: P 0.9251, R 0.8714, F1 0.8974 (241)
  - scam: P 0.9529, R 0.9695, F1 0.9611 (1,147)
  - confusion matrix (true safe/spam/scam x predicted): `[[699, 4, 35], [11, 210, 20], [22, 13, 1112]]`
- **Binary:** accuracy 0.9581, macro precision 0.9582, macro recall 0.9575, macro F1 0.9578, weighted F1 0.9581.
  - not_scam: P 0.9588, R 0.9499, F1 0.9543 (979)
  - scam: P 0.9576, R 0.9651, F1 0.9614 (1,147)
  - confusion matrix (true not_scam/scam x predicted): `[[930, 49], [40, 1107]]`

No test metrics were computed on Day 3. The models above are selected on validation only. Their test performance is unknown until a later, separately approved evaluation.
