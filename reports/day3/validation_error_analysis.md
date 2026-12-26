# Day 3 — Validation Error Analysis (English)

Validation split only. The official test split was not loaded. Models are the saved Day 2 selected pipelines, trained on the training split.

Validation set: 2,126 real messages (scam 1,147, safe 738, spam 241).

## Validation metrics of the Day 2 selected models

- **3-class (baseline_3class_linear_svc_C1):** accuracy 0.9407, macro F1 0.9250, weighted F1 0.9403.
- **Binary (baseline_binary_linear_svc_C0.25):** accuracy 0.9468, macro F1 0.9466, weighted F1 0.9469.

## Error counts

| Group | Count |
|---|---|
| binary_false_positive_notscam_to_scam | 50 |
| binary_false_negative_scam_to_notscam | 63 |
| binary_true_positive_scam | 1084 |
| binary_true_negative_notscam | 929 |
| scam_to_safe | 37 |
| scam_to_spam | 7 |
| spam_to_scam | 21 |
| spam_to_safe | 20 |
| safe_to_scam | 37 |
| safe_to_spam | 4 |

## Indicator and format rates by group

Rates are the share of messages in that group where the rule-based indicator was found. These are deterministic rules, not model evidence.

| Group | n | words median | short <=10 words | link | contact | urgency | finance | credentials | impersonation | URL ph. | phone ph. | email ph. | repeated punct. | repeated chars |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all validation messages | 2126 | 22 | 12.8% | 20.6% | 19.4% | 7.2% | 34.7% | 7.6% | 12.3% | 20.5% | 15.2% | 5.4% | 3.0% | 8.8% |
| binary_false_positive_notscam_to_scam | 50 | 23 | 20.0% | 30.0% | 18.0% | 4.0% | 32.0% | 8.0% | 10.0% | 30.0% | 16.0% | 2.0% | 0.0% | 8.0% |
| binary_false_negative_scam_to_notscam | 63 | 22 | 9.5% | 19.0% | 6.3% | 0.0% | 14.3% | 4.8% | 6.3% | 19.0% | 6.3% | 0.0% | 3.2% | 3.2% |
| binary_true_positive_scam | 1084 | 22 | 4.8% | 35.6% | 23.6% | 10.7% | 55.4% | 13.5% | 22.2% | 35.5% | 15.6% | 10.4% | 2.7% | 7.7% |
| binary_true_negative_notscam | 929 | 25 | 21.9% | 2.6% | 15.5% | 3.8% | 12.2% | 1.0% | 1.2% | 2.6% | 15.4% | 0.1% | 3.4% | 10.5% |
| scam_to_safe | 37 | 26 | 5.4% | 18.9% | 10.8% | 0.0% | 16.2% | 5.4% | 8.1% | 18.9% | 10.8% | 0.0% | 0.0% | 2.7% |
| scam_to_spam | 7 | 25 | 14.3% | 14.3% | 0.0% | 0.0% | 28.6% | 0.0% | 14.3% | 14.3% | 0.0% | 0.0% | 28.6% | 0.0% |
| spam_to_scam | 21 | 24 | 4.8% | 38.1% | 23.8% | 9.5% | 47.6% | 0.0% | 14.3% | 38.1% | 23.8% | 0.0% | 0.0% | 9.5% |
| spam_to_safe | 20 | 22 | 15.0% | 0.0% | 10.0% | 0.0% | 10.0% | 0.0% | 0.0% | 0.0% | 10.0% | 0.0% | 0.0% | 0.0% |
| safe_to_scam | 37 | 19 | 27.0% | 13.5% | 8.1% | 5.4% | 21.6% | 10.8% | 8.1% | 13.5% | 5.4% | 2.7% | 2.7% | 5.4% |
| safe_to_spam | 4 | 80 | 25.0% | 0.0% | 50.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 50.0% | 0.0% | 25.0% | 50.0% |

## Short messages

- Messages with 10 words or fewer: 271. Binary error rate 5.9% vs 5.2% for longer messages. 3-class error rate 6.6% vs 5.8%.
- Short messages make up 14.2% of all binary errors.

## Obfuscation and unusual spacing

- Messages with repeated characters (three or more in a row) or spaced-out single letters: 188. Binary error rate 3.2%; 3-class error rate 3.7%.

## Representative examples (cleaned: emails, links, and long digit runs masked; text shortened)

### binary_false_positive_notscam_to_scam

- [spam -> 3-class: scam | binary: scam | mishra_soni | sms | 27 words | score 1.36]
  > urgent! we are trying to contact u todays draw shows that you have won a £800 prize guaranteed. call <phone_number> from land line. claim j89. po box245c2150pm
- [spam -> 3-class: scam | binary: scam | imc2025 | sms | 18 words | score 1.117]
  > this is cj with por. please take a moment to complete this survey about politics in : <url>
- [safe -> 3-class: scam | binary: scam | imc2025 | sms | 32 words | score 1.103]
  > it may appear personal to you it may contain a link to a web page an email or phone number stay guardded don’t click delete text! for more information go to: <url>
- [spam -> 3-class: scam | binary: scam | imc2025 | sms | 93 words | score 1.041]
  > [" : we're surprising my father with a massive birthday card & i want him to see your name. you have . sign the card now: <url>", "membership status: pending\nyou have left to activate your trump founding membership. don ...

### binary_false_negative_scam_to_notscam

- [scam -> 3-class: safe | binary: not_scam | nazario | email | 162 words | score -1.473]
  > sorry we missed you! schedule your next delivery date. sorry we missed you! schedule your next delivery date. baiovanish.best baiovanish.best ame was played on november 6, <number>, between rutgers and princeton, two col ...
- [scam -> 3-class: spam | binary: not_scam | ncsu | sms | 19 words | score -1.093]
  > hi !! dont miss a chance and try tesler on its first trial run and become millionaire. => p5wq.com
- [scam -> 3-class: spam | binary: not_scam | nazario | email | 244 words | score -1.0]
  > sorry we missed you! schedule your next delivery date. sorry we missed you! schedule your next delivery date. upstracktracerevshare.best upstracktracerevshare.best 30 km) across east–west. notable features include genera ...
- [scam -> 3-class: safe | binary: not_scam | nazario | email | 338 words | score -0.989]
  > sorry we missed you! schedule your next delivery date. sorry we missed you! schedule your next delivery date. selfsufficintbackyard.shop selfsufficintbackyard.shop nas atlantic city was decommissioned in june <number> an ...

### scam_to_safe

- [scam -> 3-class: safe | binary: not_scam | imc2025 | sms | 59 words | score 1.71]
  > please check the details of our organisation and the live case of baby rachana over the central govt. of 's website <url> . if ur are satisfied with details den come forward and help that baby. what ever you help for tha ...
- [scam -> 3-class: safe | binary: not_scam | nazario | email | 162 words | score 1.557]
  > sorry we missed you! schedule your next delivery date. sorry we missed you! schedule your next delivery date. baiovanish.best baiovanish.best ame was played on november 6, <number>, between rutgers and princeton, two col ...
- [scam -> 3-class: safe | binary: not_scam | imc2025 | sms | 12 words | score 1.523]
  > hi, let me know if you receive this text. thanks (ceo) tcwglobal.
- [scam -> 3-class: safe | binary: not_scam | imc2025 | sms | 12 words | score 1.521]
  > rs.6,957.00 was spent on your card no. ending <number> at savinghopping tpsl

### scam_to_spam

- [scam -> 3-class: spam | binary: not_scam | imc2025 | sms | 25 words | score 0.72]
  > breaking news!! new law lets banks seize your retirement accounts. don't be a victim reply yes now to get free report. text stop to end
- [scam -> 3-class: spam | binary: not_scam | nazario | email | 244 words | score 0.591]
  > sorry we missed you! schedule your next delivery date. sorry we missed you! schedule your next delivery date. upstracktracerevshare.best upstracktracerevshare.best 30 km) across east–west. notable features include genera ...
- [scam -> 3-class: spam | binary: not_scam | mishra_soni | sms | 19 words | score 0.413]
  > friendly reminder don't forget to confirm your sam update from the other day! rghst.us reply stop to opt out

### spam_to_scam

- [spam -> 3-class: scam | binary: scam | mishra_soni | sms | 27 words | score 2.635]
  > urgent! we are trying to contact u todays draw shows that you have won a £800 prize guaranteed. call <phone_number> from land line. claim j89. po box245c2150pm
- [spam -> 3-class: scam | binary: scam | imc2025 | sms | 18 words | score 2.407]
  > this is cj with por. please take a moment to complete this survey about politics in : <url>
- [spam -> 3-class: scam | binary: scam | imc2025 | sms | 14 words | score 2.299]
  > dear user kindly visit <url> for booking of your free jio fiber. jio fiber
- [spam -> 3-class: scam | binary: scam | mishra_soni | sms | 12 words | score 1.958]
  > you have won ?2,000 cash or a ?5,000 prize! to claim, call09050000337

### safe_to_scam

- [safe -> 3-class: scam | binary: scam | imc2025 | sms | 28 words | score 2.438]
  > dear shashank you have successfully been vaccinated with your precaution dose with covishield on at . you may download your vaccination certificate from - https:// <url> - cowin
- [safe -> 3-class: scam | binary: scam | imc2025 | sms | 60 words | score 2.331]
  > congratulations! your icici pru gift long term policy no. <number> is issued and your insurance cover has started. to view details click <url> and enter the first four letters of your name in caps and date of birth in dd ...
- [safe -> 3-class: scam | binary: scam | mishra_soni | sms | 12 words | score 1.908]
  > hello, as per request from <#> rs.5 has been transfered to you

### spam_to_safe

- [spam -> 3-class: safe | binary: not_scam | enron | email | 66 words | score 1.964]
  > meno - pause could disturb your daily life as well evasive this girl was in my arms and swore to me and marie's the name of his latest flame oh maybellene, why can't you be true? you've started back doing the things you ...
- [spam -> 3-class: safe | binary: not_scam | enron | email | 53 words | score 1.161]
  > you need only 15 minutes to prepare for the night of love. same medicine, different price! teachers open the door. you enter by yourself. the secret of success is constancy to purpose. it's easy to quit drinking. i've do ...

### safe_to_spam

- [safe -> 3-class: spam | binary: not_scam | enron | email | 261 words | score 0.414]
  > merchant power monthly free sample merchant power monthly:: in just this month's issue, we have almost 7, 000 mw of new plants documented! -- plus, the records on who owns each plant, their corporate structure, ownership ...
- [safe -> 3-class: spam | binary: not_scam | mishra_soni | sms | 12 words | score 0.405]
  > great loxahatchee xmas tree burning update: you can totally see stars here

## Top matched indicator phrases per error group

- **binary_false_positive_notscam_to_scam:** `<url>` (15), `<phone_number>` (8), `won` (4), `account` (3), `claim` (3), `password` (2), `dear user` (2), `loan` (2), `dear customer` (2), `cash` (2)
- **binary_false_negative_scam_to_notscam:** `<url>` (12), `<phone_number>` (4), `bank` (3), `credit card` (2), `pay` (2), `dear customer` (2), `password` (1), `instagram` (1), `amazon` (1), `deposit` (1)
- **spam_to_scam:** `<url>` (8), `<phone_number>` (5), `won` (4), `claim` (3), `dear user` (2), `cash` (2), `prize` (2), `fees` (1), `loan` (1), `urgent` (1)
- **scam_to_safe:** `<url>` (7), `<phone_number>` (4), `bank` (2), `dear customer` (2), `credit card` (1), `amazon` (1), `deposit` (1), `verification code` (1), `sign in` (1), `pay` (1)

## Output files

- `reports/day3/validation_error_analysis.json`
- `reports/day3/validation_error_analysis.md`
- `reports/day3/validation_errors_3class.csv`
- `reports/day3/validation_errors_binary.csv`
