import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings
from app.services.gemini_client import execute_with_gemini_failover


def test_failover_switches_to_backup_key(monkeypatch):
    settings = get_settings()
    assert len(settings.gemini_api_keys) == 2

    seen_keys = []

    class FakeClient:
        def __init__(self, api_key: str):
            self.api_key = api_key

    monkeypatch.setattr("app.services.gemini_client.genai.Client", FakeClient)

    def operation(client):
        seen_keys.append(client.api_key)
        if client.api_key == settings.GEMINI_API_KEY:
            raise TimeoutError("Simulated token/rate limit timeout on primary key")
        return "backup-ok"

    result = execute_with_gemini_failover(operation, retries_per_key=1)
    assert result == "backup-ok"
    assert seen_keys == [settings.GEMINI_API_KEY, settings.GEMINI_API_KEY_BACKUP]


def test_backup_key_live_gemini_call():
    settings = get_settings()
    assert settings.GEMINI_API_KEY_BACKUP
    from google import genai

    client = genai.Client(api_key=settings.GEMINI_API_KEY_BACKUP)
    resp = client.models.generate_content(
        model=settings.CHAT_MODEL,
        contents="Reply with just OK",
    )
    assert "OK" in (resp.text or "").upper()
