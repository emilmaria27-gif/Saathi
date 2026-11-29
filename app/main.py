"""Saathi API + static front end. Run: uvicorn app.main:app --port 3000"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import asr, db, dialogue, i18n, llm, seed

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

@asynccontextmanager
async def lifespan(_app):
    db.init_db()
    if os.getenv("SEED_DEMO", "true").lower() == "true":
        seed.seed()
    yield


app = FastAPI(title="Saathi", version="0.1.0", lifespan=lifespan)


class Turn(BaseModel):
    text: str = Field(default="", max_length=500)
    lang: str = "en"
    session_id: str = "default"


@app.post("/api/turn")
def turn(t: Turn):
    lang = t.lang if t.lang in i18n.LANGS else "en"
    return dialogue.handle(t.session_id, t.text, lang)


@app.get("/api/status")
def status():
    return {"app": "saathi", "ai_fallback": llm.enabled(), "shop": db.shop()["name"],
            "languages": i18n.LANGS, "large_amount_threshold": dialogue.LARGE(),
            "ai_note": "AI fallback on" if llm.enabled() else "key not set: rule-based parser only",
            "asr_server": asr.enabled()}


@app.post("/api/transcribe")
async def transcribe(request: Request, lang: str = "en"):
    """Raw audio in the body (webm, mp4, ogg, wav). Returns {"text": ...}."""
    if not asr.enabled():
        raise HTTPException(503, "Server speech is off: ASR_API_KEY is not set.")
    audio = await request.body()
    if len(audio) < 500 or len(audio) > 8_000_000:
        raise HTTPException(400, "Audio too short or too large.")
    try:
        text = await run_in_threadpool(asr.transcribe, audio,
                                       request.headers.get("content-type", "audio/webm"), lang)
    except asr.ASRError as e:
        raise HTTPException(502, str(e))
    return {"text": text}


@app.get("/api/greeting")
def greeting(lang: str = "en"):
    return {"reply": i18n.t(lang if lang in i18n.LANGS else "en", "greet")}


@app.get("/api/ledger")
def ledger():
    return {"customers": db.ledger()}


@app.get("/api/customers/{cid}/history")
def history(cid: int):
    return {"entries": db.history(cid)}


@app.get("/api/dues")
def dues():
    return {"dues": db.dues()}


@app.get("/api/summary")
def summary():
    return db.summary()


@app.post("/api/demo/reset")
def demo_reset():
    db.wipe()
    seed.seed()
    dialogue.reset_sessions()
    return {"ok": True}


@app.delete("/api/data")
def delete_data():
    """'Delete my data': removes every customer and entry for the shop."""
    db.wipe()
    dialogue.reset_sessions()
    return {"ok": True}


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/")
def index():
    return FileResponse(FRONTEND / "index.html")


app.mount("/", StaticFiles(directory=FRONTEND), name="static")
