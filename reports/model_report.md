# Verity model report

Generated on 2027-01-02.

## What the model is

A simple **Naive Bayes** spam filter on **word counts** (bag of words).
It counts each word in a message. Then it compares the word counts with the
words seen for each label during training and picks the most likely label.
No TF-IDF and no support vector machine are used.

## Label meanings

| Label | Meaning |
|---|---|
| Safe | A normal or legitimate message (receipts, OTP codes, bank alerts, work mail, personal mail). |
| Spam | An unwanted promotion or advertisement. Not always fraud. |
| Scam | A message that tries to trick you for money, passwords, or personal details. |

For Amharic, the dataset calls normal messages **ham**. Training maps ham to
**Safe** and splits the original **spam** label into **Spam** and **Scam** with
a keyword rule (see `src/verity/amharic/weak_labels.py`). These are rule-based
weak labels, not human scam labels.

## English data cleanup (normal conversation removed)

Rows labelled Safe that are ordinary chat or short greeting/small-talk messages
(for example "how are you") were removed from training and validation. Service
messages and work/personal mail stay as Safe examples.

| Split | Before | Removed (normal conversation) | After |
|---|---:|---:|---:|
| Train | 44,130 | 1,757 | 42,373 |
| Validation | 2,126 | 28 | 2,098 |

The clean copy is saved at `data\processed\scam_shield_sms\english_clean.csv`. The test split is
never loaded, changed, or scored by this script.

## English validation result

Messages: 2,098. Accuracy: **87.8%**.

| Label | Precision | Recall | F1 | Messages |
|---|---|---|---|---|
| safe | 0.880 | 0.820 | 0.849 | 710 |
| spam | 0.713 | 0.826 | 0.765 | 241 |
| scam | 0.915 | 0.924 | 0.920 | 1147 |

The model caught **92.4%** of scam messages in validation.

## Amharic data cleanup (personal chat removed)

Rows labelled ham that are personal chat (for example greetings, lunch plans,
family talk) were removed from training and validation. Service notices (bank
alerts, delivery orders, reminders, receipts) stay as ham examples. The test
split is never loaded or changed by this script.

| Split | Before | Removed (personal chat) | After |
|---|---:|---:|---:|
| Train | 1,069 | 501 | 568 |
| Validation | 233 | 115 | 118 |

The clean copy is saved at `data\processed\amharic_zenodo\amharic_clean_train_val.csv`.

## Amharic validation result

Messages: 118. Accuracy: **84.8%**.

| Label | Precision | Recall | F1 | Messages |
|---|---|---|---|---|
| safe | 1.000 | 1.000 | 1.000 | 2 |
| spam | 0.830 | 0.830 | 0.830 | 53 |
| scam | 0.857 | 0.857 | 0.857 | 63 |

Amharic training labels: train {'spam': 286, 'scam': 244, 'safe': 38};
validation {'scam': 63, 'spam': 53, 'safe': 2}.

The Zenodo dataset has two labels only. The scam and spam labels are split from
the original spam label with a keyword rule, so validation is scored against
these weak labels, not human scam labels. Prize, lottery, and donation wording
alone stays Spam, because many real promotions use those words. After the
cleanup, validation has only 2 safe
messages. The score is not meaningful with so few safe rows.

## Limits

- A label is a warning sign, not proof of fraud.
- The app never shows confidence percentages or probabilities.
- A legitimate message with links can be marked as spam or scam.
- A scam with few common words can be missed.
- Normal greetings in English and Amharic are handled by a small readable small-talk rule.
