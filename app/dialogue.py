"""Dialogue manager: a small state machine. Only this module decides when money is saved.

Rule: nothing is written to the ledger until the shopkeeper says yes to a read-back.
The AI fallback (if any) can only suggest a reading; it never saves anything.
"""
import json
import os
import threading
from urllib.parse import quote

from . import db, i18n, llm, nlu, numparse

SESSIONS: dict[str, dict] = {}
LOCK = threading.Lock()
LARGE = lambda: int(os.getenv("HIGH_VALUE_THRESHOLD", "5000"))  # noqa: E731


def _session(sid: str) -> dict:
    return SESSIONS.setdefault(sid, {"state": "IDLE", "p": {}, "fails": 0})


def reset_sessions():
    SESSIONS.clear()


def _btn(lang, key, value=None):
    return {"label": i18n.t(lang, "b_" + key), "value": value or key}


def _reply(s, lang, key, state=None, card=None, choices=None, extra=None, **kw):
    if state:
        s["state"] = state
    out = {"reply": i18n.t(lang, key, **kw), "lang": lang, "state": s["state"], "card": card,
           "choices": choices or [], "undo": db.last_undoable() is not None}
    if state == "IDLE":
        s["p"] = {}
    if extra:
        out.update(extra)
    return out


def _yesno(lang):
    return [_btn(lang, "yes"), _btn(lang, "no")]


def _card(p):
    return {"customer": p.get("cname"), "amount": p.get("amount"), "type": p.get("type"),
            "item": p.get("item", ""), "large": (p.get("amount") or 0) > LARGE()}


def handle(sid: str, text: str, lang: str = "en") -> dict:
    with LOCK:
        s = _session(sid)
        text = (text or "").strip()
        if not text:
            return _reply(s, lang, "greet")
        if nlu.is_cancel(text) and s["state"] != "IDLE":
            return _reply(s, lang, "cancelled", state="IDLE")
        state = s["state"]
        if state == "CONFIRM":
            return _confirm(s, text, lang)
        if state == "CORRECT":
            return _correct(s, text, lang)
        if state == "DISAMBIG":
            return _disambig(s, text, lang)
        if state == "NEWCUST":
            return _newcust(s, text, lang)
        if state == "TYPE":
            return _type(s, text, lang)
        if state == "AMOUNT":
            return _amount(s, text, lang)
        if state == "NAME":
            return _name(s, text, lang)
        if state == "TONE":
            return _tone(s, text, lang)
        return _idle(s, text, lang)


# --- idle: read what the person said -------------------------------------------------
def _idle(s, text, lang):
    r = nlu.parse(text)
    intent = r["intent"]
    if intent is None and llm.enabled():
        ai = llm.parse(text)
        if ai and ai.get("intent") not in (None, "none"):
            r = {"intent": ai["intent"], "name": ai.get("name") or r["name"],
                 "item": ai.get("item") or "", "amounts": ai.get("amounts", [])}
            intent = r["intent"]
    if intent is None:
        s["fails"] += 1
        return _reply(s, lang, "fail2" if s["fails"] >= 2 else "not_understood")
    s["fails"] = 0
    if intent == "undo":
        return _undo(s, lang)
    if intent == "dues":
        return _dues(s, lang)
    if intent == "summary":
        return _summary(s, lang)
    p = {"kind": "entry", "name": r["name"], "item": r["item"], "amounts": r["amounts"],
         "text": text, "type": None}
    if intent in ("credit", "payment", "sale"):
        p["type"] = intent
    elif intent == "balance":
        p["kind"] = "balance"
    elif intent == "reminder":
        p["kind"] = "reminder"
    s["p"] = p
    if p["kind"] != "entry" and not p["name"]:
        return _reply(s, lang, "ask_name", state="NAME")
    return _advance(s, lang)


def _undo(s, lang):
    orig = db.reverse_last()
    if not orig:
        return _reply(s, lang, "undo_none", state="IDLE")
    desc = f"{orig['cname'] or orig['type']} {i18n.inr(orig['amount'])}"
    return _reply(s, lang, "undo_done", state="IDLE", desc=desc)


def _dues_text(items):
    return ", ".join(f"{d['name']} {i18n.inr(d['balance'])}" for d in items)


def _dues(s, lang):
    top = db.dues()[:3]
    if not top:
        return _reply(s, lang, "dues_none", state="IDLE")
    return _reply(s, lang, "dues_list", state="IDLE", items=_dues_text(top), extra={"open_tab": "dues"})


def _summary(s, lang):
    d = db.summary()
    kw = dict(sales=i18n.inr(d["sales"]), credit=i18n.inr(d["credit"]),
              collected=i18n.inr(d["collected"]))
    if d["top_dues"]:
        return _reply(s, lang, "summary", state="IDLE", items=_dues_text(d["top_dues"][:2]),
                      extra={"open_tab": "today"}, **kw)
    return _reply(s, lang, "summary_nodues", state="IDLE", extra={"open_tab": "today"}, **kw)


# --- advance: ask for the next missing piece, one question at a time -----------------
def _advance(s, lang):
    p = s["p"]
    if p["kind"] == "entry" and p["type"] == "sale":
        pass  # cash sale needs no customer
    elif not p.get("cid"):
        if not p.get("name"):
            return _reply(s, lang, "ask_name", state="NAME")
        cands = nlu.match_customers(p["name"], db.customers(), p.get("item", ""))
        if not cands:
            if p["kind"] != "entry":
                name = nlu.display_name(p["name"])
                return _reply(s, lang, "unknown_customer", state="IDLE", name=name)
            p["name"] = nlu.display_name(p["name"])
            return _reply(s, lang, "ask_new", state="NEWCUST", choices=_yesno(lang), name=p["name"])
        if len(cands) > 1:
            p["cands"] = [c["id"] for c in cands]
            ch = [{"label": f"{c['name']} ({c['note']})" if c["note"] else c["name"],
                   "value": str(i + 1)} for i, c in enumerate(cands)]
            return _reply(s, lang, "ask_which", state="DISAMBIG", choices=ch, name=cands[0]["name"])
        p["cid"], p["cname"] = cands[0]["id"], cands[0]["name"]
    if p["kind"] == "balance":
        bal = db.balance(p["cid"])
        key, kw = ("balance_owes", {"bal": i18n.inr(bal)}) if bal > 0 else ("balance_clear", {})
        return _reply(s, lang, key, state="IDLE", name=p["cname"], extra={"open_tab": "ledger"}, **kw)
    if p["kind"] == "reminder":
        if db.balance(p["cid"]) <= 0:
            return _reply(s, lang, "balance_clear", state="IDLE", name=p["cname"])
        return _reply(s, lang, "tone", state="TONE",
                      choices=[_btn(lang, "gentle"), _btn(lang, "firm")])
    if not p.get("type"):
        return _reply(s, lang, "ask_type", state="TYPE",
                      choices=[_btn(lang, "credit"), _btn(lang, "paid", "paid")])
    if not p.get("amount"):
        amts = p.get("amounts", [])
        if len(amts) == 1:
            p["amount"] = amts[0]
        elif len(amts) > 1:
            ch = [{"label": i18n.inr(a), "value": str(a)} for a in amts[:3]]
            return _reply(s, lang, "ask_amount_choice", state="AMOUNT", choices=ch)
        else:
            return _reply(s, lang, "ask_amount", state="AMOUNT")
    key = {"credit": "confirm_credit", "payment": "confirm_payment", "sale": "confirm_sale"}[p["type"]]
    return _reply(s, lang, key, state="CONFIRM", card=_card(p), choices=_yesno(lang),
                  name=p.get("cname"), amt=i18n.inr(p["amount"]))


# --- state handlers ---------------------------------------------------------------------
def _confirm(s, text, lang):
    p = s["p"]
    yn = nlu.yes_no(text)
    amts = numparse.extract(text)
    if amts and yn != "yes":  # "no, 600" or just "600" fixes the amount
        p["amount"], p["large_ok"] = amts[0], False
        return _advance(s, lang)
    if yn == "yes":
        if p["amount"] > LARGE() and not p.get("large_ok"):
            p["large_ok"] = True
            return _reply(s, lang, "confirm_large", card=_card(p), choices=_yesno(lang),
                          amt=i18n.inr(p["amount"]))
        return _commit(s, lang)
    if yn == "no":
        p["field"] = None
        return _reply(s, lang, "ask_correct", state="CORRECT",
                      choices=[_btn(lang, "name"), _btn(lang, "amount"), _btn(lang, "type")])
    return _reply(s, lang, "yesno", card=_card(p), choices=_yesno(lang))


def _commit(s, lang):
    p = s["p"]
    eid = db.add_entry(p["type"], p["amount"], p.get("cid"), p.get("item", ""), p.get("text", ""))
    amt = i18n.inr(p["amount"])
    if p["type"] == "sale":
        return _reply(s, lang, "done_sale", state="IDLE", amt=amt, extra={"saved_id": eid})
    bal = db.balance(p["cid"])
    name = p["cname"]
    if bal > 0:
        return _reply(s, lang, "done_owes", state="IDLE", name=name, bal=i18n.inr(bal),
                      extra={"saved_id": eid, "open_tab": None})
    return _reply(s, lang, "done_clear", state="IDLE", name=name, extra={"saved_id": eid})


def _correct(s, text, lang):
    p = s["p"]
    low = {t.lower() for t in nlu.tokens(text)}
    amts = numparse.extract(text)
    if p.get("field") == "amount" or (amts and p.get("field") is None):
        if amts:
            p["amount"], p["large_ok"] = amts[0], False
            return _advance(s, lang)
        return _reply(s, lang, "ask_value_amount")
    if p.get("field") == "name":
        n, _ = nlu.name_and_item(text)
        if n:
            p.update(name=n, cid=None, cname=None)
            return _advance(s, lang)
        return _reply(s, lang, "ask_value_name")
    for kind in ("credit", "payment"):
        if low & nlu.KW[kind] or ("paid" in low and kind == "payment"):
            p["type"] = kind
            return _advance(s, lang)
    if low & {"amount", "thuka", "rakam", "തുക", "रकम", "राशि"}:
        p["field"] = "amount"
        return _reply(s, lang, "ask_value_amount")
    if low & {"name", "naam", "peru", "പേര്", "नाम"}:
        p["field"] = "name"
        return _reply(s, lang, "ask_value_name")
    if low & {"type", "tharam", "തരം", "प्रकार"}:
        p["type"] = None
        return _advance(s, lang)
    n, _ = nlu.name_and_item(text)  # anything else is taken as a new name
    if n:
        p.update(name=n, cid=None, cname=None)
        return _advance(s, lang)
    return _reply(s, lang, "ask_correct", choices=[_btn(lang, "name"), _btn(lang, "amount"), _btn(lang, "type")])


def _disambig(s, text, lang):
    p = s["p"]
    cands = [db.customer(i) for i in p.get("cands", [])]
    pick = None
    for tok in nlu.tokens(text):
        if tok.isdigit() and 1 <= int(tok) <= len(cands):
            pick = cands[int(tok) - 1]
    if not pick:
        for c in cands:
            if c["note"] and any(w in nlu.norm(text) for w in nlu.norm(c["note"]).split()):
                pick = c
    if not pick:
        ch = [{"label": f"{c['name']} ({c['note']})" if c["note"] else c["name"],
               "value": str(i + 1)} for i, c in enumerate(cands)]
        return _reply(s, lang, "ask_which", choices=ch, name=cands[0]["name"])
    p["cid"], p["cname"] = pick["id"], pick["name"]
    return _advance(s, lang)


def _newcust(s, text, lang):
    p = s["p"]
    yn = nlu.yes_no(text)
    if yn == "yes":
        p["cid"] = db.add_customer(p["name"])
        p["cname"] = p["name"]
        return _advance(s, lang)
    if yn == "no":
        return _reply(s, lang, "ask_name", state="NAME")
    return _reply(s, lang, "yesno", choices=_yesno(lang))


def _type(s, text, lang):
    p = s["p"]
    low = {t.lower() for t in nlu.tokens(text)}
    if low & nlu.KW["payment"] or "paid" in low:
        p["type"] = "payment"
    elif low & nlu.KW["credit"]:
        p["type"] = "credit"
    else:
        return _reply(s, lang, "ask_type", choices=[_btn(lang, "credit"), _btn(lang, "paid", "paid")])
    return _advance(s, lang)


def _amount(s, text, lang):
    amts = numparse.extract(text)
    if not amts:
        return _reply(s, lang, "ask_amount")
    s["p"]["amount"] = amts[0]
    s["p"]["amounts"] = [amts[0]]
    return _advance(s, lang)


def _name(s, text, lang):
    n, item = nlu.name_and_item(text)
    if not n:
        return _reply(s, lang, "ask_name")
    s["p"].update(name=n, item=item or s["p"].get("item", ""), cid=None)
    return _advance(s, lang)


def _tone(s, text, lang):
    p = s["p"]
    low = {t.lower() for t in nlu.tokens(text)}
    tone = "firm" if low & {"firm", "strict", "kadak", "कर्शനം", "सख़्त", "സख्त", "കർശനം"} else (
        "gentle" if low & {"gentle", "soft", "polite", "naram", "नरम", "സൗമ്യം", "സൗമ്യമായി"} else None)
    if not tone:
        return _reply(s, lang, "tone", choices=[_btn(lang, "gentle"), _btn(lang, "firm")])
    cust, shop = db.customer(p["cid"]), db.shop()
    amt = db.balance(p["cid"])
    msg = i18n.t(lang, "rem_" + tone, name=cust["name"], shop=shop["name"], amt=i18n.inr(amt),
                 upi=shop["upi_id"])
    phone = "".join(ch for ch in (cust.get("phone") or "") if ch.isdigit())
    wa = f"https://wa.me/{phone}?text={quote(msg)}"
    upi = f"upi://pay?pa={quote(shop['upi_id'])}&pn={quote(shop['name'])}&am={amt}&cu=INR"
    return _reply(s, lang, "reminder_ready", state="IDLE", name=cust["name"],
                  extra={"reminder": {"message": msg, "wa_link": wa, "upi_link": upi, "tone": tone}})
