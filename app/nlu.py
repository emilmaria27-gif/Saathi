"""Rule-based understanding for English, Hindi and Malayalam (Latin and native script).

Works with no API key. Order of attempts: rules first, optional AI fallback in dialogue.py.
"""
import difflib
import json
import re

from . import numparse

YES = {"yes", "yeah", "yep", "ok", "okay", "correct", "right", "sure", "confirm", "haan", "ha",
       "han", "haa", "ji", "sahi", "theek", "thik", "sari", "sheri", "aanu", "athe", "ശരി",
       "അതെ", "ആണ്", "ഓക്കെ", "ഓകെ", "हाँ", "हां", "हा", "सही", "ठीक", "जी"}
NO = {"no", "nope", "wrong", "not", "nahi", "nahin", "nai", "galat", "venda", "vendaa", "illa",
      "alla", "അല്ല", "ഇല്ല", "വേണ്ട", "नहीं", "नही", "गलत", "ना"}
CANCEL = {"cancel", "stop", "nevermind", "forget", "रद्द", "छोड़ो", "വേണ്ടാ"}

KW = {
    "undo": {"undo", "revert", "पूर्ववत", "ഒഴിവാക്കൂ", "അൺഡു"},
    "summary": {"summary", "today", "report", "hisab", "hisaab", "aaj", "ഇന്ന്", "आज",
                "हिसाब", "റിപ്പോർട്ട്"},
    "reminder": {"remind", "reminder", "yaad", "ഓർമ്മപ്പെടുത്തൂ", "ഓർമിപ്പിക്കൂ", "याद",
                 "रिमाइंडर"},
    "dues": {"dues", "pending", "baaki", "baki", "bakaya", "ബാക്കി", "बाकी", "बकाया"},
    "balance": {"balance", "owe", "owes", "kitna", "ethra", "എത്ര", "कितना", "തരാനുള്ളത്"},
    "payment": {"gave", "paid", "pay", "payment", "received", "returned", "repaid", "deposited",
                "jama", "diya", "diye", "thannu", "thirichu", "തന്നു", "തിരിച്ച്", "दिए",
                "दिया", "जमा", "चुकाया", "ലഭിച്ചു", "കിട്ടി"},
    "credit": {"credit", "udhaar", "udhar", "kadam", "kadamayi", "കടം", "ഉധാർ", "उधार"},
    "sale": {"sold", "sale", "sales", "vikri", "bikri", "വിൽപ്പന", "बिक्री"},
}
PHRASES = {"who owes": "dues", "owe me": "dues", "cash sale": "sale", "undo last": "undo",
           "ആരൊക്കെ": "dues", "किस पर": "dues", "किसका": "dues"}
FILLER = {"how", "much", "does", "do", "is", "are", "what", "whats", "who", "me", "my", "to",
          "for", "from", "of", "the", "a", "an", "rupees", "rupee", "rupa", "rupaya", "rupaye",
          "rs", "inr", "on", "in", "and", "please", "bhai", "chettan", "chechi", "anna", "ji",
          "sir", "madam", "nu", "ne", "ku", "ko", "ka", "ki", "ke", "ന്", "ന", "ക്ക്", "ഉം",
          "രൂപ", "रुपये", "रुपया", "रुपए", "ने", "को", "का", "की", "के", "all", "full", "last",
          "entry", "gave", "got", "has", "have", "i", "it", "this", "that", "then", "also",
          "here", "now", "will", "can", "could", "tell", "say", "show", "give", "most", "cash",
          "more", "top", "biggest", "highest", "list", "everyone", "today", "pay"}
STOP = set(FILLER)
for words in KW.values():
    STOP |= {w for w in words}


def tokens(text: str) -> list[str]:
    return numparse.tokenize(text)


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower().strip())


def yes_no(text: str) -> str | None:
    toks = {t.lower() for t in tokens(text)}
    if toks & NO:
        return "no"
    if toks & YES:
        return "yes"
    return None


def is_cancel(text: str) -> bool:
    return bool({t.lower() for t in tokens(text)} & CANCEL)


def detect_intent(text: str) -> str | None:
    low = norm(text)
    toks = {t.lower() for t in tokens(text)}
    for phrase, intent in PHRASES.items():
        if phrase in low:
            return intent
    for intent in ("undo", "summary", "reminder", "dues", "balance", "payment", "credit", "sale"):
        if toks & KW[intent]:
            return intent
    return None


def name_and_item(text: str) -> tuple[str | None, str]:
    rem = [t for t in tokens(text)
           if not numparse.is_number_token(t) and t.lower() not in STOP]
    if not rem:
        return None, ""
    return rem[0], " ".join(rem[1:])


def display_name(raw: str) -> str:
    return raw.title() if raw.isascii() else raw


def _ratio(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b).ratio()


def match_customers(name: str, custs: list[dict], hint: str = "") -> list[dict]:
    """Best matching customers; several returned when the name is ambiguous."""
    n = norm(name)
    scored = []
    for c in custs:
        names = [c["name"]] + json.loads(c.get("aliases") or "[]")
        scored.append((max(_ratio(n, norm(x)) for x in names), c))
    if not scored:
        return []
    top = max(s for s, _ in scored)
    if top < 0.8:
        return []
    cands = [c for s, c in scored if s >= top - 0.001]
    if len(cands) > 1 and hint:
        hinted = [c for c in cands if c["note"] and any(h in norm(c["note"]) for h in norm(hint).split())]
        if len(hinted) == 1:
            return hinted
    return cands


def parse(text: str) -> dict:
    """One utterance -> intent, name, amounts, item."""
    intent = detect_intent(text)
    name, item = name_and_item(text)
    amounts = numparse.extract(text)
    if intent is None and amounts and name:
        intent = "entry"  # amount and a name, type still unknown
    return {"intent": intent, "name": name, "item": item, "amounts": amounts}
