"""Demo shop data so the app is useful on first start."""
from datetime import timedelta

from . import db


def seed():
    if db.customers():
        return
    people = {
        "Ramesh": db.add_customer("Ramesh", "tea stall", ["രമേഷ്", "रमेश"]),
        "Suma": db.add_customer("Suma", "", ["സുമ", "सुमा"]),
        "Anil D": db.add_customer("Anil", "driver", ["അനിൽ", "अनिल"]),
        "Anil S": db.add_customer("Anil", "school", ["അനിൽ"]),
        "Fathima": db.add_customer("Fathima", "", ["ഫാത്തിമ", "फातिमा"]),
        "Joseph": db.add_customer("Joseph", "", ["ജോസഫ്", "जोसेफ"]),
        "Babu": db.add_customer("Babu", "", ["ബാബു", "बाबू"]),
        "Latha": db.add_customer("Latha", "", ["ലത", "लता"]),
    }
    t = db.now()
    rows = [  # (who, kind, amount, item, days_ago)
        ("Ramesh", "credit", 700, "rice", 4), ("Suma", "credit", 650, "oil", 3),
        ("Anil D", "credit", 400, "tea", 3), ("Anil D", "payment", 150, "", 1),
        ("Anil S", "credit", 300, "notebooks", 2), ("Fathima", "credit", 900, "groceries", 5),
        ("Fathima", "payment", 300, "", 2), ("Joseph", "credit", 250, "sugar", 2),
        ("Babu", "credit", 1100, "groceries", 6), ("Babu", "payment", 500, "", 1),
        ("Latha", "credit", 180, "milk", 1),
        ("Suma", "credit", 120, "soap", 0), ("Joseph", "payment", 100, "", 0),
    ]
    for who, kind, amt, item, ago in rows:
        ts = (t - timedelta(days=ago, minutes=ago * 7)).isoformat()
        db.add_entry(kind, amt, people[who], item, source="seed", ts=ts)
    for amt in (350, 420, 275):
        db.add_entry("sale", amt, None, "cash sale", source="seed")
