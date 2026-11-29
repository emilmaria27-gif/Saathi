"""Spoken-number parser for English, Hindi and Malayalam (Latin and native script).

Amounts are the riskiest field in a money ledger, so they are parsed here with plain
rules, never taken straight from an AI model. Word tables for Hindi and Malayalam are
marked VERIFY: have a native speaker review them before real use.
"""
import re

# --- word tables ---------------------------------------------------------------
SMALL = {
    # English
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
    # Hindi (VERIFY)
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5,
    "chhe": 6, "chhah": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10, "bees": 20,
    "tees": 30, "chalis": 40, "pachas": 50, "saath": 60, "sattar": 70, "assi": 80,
    "nabbe": 90,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पाँच": 5, "पांच": 5, "छह": 6, "सात": 7,
    "आठ": 8, "नौ": 9, "दस": 10, "बीस": 20, "तीस": 30, "चालीस": 40, "पचास": 50,
    # Malayalam (VERIFY)
    "onnu": 1, "randu": 2, "moonnu": 3, "munnu": 3, "naalu": 4, "anchu": 5, "anju": 5,
    "aaru": 6, "ezhu": 7, "ettu": 8, "ombathu": 9, "pathu": 10, "irupathu": 20,
    "muppathu": 30, "naarpathu": 40, "anpathu": 50, "arupathu": 60, "ezhupathu": 70,
    "enpathu": 80,
    "ഒന്ന്": 1, "രണ്ട്": 2, "മൂന്ന്": 3, "നാല്": 4, "അഞ്ച്": 5, "ആറ്": 6, "ഏഴ്": 7,
    "എട്ട്": 8, "ഒമ്പത്": 9, "പത്ത്": 10, "ഇരുപത്": 20, "മുപ്പത്": 30, "നാല്പത്": 40,
    "അമ്പത്": 50,
}
HALVES = {"dedh": 1.5, "dhai": 2.5, "dhaai": 2.5, "डेढ़": 1.5, "ढाई": 2.5}
SADE = {"sade", "saade", "साढ़े", "साढे"}
MULT_H = {"hundred", "sau", "sao", "nooru", "noru", "सौ", "നൂറ്", "നൂറ"}
MULT_T = {"thousand", "hazaar", "hazar", "hajar", "ayiram", "aayiram", "हज़ार", "हजार",
          "ആയിരം"}
MULT_L = {"lakh", "lakhs", "lac", "लाख", "ലക്ഷം"}
DIRECT_H = {
    "irunooru": 200, "munnooru": 300, "naanooru": 400, "anjnooru": 500, "anjooru": 500,
    "arunooru": 600, "ezhunooru": 700, "ennooru": 800, "thollayiram": 900,
    "ഇരുന്നൂറ്": 200, "മുന്നൂറ്": 300, "നാനൂറ്": 400, "അഞ്ഞൂറ്": 500, "അറുനൂറ്": 600,
    "എഴുനൂറ്": 700, "എണ്ണൂറ്": 800, "തൊള്ളായിരം": 900,
}
DIRECT_T = {
    "randayiram": 2000, "moovayiram": 3000, "naalayiram": 4000, "ayyayiram": 5000,
    "aarayiram": 6000, "ezhayiram": 7000, "ennayiram": 8000, "pathinaayiram": 10000,
    "രണ്ടായിരം": 2000, "മൂവായിരം": 3000, "നാലായിരം": 4000, "അയ്യായിരം": 5000,
    "ആറായിരം": 6000, "ഏഴായിരം": 7000, "എണ്ണായിരം": 8000, "പതിനായിരം": 10000,
}
_DIGIT = re.compile(r"^(\d+(?:\.\d+)?)(k)?$", re.IGNORECASE)
_FILLER = re.compile(r"[\s,;:!?।|()\"“”]+")


def tokenize(text: str) -> list[str]:
    """Split on whitespace and punctuation (not \\w, which would break Malayalam marks)."""
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)  # 5,000 -> 5000
    text = re.sub(r"(₹|\brs\.?|\binr)\s*(?=\d)", " ", text, flags=re.IGNORECASE)
    return [p.strip(".") for p in _FILLER.split(text) if p.strip(".")]


def _vocab(tok: str) -> bool:
    t = tok.lower()
    return (t in SMALL or t in HALVES or t in SADE or t in MULT_H or t in MULT_T
            or t in MULT_L or t in DIRECT_H or t in DIRECT_T or bool(_DIGIT.match(t)))


def is_number_token(tok: str) -> bool:
    return _vocab(tok)


def _run_value(run: list[str]) -> tuple[int, bool]:
    """Value of one run of number tokens, and whether it is trustworthy as an amount."""
    total, cur, half, strong = 0.0, 0.0, False, False
    for tok in run:
        t = tok.lower()
        m = _DIGIT.match(t)
        if t in SADE:
            half = True
        elif m:
            v = float(m.group(1)) * (1000 if m.group(2) else 1)
            cur += v
            strong = True
        elif t in SMALL:
            cur += SMALL[t] + (0.5 if half else 0)
            half = False
        elif t in HALVES:
            cur += HALVES[t]
            strong = True
        elif t in DIRECT_H:
            cur += DIRECT_H[t]
            strong = True
        elif t in DIRECT_T:
            total += DIRECT_T[t]
            strong = True
        elif t in MULT_H:
            cur = (cur or 1) * 100
            strong = True
        elif t in MULT_T:
            total += (cur or 1) * 1000
            cur = 0
            strong = True
        elif t in MULT_L:
            total += (cur or 1) * 100000
            cur = 0
            strong = True
    value = int(round(total + cur))
    # A lone small word ("do", "five") is too easily another word ("do you owe"). Accept it
    # only if the run has a digit or multiplier, or is larger than ten.
    return value, (strong or value > 10)


def extract(text: str) -> list[int]:
    """All amounts found in the text, in order, without duplicates."""
    out, run = [], []

    def flush():
        if run:
            value, ok = _run_value(run)
            if ok and value > 0 and value not in out:
                out.append(value)
            run.clear()

    for tok in tokenize(text):
        if _vocab(tok):
            if run and _DIGIT.match(tok) and _DIGIT.match(run[-1]):
                flush()  # two separate numbers side by side, not one sum
            run.append(tok)
        else:
            flush()
    flush()
    return out
