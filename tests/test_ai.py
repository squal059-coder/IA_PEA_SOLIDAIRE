import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ia_pea import ai  # noqa: E402

RECEIVED = {}


class FakeOpenAI(BaseHTTPRequestHandler):
    def do_POST(self):
        RECEIVED["path"] = self.path
        RECEIVED["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        RECEIVED["auth"] = self.headers.get("Authorization")
        out = json.dumps({"choices": [{"message": {"content": "Bonjour, réponse test."}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):
        pass


@pytest.fixture
def server(monkeypatch):
    srv = HTTPServer(("127.0.0.1", 0), FakeOpenAI)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/v1"
    monkeypatch.setenv("OLLAMA_BASE_URL", url)
    monkeypatch.setenv("GROQ_BASE_URL", url)
    yield
    srv.shutdown()


def test_ollama_chat(server):
    reply = ai.chat("Ollama (local, gratuit)", [{"role": "user", "content": "Salut"}])
    assert reply == "Bonjour, réponse test."
    assert RECEIVED["path"] == "/v1/chat/completions"
    assert RECEIVED["auth"] is None


def test_online_provider_sends_key(server, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "cle-test")
    ai.chat("Groq (en ligne)", [{"role": "user", "content": "Salut"}])
    assert RECEIVED["auth"] == "Bearer cle-test"


def test_missing_key_is_reported(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    ready, msg = ai.provider_status("Google Gemini (en ligne)")
    assert not ready and "GEMINI_API_KEY" in msg
    with pytest.raises(ai.AIError):
        ai.chat("Google Gemini (en ligne)", [])


def test_unreachable_service(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:9/v1")
    with pytest.raises(ai.AIError, match="Impossible de joindre"):
        ai.chat("Ollama (local, gratuit)", [], timeout=2)


def test_ask_enforces_quota_and_records(server, monkeypatch):
    from ia_pea import accounts, db
    from ia_pea.session import Ctx

    engine = db.main_engine()
    accounts.set_setting(engine, "ai_min_interval_s", 0)
    user = accounts.upsert_user(engine, "quota@test.fr", "Q")
    ctx = Ctx("compte", engine, user, {**accounts.get_plan(engine, "gratuit"), "ai_daily": 2})
    msgs = [{"role": "user", "content": "Bonjour"}]
    assert ai.ask(ctx, "Ollama (local, gratuit)", msgs) == "Bonjour, réponse test."
    ai.ask(ctx, "Ollama (local, gratuit)", msgs)
    with pytest.raises(ai.AIError, match="Quota"):
        ai.ask(ctx, "Ollama (local, gratuit)", msgs)
    assert accounts.ai_usage_today(engine, user["id"]) == 2
    assert ai.remaining(ctx) == (0, 2)
    sys_prompt = RECEIVED["body"]["messages"][0]["content"] if RECEIVED["body"]["messages"][0]["role"] == "system" else ""
    assert sys_prompt == "" or "français" in sys_prompt
