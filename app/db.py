"""SQLite ledger. Entries are append-only: undo adds a reversal row, nothing is deleted."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo(os.getenv("TZ", "Asia/Kolkata"))
SHOP_ID = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS shops(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, owner TEXT, language TEXT DEFAULT 'en',
  upi_id TEXT, consent_at TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS customers(
  id INTEGER PRIMARY KEY, shop_id INTEGER NOT NULL, name TEXT NOT NULL, note TEXT DEFAULT '',
  aliases TEXT DEFAULT '[]', phone TEXT DEFAULT '', created_at TEXT);
CREATE TABLE IF NOT EXISTS entries(
  id INTEGER PRIMARY KEY, shop_id INTEGER NOT NULL, customer_id INTEGER,
  type TEXT NOT NULL CHECK(type IN ('credit','payment','sale','reversal')),
  amount INTEGER NOT NULL CHECK(amount > 0),
  delta INTEGER NOT NULL,                 -- effect on what the customer owes
  item TEXT DEFAULT '', ts TEXT NOT NULL, source TEXT DEFAULT 'voice',
  transcript TEXT DEFAULT '', confirmed INTEGER NOT NULL DEFAULT 1,
  reverses_entry_id INTEGER);
CREATE TABLE IF NOT EXISTS audit_log(
  id INTEGER PRIMARY KEY, ts TEXT, action TEXT, entry_id INTEGER, detail TEXT);
"""


def now() -> datetime:
    return datetime.now(TZ)


def _path() -> str:
    p = os.getenv("DB_PATH", "data/saathi.db")
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    return p


@contextmanager
def conn():
    c = sqlite3.connect(_path())
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init_db():
    with conn() as c:
        c.executescript(SCHEMA)
        if not c.execute("SELECT 1 FROM shops WHERE id=?", (SHOP_ID,)).fetchone():
            c.execute("INSERT INTO shops(id,name,owner,upi_id,created_at) VALUES(?,?,?,?,?)",
                      (SHOP_ID, "Raman Stores", "Raman", os.getenv("DEFAULT_UPI_ID", "demo@upi"),
                       now().isoformat()))


def shop() -> dict:
    with conn() as c:
        return dict(c.execute("SELECT * FROM shops WHERE id=?", (SHOP_ID,)).fetchone())


def customers() -> list[dict]:
    with conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM customers WHERE shop_id=? ORDER BY name", (SHOP_ID,))]


def add_customer(name: str, note: str = "", aliases=None, phone: str = "") -> int:
    with conn() as c:
        cur = c.execute(
            "INSERT INTO customers(shop_id,name,note,aliases,phone,created_at) VALUES(?,?,?,?,?,?)",
            (SHOP_ID, name, note, json.dumps(aliases or [], ensure_ascii=False), phone,
             now().isoformat()))
        _audit(c, "add_customer", None, name)
        return cur.lastrowid


def customer(cid: int) -> dict | None:
    with conn() as c:
        r = c.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()
        return dict(r) if r else None


def add_entry(kind: str, amount: int, customer_id: int | None, item: str = "",
              transcript: str = "", source: str = "voice", ts: str | None = None) -> int:
    delta = {"credit": amount, "payment": -amount, "sale": 0}[kind]
    with conn() as c:
        cur = c.execute(
            "INSERT INTO entries(shop_id,customer_id,type,amount,delta,item,ts,source,transcript)"
            " VALUES(?,?,?,?,?,?,?,?,?)",
            (SHOP_ID, customer_id, kind, amount, delta, item, ts or now().isoformat(), source,
             transcript))
        _audit(c, "add_entry", cur.lastrowid, f"{kind} {amount}")
        return cur.lastrowid


def balance(cid: int) -> int:
    with conn() as c:
        return c.execute("SELECT COALESCE(SUM(delta),0) FROM entries WHERE customer_id=? "
                         "AND confirmed=1", (cid,)).fetchone()[0]


def dues() -> list[dict]:
    with conn() as c:
        rows = c.execute(
            "SELECT c.id, c.name, c.note, SUM(e.delta) AS balance FROM customers c "
            "JOIN entries e ON e.customer_id=c.id AND e.confirmed=1 WHERE c.shop_id=? "
            "GROUP BY c.id HAVING balance > 0 ORDER BY balance DESC", (SHOP_ID,))
        return [dict(r) for r in rows]


def last_undoable() -> dict | None:
    with conn() as c:
        r = c.execute(
            "SELECT e.*, c.name AS cname FROM entries e LEFT JOIN customers c ON c.id=e.customer_id "
            "WHERE e.type IN ('credit','payment','sale') AND NOT EXISTS "
            "(SELECT 1 FROM entries r WHERE r.reverses_entry_id=e.id) "
            "ORDER BY e.id DESC LIMIT 1").fetchone()
        return dict(r) if r else None


def reverse_last() -> dict | None:
    orig = last_undoable()
    if not orig:
        return None
    with conn() as c:
        c.execute(
            "INSERT INTO entries(shop_id,customer_id,type,amount,delta,item,ts,source,transcript,"
            "reverses_entry_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (SHOP_ID, orig["customer_id"], "reversal", orig["amount"], -orig["delta"], "",
             now().isoformat(), "undo", "", orig["id"]))
        _audit(c, "undo", orig["id"], f"{orig['type']} {orig['amount']}")
    return orig


def ledger() -> list[dict]:
    with conn() as c:
        rows = c.execute(
            "SELECT c.id, c.name, c.note, COALESCE(SUM(e.delta),0) AS balance, MAX(e.ts) AS last_ts "
            "FROM customers c LEFT JOIN entries e ON e.customer_id=c.id AND e.confirmed=1 "
            "WHERE c.shop_id=? GROUP BY c.id ORDER BY balance DESC, c.name", (SHOP_ID,))
        return [dict(r) for r in rows]


def history(cid: int, limit: int = 20) -> list[dict]:
    with conn() as c:
        return [dict(r) for r in c.execute(
            "SELECT id,type,amount,item,ts FROM entries WHERE customer_id=? ORDER BY id DESC LIMIT ?",
            (cid, limit))]


def summary(day: str | None = None) -> dict:
    day = day or now().date().isoformat()
    live = "NOT EXISTS (SELECT 1 FROM entries r WHERE r.reverses_entry_id=e.id)"
    with conn() as c:
        def total(kind):
            return c.execute(
                f"SELECT COALESCE(SUM(amount),0) FROM entries e WHERE type=? AND ts LIKE ? AND {live}",
                (kind, day + "%")).fetchone()[0]
        credit, paid, cash = total("credit"), total("payment"), total("sale")
    return {"date": day, "sales": cash + credit, "cash_sales": cash, "credit": credit,
            "collected": paid, "top_dues": dues()[:3]}


def wipe(keep_shop: bool = True):
    with conn() as c:
        c.executescript("DELETE FROM entries; DELETE FROM customers; DELETE FROM audit_log;")
        if not keep_shop:
            c.execute("DELETE FROM shops")


def _audit(c, action, entry_id, detail):
    c.execute("INSERT INTO audit_log(ts,action,entry_id,detail) VALUES(?,?,?,?)",
              (now().isoformat(), action, entry_id, detail))
