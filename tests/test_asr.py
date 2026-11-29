import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

from app import asr
from app.main import app

client = TestClient(app)
SEEN = {}


class Mock(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        SEEN.update(path=self.path, auth=self.headers["Authorization"],
                    ctype=self.headers["Content-Type"], body=body)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"text": "Ramesh 500 credit"}).encode())

    def log_message(self, *a):
        pass


@pytest.fixture
def mock_asr(monkeypatch):
    srv = HTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("ASR_API_KEY", "test-key")
    monkeypatch.setenv("ASR_BASE_URL", f"http://127.0.0.1:{srv.server_port}/v1")
    yield
    srv.shutdown()


def test_off_without_key():
    r = client.post("/api/transcribe?lang=en", content=b"x" * 2000,
                    headers={"content-type": "audio/webm"})
    assert r.status_code == 503 and "ASR_API_KEY" in r.json()["detail"]
    assert client.get("/api/status").json()["asr_server"] is False


def test_transcribe_sends_proper_multipart(mock_asr):
    r = client.post("/api/transcribe?lang=ml", content=b"\x1aE\xdf\xa3" + b"x" * 2000,
                    headers={"content-type": "audio/mp4"})
    assert r.status_code == 200 and r.json()["text"] == "Ramesh 500 credit"
    assert SEEN["path"] == "/v1/audio/transcriptions" and SEEN["auth"] == "Bearer test-key"
    assert SEEN["ctype"].startswith("multipart/form-data; boundary=")
    body = SEEN["body"]
    assert b'name="language"\r\n\r\nml' in body and b'filename="speech.mp4"' in body
    assert b"Ramesh" in body  # customer names are sent as a spelling hint
    assert client.get("/api/status").json()["asr_server"] is True


def test_too_short_audio_rejected(mock_asr):
    assert client.post("/api/transcribe", content=b"x", headers={"content-type": "audio/webm"}).status_code == 400


def test_bad_provider_url_gives_clear_error(monkeypatch):
    monkeypatch.setenv("ASR_API_KEY", "k")
    monkeypatch.setenv("ASR_BASE_URL", "http://127.0.0.1:1/v1")
    with pytest.raises(asr.ASRError):
        asr.transcribe(b"x" * 2000, "audio/webm", "en")
