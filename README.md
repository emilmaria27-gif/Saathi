# Saathi: a voice ledger for shopkeepers

Say it, and it's written. A shopkeeper speaks one sentence ("Ramesh, 500 rupees, credit"),
Saathi reads it back, saves it only after a yes, and then tells them who owes what, drafts a
polite payment reminder, and gives a spoken summary of the day.

Built for the **India Runs on Voice** hackathon (Scaler x Wispr Flow), small-business track.
This is a working prototype, not a full product.

## Run it (one command, no keys)

```bash
docker compose up --build
# open http://localhost:3000
```

No `.env` file and no API keys are needed. Demo shop data loads on first start.

> **Open it at `http://localhost:3000` in Chrome** to use the microphone. Chrome blocks the mic on
> other addresses such as `0.0.0.0` or a plain-http IP. Typing in the text box and the sample
> sentence buttons work on any address, so every feature can be tried without a microphone.

Without Docker:

```bash
pip install -r requirements.txt
uvicorn app.main:app --port 3000
```

Tests: `pip install -r requirements-dev.txt && pytest` (53 tests).

## What works

| Say (English / Hindi / Malayalam) | What happens |
|---|---|
| "Ramesh nu 500 rupa ari, kadam" | Reads back, saves credit after "yes" |
| "Ramesh gave 300" | Records a payment, speaks the new balance |
| "How much does Ramesh owe?" | Speaks the balance |
| "Who owes me?" | Speaks the top three dues |
| "Remind Ramesh" | Asks gentle or firm, drafts a message, opens WhatsApp prefilled |
| "Undo" | Adds a reversal entry (nothing is ever deleted) |
| "Today summary" | Sales, new credit, collected, top dues |
| "Sold 200 cash" | Logs a cash sale |

Voice in: browser speech recognition (Chrome or Edge). Voice out: browser speech synthesis.
Typing or dictating (for example with **Wispr Flow**) into the text box runs the exact same flow.

## How it handles mistakes

- **Nothing is saved without a yes** to a read-back, and amounts above 5,000 need two.
- **Amounts come from a rule-based number parser** (`app/numparse.py`), not from an AI model.
- Two amounts in one sentence: asks which. Missing amount or type: asks, never guesses.
- Same name twice (two Anils): asks "Which Anil?" with buttons.
- Unknown name: asks before adding a new customer.
- "No, 600" fixes the amount in place; "no" opens a name/amount/type fix.
- Silence, no mic, or no speech service: falls back to the text box.
- Undo adds a reversal row, so the ledger stays auditable.

## Speech setup (read this if the mic fails)

Two speech engines, chosen automatically:

1. **Browser speech** (default on Chrome/Edge desktop and Android Chrome). Free, needs internet.
   It does **not** work in Chrome on iPhone, Brave or Firefox, or behind some VPNs/firewalls.
   Errors now show the exact code, for example `network`.
2. **Server speech** (works in any browser, including Chrome on iPhone). The page records audio
   and the server transcribes it. Enable it with a key for any OpenAI-compatible endpoint:

```bash
ASR_API_KEY=your-key docker compose up --build
# other providers: ASR_BASE_URL=... ASR_MODEL=...   (see .env.example)
```

The app switches to server speech by itself when browser speech fails, or you can force it in
Settings. The microphone needs **https or localhost**: to try on a phone, serve the app through
an https tunnel or deploy it. Without any key the app still starts; typing and dictation work.

## Deploy to a public https link (optional)

The Dockerfile listens on the `PORT` variable if the host sets one, otherwise on 3000.
On Render: New > Web Service > connect this repo > Runtime: Docker > add `ASR_API_KEY` under
Environment (never in the repo) > Deploy. Free instances sleep after about 15 minutes idle, so
the first visit can take a minute to wake, and the demo database resets on each restart.

## Optional AI fallback

If `ANTHROPIC_API_KEY` is set, sentences the rules cannot read are sent to a model for a
structured reading. Its amount must also appear in the rule parser's output or it is dropped.
Without a key the app shows "key not set" and uses rules only. This path is **untested**
against the live API.

## Layout

```
app/        FastAPI backend: numparse, nlu, dialogue (state machine), db, i18n, llm, seed
frontend/   Plain HTML/CSS/JS (no build step): mic, confirmation card, ledger tabs
tests/      53 tests: number parsing, dialogue flows, API, speech endpoint
docs/       Submission text, demo script, Wispr Flow notes, pitch deck
```

## Known limits

- Browser speech recognition quality varies by language and noise. Real-shop audio testing is next.
- Hindi and Malayalam number words and sentences are a first draft and need native review.
- No WhatsApp Business API: reminders open WhatsApp with a prefilled message.
- One demo shop, no login, no real payments.
- Not yet reviewed for India's data-protection law (DPDP Act 2023) before real launch.


Copyright (c) 2026 Emil Maria Sebastian. All rights reserved.
