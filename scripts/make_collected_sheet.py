"""Split the self-collected Amharic Telegram paste into one row per message.

Input : data/raw/collected/amharic_telegram_paste.txt (local only, not committed)
Output: data/processed/collected/amharic_self_collected.csv

Message boundaries were checked by hand against the copy-paste. The paste has no
reliable separator: some messages are on one line, some use blank lines inside
one message, and some messages repeat. This script cuts the text at the listed
start lines, redacts personal data, removes exact copies, and writes one row per
unique message with a proposed label.
"""
import csv
import re
from pathlib import Path

RAW = Path("data/raw/collected/amharic_telegram_paste.txt")
OUT = Path("data/processed/collected/amharic_self_collected.csv")

# First line (0-based, timestamp lines removed) of each message in the paste.
STARTS = [
    0, 7, 8, 13, 24, 33, 42, 49, 57, 68, 78, 89, 98, 108, 117, 124, 129, 140,
    151, 158, 169, 175, 180, 181, 188, 197, 206, 211, 218, 225, 236, 243, 247,
    254, 259, 271, 278, 292, 297, 304, 313, 318, 326, 333, 342, 354, 361, 368,
    369, 370, 371, 372, 373, 374, 375, 376, 377, 378, 379, 380, 381, 390, 391,
    402, 411, 424, 430, 441, 453, 462, 470, 479, 488, 497, 508, 515, 525, 538,
    549, 556, 569, 578, 587, 594, 604, 605, 606, 607, 608, 609, 610, 611, 612,
    613, 614, 620, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638,
    639, 643, 647, 648, 649, 650, 653, 656, 662, 665, 669, 670, 671, 672, 674,
    675, 676, 679, 680, 681, 684, 686, 691, 696, 700, 705, 710, 714, 721, 728,
    735, 741, 748, 755, 759, 764, 767, 771, 778, 785, 792, 799, 807, 815, 816,
    817,
]

SAFE_STARTS = {8, 24, 98, 117, 151, 188, 206, 211, 243, 278, 292}
CHECK_STARTS = {
    180,  # title only, rest of the message is not in the paste
    372, 373, 374, 375, 376, 377, 378, 379, 380, 390,  # Fayda / M-PESA link + OTP
}
SCAM_STARTS = {0}  # "500 birr free" + snu.to short link

CHECK_NOTES = {
    180: "Incomplete message: only the first line is in the paste.",
    376: "One-time code. Confirm if it is a real M-PESA/Fayda message.",
}
CHECK_NOTE_DEFAULT = "Fayda/M-PESA account linking message. Link is on safaricom.et. Confirm if it is real."


def strip_timestamps(text: str) -> str:
    return re.sub(r"^\[\d{1,2}/\d{1,2}/\d{4} [^\]]+\]\s*[^:]+:\s*", "", text, flags=re.M)


def redact(text: str) -> str:
    text = text.replace("Hanan", "<NAME>")
    text = text.replace("957260602", "<PHONE>")
    text = text.replace("8792", "<CODE>")
    text = text.replace("994@ethionet.et", "<EMAIL>")
    text = text.replace("+251949740000", "<PHONE>").replace("+251907562222", "<PHONE>")
    url = re.compile(
        r"(?i)\b(?:https?://\S+|www\.\S+|(?:t\.me|facebook\.com|twitter\.com|x\.com|"
        r"instagram\.com|linkedin\.com|youtube\.com|tiktok\.com)\S*|"
        r"(?:winza\.bet|bet994\.net|ethiolottery\.et|smartethio\.com|nametag\.et|"
        r"snu\.to)\S*)"
    )
    text = url.sub(lambda m: "<URL>", text)
    return text


def clean(text: str) -> str:
    lines = [ln.strip().replace("\u200e", "") for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines)


def key(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def label_for(start: int) -> tuple[str, str]:
    if start in SCAM_STARTS:
        return "scam", ""
    if start in SAFE_STARTS:
        return "safe", ""
    if start in CHECK_STARTS:
        return "check", CHECK_NOTES.get(start, CHECK_NOTE_DEFAULT)
    return "spam", ""


def main() -> None:
    raw = strip_timestamps(RAW.read_text(encoding="utf-8"))
    lines = raw.splitlines()
    if STARTS[0] != 0 or STARTS != sorted(STARTS):
        raise SystemExit("STARTS must start at 0 and be sorted")

    messages = []
    for i, start in enumerate(STARTS):
        end = STARTS[i + 1] if i + 1 < len(STARTS) else len(lines)
        text = clean("\n".join(lines[start:end]))
        if text:
            messages.append((start, text))
    print(f"split messages: {len(messages)}")

    rows = []
    by_key = {}
    for start, text in messages:
        redacted = redact(text)
        k = key(redacted)
        if k in by_key:
            by_key[k]["copies"] += 1
            continue
        label, note = label_for(start)
        row = {
            "id": f"AM-{len(rows) + 1:03d}",
            "text": redacted,
            "label": label,
            "note": note,
            "copies": 1,
            "language": "am",
            "channel": "telegram",
            "source": "own phone, sender flagged as spam",
            "start_line": start,
        }
        by_key[k] = row
        rows.append(row)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fields = ["id", "text", "label", "note", "copies", "language", "channel", "source"]
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row[k] for k in fields})

    from collections import Counter

    counts = Counter(r["label"] for r in rows)
    print(f"unique messages: {len(rows)} | copies removed: {len(messages) - len(rows)}")
    print(f"labels: {dict(counts)}")
    for r in rows:
        first = r["text"].splitlines()[0]
        print(f"{r['id']} [{r['label']:5s}] x{r['copies']} len={len(r['text']):4d} | {first[:70]}")


if __name__ == "__main__":
    main()
