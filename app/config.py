"""Settings from config/settings.json, keys from .env, and the OpenAI-compatible NVIDIA client with a 35 RPM throttle."""
import json, os, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = json.loads((ROOT / "config" / "settings.json").read_text())


def load_env(path=ROOT / ".env"):
    """Read KEY=VALUE lines into os.environ. Values already set in the environment win."""
    if not Path(path).exists():
        return
    for line in Path(path).read_text().splitlines():
        k, sep, v = line.strip().partition("=")
        if sep and k and not k.startswith("#"):
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


load_env()   # at import, so alerts and the counselor password see .env before the first model call


class Rate:
    """Spaces calls 60/rpm seconds apart across threads (copied from 03_code/resource_library/scrape_counseling_v2.py)."""
    def __init__(self, rpm=SETTINGS["requests_per_minute"]):
        self.gap, self.lock, self.next = 60.0 / rpm, threading.Lock(), 0.0

    def wait(self):
        """Sleep until this call's slot. Returns the seconds slept, so callers can keep it out of latency."""
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next)
            self.next = t + self.gap
        if t > now:
            time.sleep(t - now)
        return t - now


RATE = Rate()


def client():
    from openai import OpenAI
    load_env()
    # max_retries=0: the SDK would retry a timeout twice, so 12 s could become 36 s. Callers handle retries.
    return OpenAI(base_url=SETTINGS["base_url"], api_key=os.environ["NVIDIA_API_KEY"],
                  timeout=SETTINGS["model_timeout_s"], max_retries=0)


def chat(c, messages, **kw):
    """One throttled chat completion. Every model call goes through here."""
    waited = RATE.wait() or 0.0
    try:
        r = c.chat.completions.create(messages=messages, **{"model": SETTINGS["model"], **kw})   # model= overrides (judges)
    except Exception as e:
        e.throttle_wait_s = waited   # a failed call still waited in the limiter; the caller keeps it out of model time
        raise
    r.throttle_wait_s = waited
    return r
