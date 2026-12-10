"""Copied from 03_code/alerts/alerts.py; only the outbox default moved to logs/ (gitignored).

Counselor alert channel for the Group 2 chatbot (demo version).

Sends a private Telegram message to the on-call phone when a case reaches elevated
or severe risk. The alert carries no student words, no name, and no IP address:
only a random case id, the risk level, the category code, the campus, and a time.
The counselor opens the dashboard to see the case details, which stay on the
local machine.

Setup (once):
1. In Telegram, message @BotFather, send /newbot, copy the bot token.
2. Send any message to the new bot from your own Telegram account.
3. Open https://api.telegram.org/bot<TOKEN>/getUpdates and copy "chat":{"id": ...}.
4. Set environment variables:
       ALERT_TELEGRAM_BOT_TOKEN=<token>
       ALERT_TELEGRAM_CHAT_ID=<chat id>
       ALERT_DASHBOARD_URL=http://localhost:8501/?page=counselor   (optional)
       ALERT_DIGEST_MINUTES=0     (0 sends elevated cases at once, as in the class demo)

If the token or chat id is missing, alerts go to alerts_outbox.jsonl and the
console, so a demo never crashes because of the alert channel.
"""
from __future__ import annotations

import json
import os
import secrets
import socket
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import requests

ALERT_LEVELS = {"elevated", "severe"}
OUTBOX = Path(os.environ.get("ALERT_OUTBOX", Path(__file__).resolve().parent.parent / "logs" / "alerts_outbox.jsonl"))
TELEGRAM_URL = "https://api.telegram.org/bot{token}/sendMessage"


def new_case_id() -> str:
    """Random, non-reversible case id. Never derived from the student or session."""
    return "C-" + secrets.token_hex(4).upper()


@dataclass
class Alert:
    case_id: str
    risk_level: str          # elevated | severe
    category: str            # taxonomy code, never free text
    campus: str              # university_id from the resource library
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
    rule_fired: str | None = None   # e.g. keyword_model_mismatch

    def text(self, dashboard_url: str | None) -> str:
        head = "SEVERE risk case" if self.risk_level == "severe" else "Elevated risk case"
        lines = [
            f"[Group 2 demo] {head}",
            f"Case: {self.case_id}",
            f"Category: {self.category}",
            f"Campus: {self.campus}",
            f"Time (UTC): {self.created_at}",
        ]
        if self.rule_fired:
            lines.append(f"Flag: {self.rule_fired}")
        lines.append("Crisis resources were already shown to the student.")
        lines.append("Open the dashboard to Confirm, Downgrade, or Take over.")
        if dashboard_url:   # the counselor page, even when .env holds only the app's base address
            lines.append(dashboard_url if "page=counselor" in dashboard_url else dashboard_url.rstrip("/") + "/?page=counselor")
        return "\n".join(lines)


def lan_ip() -> str | None:
    """This laptop's address on the current Wi-Fi (no packet is sent)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError:
        return None


def phone_reachable(url: str | None, ip: str | None = None) -> str | None:
    """'localhost' in a link means the phone itself, so swap in the laptop's Wi-Fi address (it changes per network)."""
    if not url:
        return url
    for host in ("localhost", "127.0.0.1"):
        if f"//{host}" in url and (ip := ip or lan_ip()):
            return url.replace(f"//{host}", f"//{ip}", 1)
    return url


class AlertSender:
    def __init__(self, token: str | None = None, chat_id: str | None = None,
                 dashboard_url: str | None = None, digest_minutes: float | None = None,
                 session: requests.Session | None = None):
        self.token = token or os.environ.get("ALERT_TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id or os.environ.get("ALERT_TELEGRAM_CHAT_ID")
        self.dashboard_url = phone_reachable(dashboard_url or os.environ.get("ALERT_DASHBOARD_URL"))
        self.digest_minutes = float(os.environ.get("ALERT_DIGEST_MINUTES", 0)) if digest_minutes is None else digest_minutes
        self.session = session or requests.Session()
        self._pending: list[Alert] = []
        self._lock = threading.Lock()
        self._last_flush = time.time()

    @property
    def telegram_ready(self) -> bool:
        return bool(self.token and self.chat_id)

    def notify(self, alert: Alert) -> dict:
        """Severe cases go out at once. Elevated cases go out at once or join a digest."""
        if alert.risk_level not in ALERT_LEVELS:
            raise ValueError(f"alerts only cover {sorted(ALERT_LEVELS)}, got {alert.risk_level!r}")
        if alert.risk_level == "severe" or self.digest_minutes <= 0:
            return self._send(alert.text(self.dashboard_url), [alert])
        with self._lock:
            self._pending.append(alert)
        return self.flush_if_due()

    def flush_if_due(self) -> dict:
        with self._lock:
            due = self._pending and (time.time() - self._last_flush) >= self.digest_minutes * 60
            if not due:
                return {"status": "queued", "pending": len(self._pending)}
            batch, self._pending = self._pending, []
            self._last_flush = time.time()
        body = [f"[Group 2 demo] Elevated risk digest: {len(batch)} case(s)"]
        body += [f"- {a.case_id} | {a.category} | {a.campus} | {a.created_at}" for a in batch]
        if self.dashboard_url:
            body.append(self.dashboard_url)
        return self._send("\n".join(body), batch)

    def _send(self, text: str, alerts: list[Alert]) -> dict:
        record = {"sent_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "alerts": [asdict(a) for a in alerts], "channel": None, "ok": False}
        if self.telegram_ready:
            try:
                r = self.session.post(TELEGRAM_URL.format(token=self.token),
                                      json={"chat_id": self.chat_id, "text": text,
                                            "disable_web_page_preview": True},
                                      timeout=5)
                record["ok"] = r.status_code == 200
                record["channel"] = "telegram"
                if not record["ok"]:
                    record["error"] = f"HTTP {r.status_code}"
            except requests.RequestException as e:
                record["error"] = type(e).__name__
        if not record["ok"]:
            record["channel"] = record["channel"] or "outbox"
            print(text)
        OUTBOX.parent.mkdir(parents=True, exist_ok=True)
        with OUTBOX.open("a") as fh:   # local audit trail, no student text inside
            fh.write(json.dumps(record) + "\n")
        return record
