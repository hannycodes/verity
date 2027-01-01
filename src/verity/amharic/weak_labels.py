"""Weak three-class labels for the Amharic training data.

The public Zenodo Amharic dataset has two labels only: ham (normal) and spam.
The spam class mixes scam-style messages (fake bank alerts, phishing links,
password requests, fee requests) with promotions and announcements. To train
the same three-label model as English, spam rows are split into 'scam' and
'spam' with a short keyword rule.

Prize, lottery, and donation wording alone stays 'spam'. Many real lottery and
holiday promotions use those words. A message becomes 'scam' only when it has
a direct scam cue, such as a request for a password, PIN, or OTP, an account
threat, a fake security alert, or an upfront fee.

These are rule-based weak labels, not human scam labels. The validation score
in the model report is measured against the same rules, so it is not proof of
real-world scam detection.
"""

from __future__ import annotations

# Substrings that mark a spam row as scam-like. Matched as plain lowercase
# substrings, so English cues work for both cases.
SCAM_CUES: tuple[str, ...] = (
    # Password, PIN, code, or card data requests.
    "ይለፍ ቃል",
    "otp",
    "ኦቲፒ",
    "pin",
    "ፒን",
    "cvv",
    "ካርድ ቁጥር",
    "ካርድዎን",
    "የኤቲኤም ካርድ",
    # Account closure, suspension, or loss threats.
    "ታግዷል",
    "ይዘጋል",
    "ሊታገድ",
    "ሊሰረዝ",
    "ይሰረዛል",
    "ሊቋረጥ",
    "ይቋረጣል",
    "ተጠልፎ",
    "ተጠቅቷል",
    "ሊያልቅ",
    "አልቋል",
    "አልተሳካም",
    "suspended",
    # Bills, refunds, customs, and unpaid invoices.
    "ያልተከፈለ",
    "ቀረጥ",
    "ጉምሩክ",
    "የታክስ ተመላሽ",
    "ክፍያ ይጠበቃል",
    # Emergency money requests.
    "ላክልኝ",
    "ያስፈልገኛል",
    "እርዳታ",
    "እርዱ",
    # Paid job, training, or investment offers.
    "የምዝገባ ክፍያ",
    "በእጥፍ ያሳድጉ",
    "የማመልከቻ ክፍያ",
    "ክፍያ ብር ብቻ",
    # Malware and fake security alerts.
    "ቫይረስ",
    # Verify, log in, update, or click cues.
    "ያረጋግጡ",
    "ማረጋገጫ",
    "ለማረጋገጥ",
    "ያዘምኑ",
    "ያስገቡ",
    "ይግቡ",
    "ይጫኑ",
    "ተጫኑ",
    "ተጭነህ",
    "ሊንኩን",
    "ይጠይቁ",
    "ያመልክቱ",
    # Account, identity, and update wording.
    "ማሻሻያ",
    "ያስፈልገዋል",
    "ያስፈልጋል",
    "ማንነት",
    "መረጃዎን",
    "መለያዎን",
    "የግል መረጃ",
    "ሚስጥራዊ",
    "አካውንት",
    "account",
    "verify",
    "bit.ly",
)


def three_class_label(original_label: object, message: object) -> str:
    """Map one original Amharic dataset row to safe, spam, or scam.

    ham -> safe. spam with a scam cue -> scam. Other spam stays spam.
    """
    label = str(original_label)
    if label == "ham":
        return "safe"
    if label != "spam":
        return label
    text = str(message).lower()
    if any(cue in text for cue in SCAM_CUES):
        return "scam"
    return "spam"
