# Amharic Strategy (Experimental Language)

Scope: Amharic is a **secondary, experimental** language. English is the primary language. Afaan Oromo is not in scope.

## What we found during discovery

| Check | Result |
|---|---|
| Public labeled Amharic scam or smishing message dataset | Not found on Hugging Face, GitHub, or web search (December 2026). |
| Closest research work | Addis Ababa University thesis (Alem Tedla, 2023): 1,844 labeled Amharic SMS (ham / spam / smishing). No public download link was found. |
| `israel/AfriGuard` | Amharic AI-safety scenarios. Not scam messages. |
| `electricsheepafrica/africa-phishing-dataset` | Metadata flags only, no message text. Not usable. |
| Pretrained models that cover Amharic | XLM-R-base; AfroXLMR-base (`Davlan/afro-xlmr-base`); AfriBERTa; EthioLLM. |

**Conclusion:** there is not enough public labeled Amharic data to train a trustworthy Amharic scam model today. We will not train on unrelated datasets and call it Amharic scam detection.

## Plan (only after English work is stable)

1. **Collect real messages with consent.** Ask volunteers (students, staff, community groups) for scam messages they received, and collect genuine messages of similar topics (bank alerts, OTPs, promotions, personal messages). Public scam-awareness posts from Ethiopian banks, telecoms, and media can add scam examples.
2. **Redact personal data.** Replace phone numbers, account numbers, names, and links before storage. Store a mapping only if the owner agrees.
3. **Write an annotation guide.** Labels: legitimate, spam/promotion, scam; plus scam category (phishing, fake job, investment, impersonation, giveaway) where it applies.
4. **Annotate with native speakers.** Two annotators per message, one adjudicator for disagreements. Record agreement (Cohen's kappa).
5. **Sizes.** 150–300 messages: proof-of-concept test set only. 500–1,000: first honest evaluation. 2,000+: model training with confidence.
6. **Keep synthetic data separate.** Any translated or AI-written Amharic messages go to training only, and reports must name them.

## Evaluation rules for Amharic

- Any Amharic result is marked **experimental** and shows the number of real labeled messages used.
- We distinguish two experiments:
  - **Zero-shot:** an English-trained multilingual model is tested on Amharic messages. This tests transfer, not Amharic training.
  - **Amharic-trained:** a model trained on Amharic data and tested on held-out Amharic messages.
- No accuracy, F1, or other number is reported for Amharic until real labeled Amharic data exists.
- The application must say clearly when a language has no trained model.
