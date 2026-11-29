"""Server-side speech to text, for browsers where built-in recognition fails (iPhone Chrome,
Brave, Firefox, blocked networks). Off unless ASR_API_KEY is set; the app never needs it.

Talks to any OpenAI-compatible /audio/transcriptions endpoint (OpenAI Whisper, Groq Whisper,
or a self-hosted server). Set ASR_BASE_URL and ASR_MODEL for non-OpenAI providers.
"""
import json
import os
import urllib.error
import urllib.request
import uuid

from . import db

EXT = {"webm": "webm", "mp4": "mp4", "m4a": "m4a", "ogg": "ogg", "wav": "wav", "mpeg": "mp3",
       "mp3": "mp3", "x-m4a": "m4a", "aac": "m4a"}


class ASRError(Exception):
    pass


def enabled() -> bool:
    return bool(os.getenv("ASR_API_KEY"))


def _ext(content_type: str) -> str:
    sub = content_type.split(";")[0].split("/")[-1].strip().lower()
    return EXT.get(sub, "webm")


def _multipart(fields: dict, filename: str, content_type: str, data: bytes):
    boundary = "----saathi" + uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'
                     .encode())
    parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                  f'filename="{filename}"\r\nContent-Type: {content_type}\r\n\r\n').encode())
    parts.append(data + f"\r\n--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _vocabulary_hint() -> str:
    """Names and ledger words help the model spell customers correctly."""
    names = ", ".join(sorted({c["name"] for c in db.customers()}))[:160]
    return f"Shop ledger. Customers: {names}. Words: credit, paid, udhaar, kadam, undo, rupees."


def transcribe(audio: bytes, content_type: str, lang: str) -> str:
    if not enabled():
        raise ASRError("key not set: set ASR_API_KEY to enable server speech")
    base = os.getenv("ASR_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    fields = {"model": os.getenv("ASR_MODEL", "whisper-1"), "response_format": "json",
              "temperature": "0", "prompt": _vocabulary_hint()}
    if lang in ("en", "hi", "ml"):
        fields["language"] = lang
    ctype = content_type.split(";")[0] or "audio/webm"
    body, header = _multipart(fields, "speech." + _ext(content_type), ctype, audio)
    req = urllib.request.Request(base + "/audio/transcriptions", data=body, method="POST",
                                 headers={"Authorization": "Bearer " + os.environ["ASR_API_KEY"],
                                          "Content-Type": header})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return (json.load(r).get("text") or "").strip()
    except urllib.error.HTTPError as e:
        raise ASRError(f"speech service said {e.code}: {e.read()[:160].decode('utf-8', 'ignore')}")
    except Exception as e:  # network down, timeout, bad JSON
        raise ASRError(f"could not reach the speech service ({type(e).__name__})")
