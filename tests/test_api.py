from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_main_screen_loads_without_keys():
    r = client.get("/")
    assert r.status_code == 200 and "Saathi" in r.text


def test_status_reports_key_not_set():
    s = client.get("/api/status").json()
    assert s["ai_fallback"] is False and "key not set" in s["ai_note"]


def test_turn_endpoint_and_ledger():
    r = client.post("/api/turn", json={"text": "Ramesh 500 credit", "lang": "en", "session_id": "a"})
    assert r.json()["state"] == "CONFIRM"
    client.post("/api/turn", json={"text": "yes", "session_id": "a"})
    names = {c["name"]: c["balance"] for c in client.get("/api/ledger").json()["customers"]}
    assert names["Ramesh"] == 1200


def test_delete_data():
    assert client.delete("/api/data").json()["ok"]
    assert client.get("/api/ledger").json()["customers"] == []
