# Amharic Strategy (Experimental Language)

Scope: Amharic is a **secondary, experimental** language. English is the primary language. Afaan Oromo is not in scope.

## Short answer

The Zenodo candidate dataset was downloaded, hash-verified, audited, deduplicated, grouped, split, and used for a small **experimental** model. It is **not suitable as evidence of real-world Amharic scam detection**. In the app, the experimental model (Not spam / Spam) is exposed **only** with always-on experimental warnings and a `needs_review` status.

Key facts (all dataset-internal; see `docs/final_report.md` and `reports/model_report.md`):

- Raw file: 2,540 rows (1,270 ham / 1,270 spam). After removing exact duplicates: 1,533 messages (773 ham / 760 spam).
- A single length rule scored 0.9048 accuracy on the test split in the earlier experiment. The current Naive Bayes model on word counts scores 0.9785 accuracy on validation. The gain is real on this split but small in evidence terms.
- Heavy templating, class-separated wording, unknown collection method, and label-scope problems (spam includes warnings and official broadcasts; ham includes real service messages) limit what the score means.
- Recommendation: keep the dataset as an internal feasibility benchmark only. Do not train a transformer on it, and do not cite its scores as real-world scam detection performance. Next step for a real Amharic model is consented collection of real labeled messages (plan below).

## Discovery history

### Days 1-2

No public labeled Amharic scam/smishing message dataset was found in the first search. Closest research work: Addis Ababa University thesis (Alem Tedla, 2023), 1,844 labeled Amharic SMS (ham / spam / smishing). Our check confirmed the thesis PDF is the only file in the AAU record; the dataset itself is not publicly downloadable.

Other sources checked and rejected: `israel/AfriGuard` (AI-safety scenarios, not scam messages); `electricsheepafrica/africa-phishing-dataset` (table flags only, no text); ETH_FAKE and Amharic news datasets (different task).

### Candidate found

Zenodo record "Amharic Phishing Dataset for Ethiopian Fintech Context", DOI `10.5281/zenodo.15300349`, CC BY 4.0. Metadata was checked on 2026-12-26 before download.

## Verified dataset

| Field | Verified value |
|---|---|
| Title | Amharic Phishing Dataset for Ethiopian Fintech Context |
| Creator | Murad Tadesse (Addis Ababa University) |
| Source | Zenodo, DOI `10.5281/zenodo.15300349` (concept DOI `10.5281/zenodo.15300348`) |
| Published / version | 2025-04-29, version 1.0 |
| License | CC BY 4.0 (checked in the Zenodo API record and stored record copy) |
| Access | Open; one file `amharic_phishing.csv` (428,137 bytes) |
| SHA-256 | `1999d954f206ac68f5f32f20c60a78a579cd35f173a29e28813939994085ac5a` |
| MD5 (Zenodo checksum) | `62aa89d572eb9b7df8e0c329844c26fe` |
| Encoding / columns | UTF-8, no BOM; `label,message` |
| Raw rows | 2,540 (ham 1,270 / spam 1,270); no empty messages |
| Raw path | `data/raw/amharic_zenodo/` (untouched; git-ignored) |
| Cleaned path | `data/processed/amharic_zenodo/amharic_cleaned.csv` (git-ignored) |
| Split path | `data/splits/amharic_zenodo/amharic_split.csv` |
| Reproduce | `python scripts/download_amharic.py`, then `scripts/run_amharic_dataset.py`, then `scripts/train_simple_models.py` |

Record description (quoted): the SMS were "collected from anonymized real user messages, social media incidents, and institutional security teams" for the Ethiopian fintech context, with PII anonymized, under the QuantumShield framework. The record gives no collection dates, method details, annotator process, or consent details.

## Audit findings

**Cleaning.** 1,007 of 2,540 rows (39.6%) are exact duplicate messages. After deduplication: 1,533 messages (773 ham / 760 spam). No label conflicts.

**Related messages.** Grouping by masked template key and char n-gram similarity >= 0.65 (text only, no labels) gives 996 groups: 633 singleton, 202 pairs, 152 triples, 5 groups of 4, 4 groups of 5. 900 messages (58.7%) are in multi-message groups. All groups are single-label. 342 of 773 ham messages (44.2%) use slash gender variants (`አደርክ/ሽ` style).

**Class balance and length.** Exactly 1,270 / 1,270 raw; 773 / 760 cleaned. Ham median 31 characters (max 164); spam median 115 (min 45, max 246).

**URLs and domains.** Cleaned messages with any URL/domain: ham 8 (1.0%), spam 399 (52.5%). Explicit `http`/`www`: ham 6, spam 394. 414 URL mentions, 279 distinct domains. Top domains: `alphagenuine.com` (9), then many 3-mention lookalike domains (`secure-billing-portal.com`, `password-reset-service.net`, `apple-icloud-upgrade.info`, `neaea-gov-et-result.org`, `telegram-update-v9.apk-download.site`). Common endings: `com` 145, `net` 74, `org` 57, `info` 32, `online` 22, `et` 20, `xyz` 17, `apk` 10.

**Script.** 1,523 of 1,533 messages use Ethiopic script; 10 spam messages are Latin-only. Ham is 100% Ethiopic.

**Split and leakage.** Whole groups split 70/15/15, stratified by label, seed 42: train 1,069 (539 ham / 530 spam, 702 groups); validation 233 (117 / 116, 143 groups); test 231 (117 / 114, 151 groups). Duplicate-text, template-key, and group overlap across splits are all zero; cross-split related pairs at or above 0.65 are zero (maximum cross-split similarity 0.6478). Lower similarity bands still cross splits (see `reports/model_report.md`).

**Training cleanup.** Most ham rows are personal chat. For modeling, 501 train and 115 validation ham rows (greetings, lunch plans, family talk) are removed; only service notices stay as ham. After cleanup: train 568 (38 ham / 530 spam); validation 118 (2 ham / 116 spam). The test split is unchanged. Validation has only 2 ham rows, so the accuracy score is not meaningful.

**Label scope.** The `spam` label mixes phishing, promotions, institutional announcements, and even warning posts ("this post is fake, do not click the link", #ScamAlert). The `ham` label includes real-looking service messages (taxi arrival, page errors, school payment receipt, blood donation appeal). There are no long legitimate service messages in the same format as the spam messages. Maximum cross-label similarity is 0.408, so the classes never overlap in wording or template.

**Likely synthetic/template origin.** Exact copies repeated up to 4 times, slash gender variants, repeated institutional announcement templates, and generated-looking domains together do not look like natural collected SMS. The record does not state that the data is synthetic, and we cannot prove its origin. See the raw records in `data/raw/amharic_zenodo/`.

## Model candidates (no transformer trained)

| Model | Parameters | Amharic coverage | Decision |
|---|---|---|---|
| Naive Bayes on word counts | - | Amharic words counted as tokens | Used. Experimental only. |
| `Davlan/afro-xlmr-mini` / `base` | 117M / 270M | Yes | Not trained. Baseline and data-quality concerns do not justify it. |
| `castorini/afriberta_small` / `base` | 97M / 111M | Yes | Not trained. Same reason. |
| `rasyosef/bert-small-amharic` | ~25.7M | Amharic-only | Not trained. Same reason. |
| `FacebookAI/xlm-roberta-base` | ~280M | Yes | Not trained. Same reason. |

## Collection checklist for trustworthy Amharic data

1. **Collect real messages with consent.**
   - What: scam messages received by volunteers (students, staff, community groups), plus genuine messages on the same topics (bank alerts, OTPs, promotions, personal messages). Public scam-awareness posts from Ethiopian banks, telecoms, and media can add scam examples.
   - Goal: 2,000+ unique messages, with at least 500 legitimate service messages (bank and telecom notices) and 500 scam messages. Do not mix in the Zenodo file.
2. **Redact personal data before storage.** Replace phone numbers, account numbers, names, and links. Keep a mapping only if the owner agrees.
3. **Write the annotation guide.** Labels: `legitimate`, `spam/promotion`, `scam`. Add a scam category where it applies: phishing, fake job, investment, impersonation, giveaway. Legitimate bank and telecom notices must be labeled `legitimate`, not `spam`. Give one clear example of each label.
4. **Annotate with native speakers.** Two annotators per message, one adjudicator for disagreements. Record agreement (Cohen's kappa) in the report.
5. **Split by sender and template.** Group related messages before splitting (70/15/15, stratified by label). No group may cross train, validation, and test. Check for template overlap as in our audit.
6. **Keep synthetic data separate.** Any translated or AI-written Amharic messages go to training only, and reports must name them.
7. **Retrain and report honestly.** Train the Amharic model on the new training split. Report results per label, with the number of labeled messages, and keep them separate from English numbers.

### Data sizes

| Messages (unique, labeled) | Use |
|---|---|
| 150-300 | Proof-of-concept test set only. Not enough to train or to remove the warning. |
| 500-1,000 | First honest evaluation. May train an experimental model, warning stays on. |
| 2,000+ | Full training and validation. Required before removing the experimental warning. |

### How we validate before removing the experimental warning

All gates below must pass on held-out real messages. They are targets for the future model, not current results.

1. **Data quality:** 2,000+ unique messages, 70/15/15 grouped split, zero template/group overlap across splits, Cohen's kappa >= 0.70 between annotators.
2. **Model score:** scam detection F1 >= 0.85 and recall >= 0.85 on the held-out test set, with a 95% confidence interval. The model must beat the length-only baseline by at least 5 F1 points.
3. **No template shortcut:** check that errors are not driven by a single length, URL, or phrasing rule. Report the top false positives and false negatives.
4. **Human review:** a native speaker reviews a sample of 100 test messages and confirms most scam predictions are correct. Legitimate bank and telecom notices must not be marked as scam.
5. **App check:** test the app with the new model on fresh messages, confirm no crash, and confirm results appear without the experimental warning only after gates 1-4 pass.

## Evaluation rules for Amharic

- Any Amharic result is marked **experimental** and shows the number of labeled messages used.
- Numbers computed on the Zenodo candidate file are **dataset-internal** only. They must never be shown as evidence of real-world Amharic scam detection, and they stay separate from English numbers.
- Two honest experiment types for the future:
  - **Zero-shot:** an English-trained multilingual model is tested on Amharic messages. This tests transfer, not Amharic training.
  - **Amharic-trained:** a model trained on Amharic data and tested on held-out Amharic messages that are not template copies of training messages.
- The application must say clearly when a language has no trustworthy trained model. At present English is the only language with usable models; Amharic remains experimental.
