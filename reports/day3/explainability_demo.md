# Day 3 — Explainability Investigation (English, validation examples)

Validation split only; the official test split was not loaded. Models: `models/final/final_3class.joblib` and `models/final/final_binary.joblib` (selected on validation).

**How to read this:** For a linear TF-IDF model, the decision score is exactly `intercept + sum(feature value x coefficient)`. The features below are the largest positive and negative parts of that sum for the predicted class. They are model evidence, not proof that a message is fraudulent. Rule observations come from separate deterministic pattern checks (`src/verity/explanation/rules.py`).

## Case: true_positive_scam

- True: `scam` | 3-class predicted: `scam` | binary predicted: `scam` | imc2025 | sms | bank_account | 20 words
- Text (cleaned): > dear customer your hdfc bank account has been blocked today please update your pan card number please login account <url>
- 3-class decision scores: {'safe': -3.155523, 'scam': 3.644109, 'spam': -3.318962} | margin 6.800 | score check passed: True
- Model evidence for the predicted class (word features):
  - + `card`: contribution +0.156 (weight +1.183, value 0.132)
  - + `bank`: contribution +0.154 (weight +1.123, value 0.137)
  - + `account`: contribution +0.139 (weight +0.844, value 0.165)
  - + `your`: contribution +0.108 (weight +1.120, value 0.096)
  - + `login`: contribution +0.108 (weight +0.654, value 0.164)
  - + `url`: contribution +0.101 (weight +1.122, value 0.090)
  - - `today`: contribution -0.039 (weight -0.267, value 0.147)
  - - `pan card`: contribution -0.036 (weight -0.196, value 0.184)
  - - `today please`: contribution -0.021 (weight -0.089, value 0.234)
  - - `pan`: contribution -0.017 (weight -0.097, value 0.173)
- Character n-gram evidence: none in top positives
- Rule observations (deterministic, separate from the model):
  - `link` / `placeholder_url`: Contains a hidden or masked web link -> matches: <url>
  - `finance` / `financial_request`: Mentions money, payment, bank account, or financial gain -> matches: bank account, account
  - `credentials` / `credential_request`: Asks for a password, PIN, code, or login detail -> matches: login
  - `impersonation` / `impersonation_cue`: Uses a generic greeting or claims an official identity -> matches: dear customer

## Case: false_negative_scam_to_safe

- True: `scam` | 3-class predicted: `safe` | binary predicted: `not_scam` | imc2025 | sms | delivery | 43 words
- Text (cleaned): > we are currently facing some technical issues which may lead to delay in response. apologies for the inconvenience. we request you to wait for . if you will not get your order in please do let us know. we will do the nee ...
- 3-class decision scores: {'safe': 0.997761, 'scam': -0.894869, 'spam': -1.367913} | margin 1.893 | score check passed: True
- Model evidence for the predicted class (word features):
  - + `are currently`: contribution +0.093 (weight +0.633, value 0.147)
  - + `for the`: contribution +0.077 (weight +0.949, value 0.081)
  - + `apologies for`: contribution +0.069 (weight +0.409, value 0.170)
  - + `we will`: contribution +0.062 (weight +0.610, value 0.101)
  - + `apologies`: contribution +0.051 (weight +0.312, value 0.162)
  - + `the inconvenience`: contribution +0.048 (weight +0.290, value 0.164)
  - - `order`: contribution -0.082 (weight -0.935, value 0.088)
  - - `you will`: contribution -0.065 (weight -0.655, value 0.099)
  - - `your`: contribution -0.056 (weight -1.563, value 0.036)
  - - `to`: contribution -0.055 (weight -0.992, value 0.056)
- Character n-gram evidence: none in top positives
- Rule observations: none

## Case: false_positive_safe_to_scam

- True: `safe` | 3-class predicted: `scam` | binary predicted: `scam` | imc2025 | sms |  | 28 words
- Text (cleaned): > dear shashank you have successfully been vaccinated with your precaution dose with covishield on at . you may download your vaccination certificate from - https:// <url> - cowin
- 3-class decision scores: {'safe': -1.748098, 'scam': 1.468632, 'spam': -1.422198} | margin 2.891 | score check passed: True
- Model evidence for the predicted class (word features):
  - + `https`: contribution +0.143 (weight +0.841, value 0.170)
  - + `you have`: contribution +0.088 (weight +0.968, value 0.091)
  - + `your`: contribution +0.084 (weight +1.120, value 0.075)
  - + `url`: contribution +0.079 (weight +1.122, value 0.070)
  - + `cowin`: contribution +0.055 (weight +0.233, value 0.236)
  - + `dear`: contribution +0.047 (weight +0.606, value 0.077)
  - - `on at`: contribution -0.037 (weight -0.206, value 0.180)
  - - `with your`: contribution -0.034 (weight -0.258, value 0.132)
  - - `successfully`: contribution -0.025 (weight -0.170, value 0.149)
  - - `have successfully`: contribution -0.021 (weight -0.113, value 0.189)
- Character n-gram evidence (examples): ` . ` (+0.043)
- Rule observations (deterministic, separate from the model):
  - `link` / `placeholder_url`: Contains a hidden or masked web link -> matches: <url>

## Case: true_negative_safe

- True: `safe` | 3-class predicted: `safe` | binary predicted: `not_scam` | enron | email | work_email | 235 words
- Text (cleaned): > re: real options paul, krishna and i are thinking that you may be able to book this type of option as a call swaption on power. if you would like to discuss further, let's set up a time when we can call you. -- stinson - ...
- 3-class decision scores: {'safe': 2.690936, 'scam': -2.348306, 'spam': -2.220476} | margin 4.911 | score check passed: True
- Model evidence for the predicted class (word features):
  - + `the company`: contribution +0.205 (weight +2.147, value 0.095)
  - + `vince`: contribution +0.130 (weight +1.099, value 0.118)
  - + `booking`: contribution +0.057 (weight +0.891, value 0.064)
  - + `option`: contribution +0.048 (weight +0.423, value 0.114)
  - + `company`: contribution +0.045 (weight +0.522, value 0.087)
  - + `development`: contribution +0.037 (weight +0.208, value 0.176)
  - - `to`: contribution -0.045 (weight -0.992, value 0.045)
  - - `number`: contribution -0.038 (weight -0.920, value 0.041)
  - - `call`: contribution -0.037 (weight -0.581, value 0.064)
  - - `please send`: contribution -0.031 (weight -0.544, value 0.057)
- Character n-gram evidence (examples): ` i ` (+0.038)
- Rule observations: none

## Largest global word coefficients per class (examples)

- **3-class `safe` pushes toward:** `the company` (+2.15), `verification code` (+1.43), `help for` (+1.13), `vince` (+1.10), `links` (+0.98), `for the` (+0.95), `is your` (+0.93), `duo` (+0.93), `questions` (+0.90), `booking` (+0.89), `for your` (+0.87), `your verification` (+0.83)
- **3-class `safe` pushes away:** `your` (-1.56), `url` (-1.53), `com` (-1.31), `here` (-1.25), `call phone_number` (-1.18), `to` (-0.99), `to number` (-0.96), `card` (-0.95)
- **3-class `spam` pushes toward:** `win` (+1.24), `http` (+1.23), `noida` (+1.17), `intimate` (+1.16), `stop` (+1.13), `here` (+1.09), `phone_number` (+1.08), `to order` (+1.08), `end` (+1.06), `to number` (+1.03), `vs` (+1.03), `read` (+1.00)
- **3-class `spam` pushes away:** `the company` (-1.10), `number is` (-0.87), `data` (-0.80), `help for` (-0.76), `to the` (-0.75), `bank` (-0.73), `visit url` (-0.69), `congratulation` (-0.69)
- **3-class `scam` pushes toward:** `card` (+1.18), `bank` (+1.12), `url` (+1.12), `your` (+1.12), `fund` (+1.08), `alert` (+1.03), `data` (+0.97), `you have` (+0.97), `mr` (+0.95), `order` (+0.94), `pay` (+0.91), `sbi` (+0.87)
- **3-class `scam` pushes away:** `the company` (-1.49), `verification code` (-1.16), `use code` (-1.13), `is received` (-1.09), `opt` (-0.96), `url reply` (-0.94), `opt out` (-0.92), `been resolved` (-0.92)
- **Binary `not_scam` pushes toward:** `the company` (+1.12), `verification code` (+0.81), `opt` (+0.70), `stop` (+0.68), `opt out` (+0.68), `use code` (+0.67), `bonus` (+0.63), `is received` (+0.62), `ok` (+0.60), `url reply` (+0.58), `www` (+0.56), `have any` (+0.56)
- **Binary `scam` pushes toward:** `your` (+1.11), `url` (+1.08), `card` (+1.00), `bank` (+0.94), `alert` (+0.84), `you have` (+0.82), `pay` (+0.80), `data` (+0.78), `fund` (+0.77), `account` (+0.74), `mr` (+0.74), `kindly` (+0.72)

## Practical notes for the interface

- Show a short list of model evidence (word features, readable) and a separate list of rule observations. Label them as different things.
- Character n-gram features help classification but are hard to read. Show word features first; keep character fragments in a detail view or omit them.
- Linear SVM scores are not probabilities. Do not show them as a percentage without calibration. Use rank or margin wording, or calibrate later.
- No list of words is proof of fraud. Phrase explanations as signs that raised or lowered the model score.
