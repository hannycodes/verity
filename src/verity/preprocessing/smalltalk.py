"""Small-talk helpers shared by data cleaning and inference.

Normal greetings and short personal chat are not scams. The English model is
trained without most of these rows, so a small readable rule marks clear
small-talk messages as Safe at inference time.
"""

from __future__ import annotations

import re

SMALL_TALK_RE = re.compile(
    r"\b(?:how are you|how are u|how r u|how're you|how is your (?:day|health|week)|"
    r"how's your (?:day|health)|hope (?:you|this|all is|everything)|wish you|"
    r"good (?:morning|afternoon|evening|night)|happy birthday|happy new year|"
    r"merry christmas|see you (?:soon|later|tonight|tomorrow)|take care|miss you|"
    r"love you|thinking of you|thank you|thanks?|haha|lol|how do you feel|"
    r"are you okay|are you ok|stay safe|bless (?:you|your)|long time no see|"
    r"what'?s up|how'?s it going)\b",
    re.IGNORECASE,
)

# Words that can turn a greeting into an offer or a scam attempt.
OFFER_RE = re.compile(
    r"\b(?:win|won|winner|prize|lottery|claim|congratulations?|account|bank|password|"
    r"pin|otp|code|verify|urgent|money|cash|gift|loan|job|delivery|package|"
    r"payment|delivered|order|click|link|http|www|free|offer|selected|reward|bonus)\b",
    re.IGNORECASE,
)

CHAT_FAMILIES = {"friends", "family", "personal_email"}
MAX_SMALL_TALK_WORDS = 14
MAX_AMHARIC_SMALL_TALK_WORDS = 16

# Clear Amharic greetings and personal chat phrases.
AMHARIC_SMALL_TALK_RE = re.compile(
    r"ሰላም|እንዴት\s*(?:አደርክ|አደርሽ|ነው|አለህ|አለሽ|አየኸው|አየሽው)|"
    r"እንደምን\s*አለህ|እንደምን\s*አለሽ|"
    r"መልካም\s*(?:ልደት|የጉዞ|እለተ|ቀን)|አመሰግናለሁ|እባክህ|እባክሽ|"
    r"ይቅርታ|ደህና\s*(?:ዋል|ዋይ|እደር|እደሪ|ሁን)|ጤና|ደስ\s*ይላል|"
    r"ምሳ\s*በልተሃል|ምሳ\s*በልተሻል|ምን\s*አዲስ|እንዴት\s*ነው"
)

# Amharic words that can turn a greeting into an offer or a scam attempt.
AMHARIC_OFFER_RE = re.compile(
    r"ማስጠንቀቂያ|አስቸኳይ|አካውንት|የይለፍ\s*ቃል|ስልክ\s*ቁጥር|ኮድ|ክፍያ|ገንዘብ|ብር|"
    r"ሊንክ|http|www|ሽልማት|ማሸነፍ|አሸንፈ|ማረጋገጫ|አረጋግጥ|አስገባ|"
    r"ተዘጋ|ተቋርጥ|ትዕዛዝ|ማድረስ|አበድረኝ|አበድሪኝ|ኪሳራ|ሽልማት"
)

# Amharic service and notification messages that stay as Not spam examples.
AMHARIC_SERVICE_RE = re.compile(
    r"\(CBE\)|\(Deliver Addis\)|\(Zayride\)|\(Google Calendar\)|\(Food Delivery\)|"
    r"\(ማረጋገጫ\)|Sheger Express|ሸገር ኤክስፕረስ|ርዕሰ ጉዳይ|ትዕዛዝ|ማስታወሻ:|"
    r"CBE|በቁጠባ ሂሳብ|ቼክ ደብተር|ክፍያ|ሂሳብዎ|ሂሳብህ|ደረሰኝ|የታክሲ|"
    r"ተልኳል|ተዘጋጅቶ|ደርሷል|ማረጋገጫ ኮድ|OTP"
)


def is_small_talk(text: object, max_words: int = MAX_SMALL_TALK_WORDS) -> bool:
    """Return True when text is short and contains a common greeting phrase."""
    value = str(text or "")
    words = re.findall(r"[A-Za-z']+", value)
    return len(words) <= max_words and bool(SMALL_TALK_RE.search(value))


def is_harmless_small_talk(text: object) -> bool:
    """Return True for short greetings that contain no offer or scam words."""
    value = str(text or "")
    return is_small_talk(value) and not OFFER_RE.search(value)


def is_normal_conversation(label: str, family: object, text: object) -> bool:
    """Return True for a Safe row that is ordinary chat or a short greeting."""
    if str(label) != "safe":
        return False
    name = str(family or "").strip().lower()
    if name.startswith("chat_") or name in CHAT_FAMILIES:
        return True
    return is_small_talk(text)


def is_harmless_amharic_small_talk(
    text: object, max_words: int = MAX_AMHARIC_SMALL_TALK_WORDS
) -> bool:
    """Return True for short Amharic greetings that contain no offer or scam words."""
    value = str(text or "")
    words = value.split()
    return (
        len(words) <= max_words
        and bool(AMHARIC_SMALL_TALK_RE.search(value))
        and not AMHARIC_OFFER_RE.search(value)
    )


def is_amharic_normal_conversation(label: object, text: object) -> bool:
    """Return True for a ham row that is personal chat, not a service notice.

    The Amharic dataset marks most personal chat as ham. Service messages such
    as bank alerts, delivery notices, order confirmations, and reminders stay.
    """
    if str(label) != "ham":
        return False
    return not AMHARIC_SERVICE_RE.search(str(text or ""))
