"""Optional AI fallback. Off unless ANTHROPIC_API_KEY is set; the app never needs it.

Safety: the model only suggests a structured reading. Amounts must also appear in the
rule-based number parser's output, otherwise they are dropped and the user is asked.
"""
import json
import os
import urllib.request

from . import numparse

PROMPT = ("You read one sentence a shopkeeper in India said (English, Hindi or Malayalam, may be "
          "mixed). Reply with JSON only: {\"intent\": one of credit|payment|sale|balance|dues|"
          "summary|undo|reminder|none, \"name\": customer name or null, \"amount\": integer "
          "rupees or null, \"item\": string}. No other text.\nSentence: ")


def enabled() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def parse(text: str) -> dict | None:
    if not enabled():
        return None
    body = json.dumps({"model": os.getenv("LLM_MODEL", "claude-sonnet-5-5"), "max_tokens": 200,
                       "messages": [{"role": "user", "content": PROMPT + text}]}).encode()
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages", data=body, method="POST",
        headers={"content-type": "application/json", "anthropic-version": "2023-06-01",
                 "x-api-key": os.environ["ANTHROPIC_API_KEY"]})
    try:
        with urllib.request.urlopen(req, timeout=3) as r:
            raw = json.load(r)["content"][0]["text"].strip().strip("`")
        raw = raw[raw.index("{"): raw.rindex("}") + 1]
        data = json.loads(raw)
    except Exception:
        return None
    amounts = numparse.extract(text)
    amount = data.get("amount")
    data["amounts"] = [amount] if isinstance(amount, int) and amount in amounts else amounts
    return data
