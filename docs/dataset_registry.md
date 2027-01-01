# Dataset Registry

This register lists every dataset that Verity uses. We add an entry only after we verify the source ourselves. Row counts below were computed with pandas from the downloaded files on 2026-12-26, not copied from the dataset card.

## Registered datasets

| ID | Language | Task | Labeled messages | License | Used for | Status |
|---|---|---|---|---|---|---|
| `scam_shield_sms` | English | Safe / spam / scam classification | 48,382 | CC BY 4.0 | Training, validation, test | Verified, downloaded |
| `amharic_zenodo` | Amharic | Two source labels (ham / spam); mapped to safe / spam / scam with a keyword rule | 2,540 raw; 1,533 after deduplication | CC BY 4.0 | Training and validation; not for real-world claims | Verified, downloaded, audited |

### `scam_shield_sms`

| Field | Value |
|---|---|
| Name | Scam Shield, version 2.0.0 |
| Repository | https://huggingface.co/datasets/rasheq/scam-shield-sms |
| Source pipeline | https://github.com/Mohamedrasheq/scam-shield |
| Pinned revision | `596ea9aab799041e8629e77b22e43909c008bc36` (last modified 2026-12-01) |
| License | CC BY 4.0 (each original source keeps its own license) |
| Local path | `data/raw/scam_shield_sms/` (git-ignored) |
| Download command | `python scripts/download_datasets.py` |

**Files (SHA-256 verified by the download script):**

| File | Bytes | SHA-256 |
|---|---|---|
| `train.csv` | 13,617,117 | `d4e2600013d8d42539c31329484891d4c598fb4c5c2e648bfa7a7402d9240250` |
| `val.csv` | 769,876 | `87aa542c8bc1f487788c75821c18c2ca13c5751c5906e2891772d0d1b45c4af9` |
| `test.csv` | 744,379 | `6cd0f4c8720e75f48ca3abbccd03237d33d9490665838c4dc8b6b81aafabd903` |
| `README.md` | 5,784 | `fea33b9d7a12b7c49c5daa3ccb8f7d44e973a2ba6814ecf05a73f34a484fdf79` |

**Columns:** `text`, `label` (safe, spam, scam), `family` (message type, e.g. delivery, bank_account), `channel` (sms, chat, email), `origin` (real, translated, written), `source`.

**Verified counts (pandas, 2026-12-26):**

| Split | Rows | Safe | Spam | Scam | Exact duplicate texts | Empty texts |
|---|---|---|---|---|---|---|
| train | 44,130 | 18,343 | 4,247 | 21,540 | 0 | 0 |
| val | 2,126 | 738 | 241 | 1,147 | 0 | 0 |
| test | 2,126 | 740 | 240 | 1,146 | 0 | 0 |

**Origin in each split (verified):**

| Split | real | translated | written (AI) |
|---|---|---|---|
| train | 17,003 | 5,228 | 21,899 |
| val | 2,126 | 0 | 0 |
| test | 2,126 | 0 | 0 |

**Train sources (verified):** written 13,046; imc2025 7,464; imc2025_translated 5,228; synthetic_safe 4,912; mishra_soni 4,073; synthetic_v2 3,941; enron 3,030; nazario 1,516; ncsu 920.

**Test sources (verified):** imc2025 933; mishra_soni 510; enron 379; nazario 189; ncsu 115.

**Test channels (verified):** sms 1,558; email 568.

**Provenance (from the dataset card and its pipeline code):**
1. Original public sources: IMC 2025 smishing reports and their English translations, Mishra & Soni SMS phishing dataset, NCSU SMS phishing releases, Nazario phishing corpus, Enron-Spam.
2. Authors cleaned text, masked phone numbers, emails, long numbers, and links (links keep only the domain; about 30% appear as `<URL>`).
3. Authors removed exact, template, and near-duplicate messages. Template twins stay in the same split.
4. Authors added AI-written messages ("written" origin) to cover channels and situations the public sources lack.
5. Validation and test sets use real messages only.

**Known limitations (from the dataset card; check during modeling):**
- No real chat messages in validation or test; chat appears in train from written examples only.
- Safe SMS in validation/test are mostly personal messages from Mishra & Soni (around 2010–2012). Real service SMS are few.
- Safe emails come from Enron (2000–2002), while phishing emails are from 2015–2025. The age difference may create an easy shortcut.
- Some IMC "scam" reports are real bank or phone-company messages that users reported because a scammer was involved.
- IMC links are always `<URL>`.
- About half of train is written or translated. Test performance on real messages may differ a lot from training performance.

**Split integrity:** The splits come from the dataset authors. We did not change them. Our EDA checks exact duplicates within and across splits. For modeling, normal conversation rows (ordinary chat and short greetings) are removed from train and validation only, and the cleaned copy is saved under `data/processed/scam_shield_sms/`. For Amharic, personal chat ham rows are removed from train and validation only (only service notices stay), and the cleaned copy is saved under `data/processed/amharic_zenodo/amharic_clean_train_val.csv`. The test split is never loaded by the training script. See `reports/model_report.md`.

### `amharic_zenodo`

| Field | Value |
|---|---|
| Name | Amharic Phishing Dataset for Ethiopian Fintech Context |
| Creator | Murad Tadesse (Addis Ababa University) |
| Record | https://zenodo.org/records/15300349 (record id 15300349) |
| DOI | `10.5281/zenodo.15300349` (concept DOI `10.5281/zenodo.15300348`) |
| Published / version | 2025-04-29, version 1.0 |
| License | CC BY 4.0 (checked in the Zenodo API record and our stored record copy) |
| Local raw path | `data/raw/amharic_zenodo/` (git-ignored; file kept unchanged) |
| Local cleaned path | `data/processed/amharic_zenodo/amharic_cleaned.csv` (git-ignored) |
| Local split path | `data/splits/amharic_zenodo/amharic_split.csv` |
| Download command | `python scripts/download_amharic.py` |
| Clean and split command | `python scripts/run_amharic_dataset.py` |
| Model training command | `python scripts/train_simple_models.py` |

**File (verified against Zenodo ``md5:62aa89d572eb9b7df8e0c329844c26fe``):**

| File | Bytes | SHA-256 | MD5 |
|---|---|---|---|
| `amharic_phishing.csv` | 428,137 | `1999d954f206ac68f5f32f20c60a78a579cd35f173a29e28813939994085ac5a` | `62aa89d572eb9b7df8e0c329844c26fe` |

The record and file metadata are stored with the raw file (`zenodo_record.json`, `download_manifest.json`). Encoding is UTF-8 without BOM. Columns are `label,message`.

**Verified counts (pandas):**

| Stage | Rows | ham | spam | Notes |
|---|---|---|---|---|
| Raw file | 2,540 | 1,270 | 1,270 | No empty messages; 0 label conflicts on normalized text |
| After deduplication | 1,533 | 773 | 760 | 1,007 duplicate rows removed (ham 497, spam 510) |
| Groups (related messages) | 996 groups | - | - | Largest group 5; 900 rows are in multi-message groups; 0 mixed-label groups |
| Train split | 1,069 | 539 | 530 | 702 groups (70.0% target) |
| Validation split | 233 | 117 | 116 | 143 groups (15.0% target) |
| Test split | 231 | 117 | 114 | 151 groups (15.0% target) |

**Provenance (record description):** The record says the 2,540 SMS were "collected from anonymized real user messages, social media incidents, and institutional security teams" for the Ethiopian fintech context, with PII anonymized, under the QuantumShield framework. The record gives **no collection method, dates, annotator process, or consent details**.

**What our audit found:**
- 1,007 of 2,540 rows (39.6%) are exact duplicate messages. 633 messages are singleton groups and 356 groups hold 2-5 related messages.
- 342 of 773 ham messages (44.2%) use slash gender variants (for example `አደርክ/ሽ`). Spam templates repeat official-style announcements; many domains look generated, with many unusual endings (`net`, `info`, `online`, `xyz`, `.apk`, `site`).
- Very strong shortcuts: ham median 31 characters, spam median 115; spam has links in 52.5% of messages, ham in 1.0%. A single length rule (spam if >= 66 characters) scored accuracy 0.9048 on test.
- Labels are one bucket: `spam` mixes phishing, promotions, institutional announcements, and even warning posts ("this post is fake, do not click the link"); `ham` includes real-looking service messages (taxi arrival, page errors, payment receipts).
- All related-message groups are single-label; the maximum similarity between a ham and a spam message is 0.408. The two classes are separated by wording, length, and format, not by borderline cases.
- 1,523 of 1,533 messages use Ethiopic script; 10 spam messages are Latin-only. 414 URL mentions, 279 distinct domains (top: `alphagenuine.com` 9 mentions; many lookalike domains).
- The pattern of exact 4x repeats, slash gender variants, and generated-looking domains is consistent with templated or synthetic generation. We cannot prove the origin; it does not look like natural collected SMS.

**Training cleanup and labels:** 501 train and 115 validation ham rows are personal chat and are removed. After cleanup: train 568 (38 ham / 530 spam); validation 118 (2 ham / 116 spam). ham maps to safe. The spam rows are split into spam and scam with the keyword rule in `src/verity/amharic/weak_labels.py` (train 568 and validation 118 still). Prize, lottery, and donation wording alone stays spam. Validation has only 2 safe rows, so accuracy is not meaningful. Test stays unchanged (231 rows).

**Known limitations:** the source has binary labels only; the spam/scam split is a keyword rule, not human scam labels; single source; unknown methodology; heavy duplication and templating; length and link shortcuts; label-scope noise in both classes; tiny split sizes (118 validation after cleanup, 231 test). **Use only for internal pipeline experiments.** Do not present results as real-world Amharic scam detection. Full numbers: `docs/final_report.md`, `reports/model_report.md`.

## Investigated but not registered

| Source | Language | Why not used |
|---|---|---|
| Addis Ababa University thesis, "Content Based Multi-Class Amharic SMS Classification" (Alem Tedla, 2023) | Amharic | Trains on 1,844 labeled messages, but no public download was found. Contact the author if needed. |
| `israel/AfriGuard` (Hugging Face) | Amharic | AI safety scenarios, not scam messages. Wrong task. |
| `electricsheepafrica/africa-phishing-dataset` (Hugging Face) | Amharic / English | Tabular flags only, no message text, synthetic metadata inventory. Not usable for text training. |
| `Afrieval/AfriScam` (Hugging Face) | English, Swahili | 123 rows, Kenya and Nigeria. Too small for training. Candidate external test set later. |
| `M-Arjun/SpamShield-Datasets` (Hugging Face) | 23 languages | No Amharic. Generic spam labels. |
