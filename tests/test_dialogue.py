from app import db


def cid(name, note=""):
    return next(c["id"] for c in db.customers() if c["name"] == name and c["note"] == note)


def test_nothing_saved_before_yes(say):
    before = db.balance(cid("Ramesh", "tea stall"))
    r = say("Ramesh 500 rupees credit")
    assert r["state"] == "CONFIRM" and r["card"]["amount"] == 500
    assert db.balance(cid("Ramesh", "tea stall")) == before  # still unsaved
    r = say("yes")
    assert r["state"] == "IDLE" and "1,200" in r["reply"]


def test_payment_reduces_balance(say):
    say("Ramesh gave 300")
    r = say("yes")
    assert "400" in r["reply"] and db.balance(cid("Ramesh", "tea stall")) == 400


def test_no_then_new_amount(say):
    say("Suma 100 credit")
    r = say("no 120")
    assert r["state"] == "CONFIRM" and r["card"]["amount"] == 120


def test_no_then_pick_field(say):
    say("Suma 100 credit")
    r = say("no")
    assert r["state"] == "CORRECT"
    say("amount")
    r = say("250")
    assert r["card"]["amount"] == 250


def test_ambiguous_name_asks_which(say):
    r = say("Anil 200 credit")
    assert r["state"] == "DISAMBIG" and len(r["choices"]) == 2
    r = say("2")
    assert r["state"] == "CONFIRM"
    say("yes")
    assert db.balance(cid("Anil", "school")) == 500


def test_ambiguity_resolved_by_hint_in_sentence(say):
    r = say("Anil driver 200 credit")
    assert r["state"] == "CONFIRM"


def test_new_customer_flow(say):
    r = say("Gopi 90 credit")
    assert r["state"] == "NEWCUST"
    say("yes")
    r = say("yes")
    assert "Gopi" in r["reply"] and "90" in r["reply"]


def test_missing_type_and_amount_are_asked_not_guessed(say):
    assert say("Suma 400")["state"] == "TYPE"
    assert say("credit")["state"] == "CONFIRM"
    say("cancel")
    assert say("Joseph credit")["state"] == "AMOUNT"


def test_two_amounts_ask_which(say):
    r = say("Suma 500 or 5000 credit")
    assert r["state"] == "AMOUNT" and len(r["choices"]) == 2


def test_large_amount_needs_double_confirmation(say):
    say("Suma 6000 credit")
    r = say("yes")
    assert r["state"] == "CONFIRM" and "Large" in r["reply"]
    r = say("yes")
    assert r["state"] == "IDLE"


def test_undo_adds_reversal_and_keeps_history(say):
    say("Ramesh 500 credit")
    say("yes")
    r = say("undo")
    assert "Removed" in r["reply"]
    assert db.balance(cid("Ramesh", "tea stall")) == 700
    with db.conn() as c:
        assert c.execute("SELECT COUNT(*) FROM entries WHERE type='reversal'").fetchone()[0] == 1


def test_balance_dues_summary(say):
    assert "700" in say("how much does Ramesh owe")["reply"]
    assert "Ramesh" in say("who owes me")["reply"]
    assert "Today" in say("summary")["reply"]


def test_reminder_flow_builds_whatsapp_link(say):
    assert say("remind Ramesh")["state"] == "TONE"
    r = say("firm")
    assert r["reminder"]["wa_link"].startswith("https://wa.me/") and "STOP" in r["reminder"]["message"]


def test_cancel_and_unknown_input(say):
    say("Suma 100 credit")
    assert say("cancel")["state"] == "IDLE"
    say("blah")
    assert "Type it" in say("blah blah")["reply"]


def test_hindi_and_malayalam_script(say):
    assert say("रमेश ने 300 दिए", "hi")["card"]["type"] == "payment"
    say("no")
    say("cancel")
    r = say("രമേഷ് 500 രൂപ കടം", "ml")
    assert r["card"]["amount"] == 500 and r["card"]["type"] == "credit"


def test_cash_sale_needs_no_customer(say):
    r = say("sold 200 cash")
    assert r["state"] == "CONFIRM" and r["card"]["type"] == "sale"
    assert "saved" in say("yes")["reply"].lower()
