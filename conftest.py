import pytest


@pytest.fixture(autouse=True)
def no_real_alerts(monkeypatch):
    """.env is loaded at import, so tests must never see the real Telegram bot: alerts go to the outbox only."""
    for k in ("ALERT_TELEGRAM_BOT_TOKEN", "ALERT_TELEGRAM_CHAT_ID"):
        monkeypatch.delenv(k, raising=False)
