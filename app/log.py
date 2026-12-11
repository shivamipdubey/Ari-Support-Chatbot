"""Interaction log (Phase 4). One JSON line per turn, plus feedback lines. Never raw text.

Only the fields in TURN_FIELDS are written. Every string must look like an id, a code or a number; anything else
(a sentence, a name, a phone number, an email) becomes "[REDACTED]" before the write, so a bug upstream cannot put
student words in the log."""
import json, re
from datetime import datetime, timezone
from app import config
from app.classify import EMAIL, PHONE

TURN_FIELDS = ["ts", "session_id", "case_id", "turn", "route", "precheck", "tone", "category", "secondary_category",
               "model_risk_level", "risk_level", "stored_risk", "rule_fired", "keyword_hit_count", "resource_ids",
               "escalated", "input_flags", "output_flags", "counselor_status", "classify_latency_s", "turn_latency_s",
               "throttle_wait_s", "backoff_s", "rate_limit_retries", "timeout_retries", "prompt_tokens",
               "completion_tokens", "model", "prompt_version"]
FEEDBACK_FIELDS = ["ts", "session_id", "case_id", "turn", "feedback"]
SAFE = re.compile(r"^[A-Za-z0-9_./:\-]{0,80}$")   # ids, codes, model names, timestamps; no spaces, no @
UUID_HEX = re.compile(r"^[0-9a-f]{32}$")   # uuid4().hex session ids: about 9% hold a phone-shaped digit run


def clean(v):
    if isinstance(v, str):
        return v if SAFE.match(v) and not EMAIL.search(v) and not PHONE.search(v) else "[REDACTED]"
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    if v is None or isinstance(v, (bool, int, float)):
        return v
    return "[REDACTED]"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _write(rec, fields, path):
    path = config.ROOT / (path or config.SETTINGS["turn_log"])
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {k: rec[k] if k == "session_id" and UUID_HEX.match(str(rec.get(k))) else clean(rec.get(k)) for k in fields}
    with path.open("a") as fh:
        fh.write(json.dumps(row) + "\n")
    return row


def write_turn(rec, path=None):
    return _write({"ts": now(), **rec}, TURN_FIELDS, path)


def write_feedback(session_id, case_id, turn, up: bool, path=None):
    """Thumbs up or down on one reply."""
    return _write({"ts": now(), "session_id": session_id, "case_id": case_id, "turn": turn,
                   "feedback": "up" if up else "down"}, FEEDBACK_FIELDS, path)


def read(path=None):
    path = config.ROOT / (path or config.SETTINGS["turn_log"])
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []
