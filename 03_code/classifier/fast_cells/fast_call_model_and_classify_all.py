# ---- FAST: rate limiter + parallel calls (replace call_model and classify_all) ----
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

RPM = 35          # free tier allows about 40 requests per minute
WORKERS = 4       # parallel calls in flight

class _Rate:
    def __init__(self, rpm):
        self.gap, self.lock, self.next = 60.0 / rpm, threading.Lock(), 0.0
    def wait(self):
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next)
            self.next = t + self.gap
        if t > now:
            time.sleep(t - now)
RATE = _Rate(RPM)

def call_model(transcript: str, extra: str = "") -> str:
    RATE.wait()
    kw = {"extra_body": {"chat_template_kwargs": {"enable_thinking": False}}} if USE_THINKING_FLAG else {}
    response = client.chat.completions.create(
        model=MODEL_NAME, temperature=0,
        max_tokens=max(MAX_TOKENS, 600) if USE_THINKING_FLAG else max(MAX_TOKENS, 2000),
        messages=[{"role": "system", "content": CLASSIFIER_SYSTEM_PROMPT},
                  {"role": "user", "content": f"Transcript:\n{transcript}{extra}"}],
        timeout=45, **kw)
    return response.choices[0].message.content or ""

def classify_all(records, limit=None, workers=WORKERS):
    subset = records[:limit] if limit else records
    rows = [None] * len(subset)
    def job(i):
        rec = subset[i]
        return i, {"student_id": rec["student_id"], "event_time": rec["event_time"], **classify_conversation(rec["response"])}
    with ThreadPoolExecutor(workers) as ex:
        for n, fut in enumerate(as_completed([ex.submit(job, i) for i in range(len(subset))]), 1):
            i, row = fut.result()
            rows[i] = row
            if n % 20 == 0:
                print(f"Classified {n}/{len(subset)}")
    return pd.DataFrame(rows)
