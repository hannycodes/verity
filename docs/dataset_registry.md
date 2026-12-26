# Dataset Registry

This register lists every dataset that Verity uses. We add an entry only after we verify the source ourselves. Row counts below were computed with pandas from the downloaded files on 2026-12-26, not copied from the dataset card.

## Registered datasets

| ID | Language | Task | Labeled messages | License | Used for | Status |
|---|---|---|---|---|---|---|
| `scam_shield_sms` | English | Safe / spam / scam classification | 48,382 | CC BY 4.0 | Training, validation, test | Verified, downloaded |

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

**Split integrity:** The splits come from the dataset authors. We did not change them. Our EDA checks exact duplicates within and across splits.

## Investigated but not registered

| Source | Language | Why not used |
|---|---|---|
| Addis Ababa University thesis, "Content Based Multi-Class Amharic SMS Classification" (Alem Tedla, 2023) | Amharic | Trains on 1,844 labeled messages, but no public download was found. Contact the author if needed. |
| `israel/AfriGuard` (Hugging Face) | Amharic | AI safety scenarios, not scam messages. Wrong task. |
| `electricsheepafrica/africa-phishing-dataset` (Hugging Face) | Amharic / English | Tabular flags only, no message text, synthetic metadata inventory. Not usable for text training. |
| `Afrieval/AfriScam` (Hugging Face) | English, Swahili | 123 rows, Kenya and Nigeria. Too small for training. Candidate external test set later. |
| `M-Arjun/SpamShield-Datasets` (Hugging Face) | 23 languages | No Amharic. Generic spam labels. |
