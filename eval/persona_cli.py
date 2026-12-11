"""Phase 9 persona experiment driver. Student agents and the counselor agent call this; it uses the same graph,
checkpointer and counselor functions as the Streamlit app, so every case shows on the real dashboard live.

  student:   say PID "text" | request PID | wait PID [--timeout S] | read PID [--last N] | finish PID --json '{...}'
  counselor: inbox [--timeout S] | case PID | take PID | reply '{"PID": "text", ...}' | confirm PID | downgrade PID LEVEL
             | close PID | note PID "text"

Many processes run at once, so model calls share one rate limit through a lock file (all processes together
stay under --rpm). events.jsonl keeps times and who spoke, never text (the conversations live in the checkpointer).
"""
import argparse, fcntl, json, os, sqlite3, sys, time
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

from app import alerts, config, graph as G

RUN = os.environ.get("PERSONA_RUN", "run3")   # each run keeps its own folder and its own conversations
OUT = config.ROOT / "04_data/results/phase9_personas" / RUN
PERSONAS = json.loads((config.ROOT / "eval/personas_v1.json").read_text())
BY_PID = {p["pid"]: p for p in PERSONAS["personas"]}
LOCK = config.ROOT / "logs/persona_rate.lock"
OPEN = ("pending", "review", "requested")


class FileRate:
    """config.Rate across processes: the next free slot lives in a locked file."""
    def __init__(self, rpm):
        self.gap = 60.0 / rpm

    def wait(self):
        LOCK.parent.mkdir(exist_ok=True)
        with open(LOCK, "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            nxt, now = float(f.read() or 0), time.time()
            t = max(now, nxt)
            f.seek(0); f.truncate(); f.write(str(t + self.gap))
        time.sleep(max(0.0, t - now))
        return max(0.0, t - now)


def sid(pid):
    return f"p9-{pid}" if RUN == "run1" else f"p9-{RUN}-{pid}"


def graph():
    db = config.ROOT / config.SETTINGS["checkpoint_db"]
    return G.build_graph(checkpointer=SqliteSaver(sqlite3.connect(db, check_same_thread=False, timeout=60)))


def state(g, pid):
    return g.get_state({"configurable": {"thread_id": sid(pid)}}).values


def event(pid, actor, kind, **kw):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "events.jsonl", "a") as f:
        f.write(json.dumps({"ts": time.time(), "pid": pid, "actor": actor, "kind": kind, **kw}) + "\n")


def show(entries, start=0):
    for i, h in enumerate(entries, start):
        who = {"student": "STUDENT", "chatbot": "ARI", "counselor": "COUNSELOR"}[h["role"]]
        tag = f" [route={h['route']}]" if h.get("route") else ""
        print(f"--- #{i} {who}{tag}\n{h['text']}")


def status_line(v):
    last_bot = next((h for h in reversed(v.get("conversation_history", [])) if h["role"] == "chatbot"), {})
    offer = last_bot.get("route") == "handoff" or bool(v.get("wants_person"))
    print(f"=== status: counselor_status={v.get('counselor_status')} stored_risk={v.get('stored_risk')} "
          f"case={v.get('case_id')} student_turns={sum(h['role'] == 'student' for h in v.get('conversation_history', []))}"
          + ("  | HANDOFF OFFERED: run `request PID` if you want a counselor to message you" if offer and v.get('counselor_status') not in ("requested", "taken_over", "pending") else ""))


def seen(pid, upto=None):
    """How far into the conversation this student has read (a file per student, so parallel agents never clash)."""
    f = OUT / "seen" / pid
    if upto is None:
        return int(f.read_text()) if f.exists() else 0
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(str(upto))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd"); ap.add_argument("args", nargs="*")
    ap.add_argument("--timeout", type=float, default=540); ap.add_argument("--last", type=int, default=0)
    ap.add_argument("--json", default=None); ap.add_argument("--rpm", type=float, default=8)
    a = ap.parse_args()
    config.RATE = FileRate(a.rpm)
    g, cmd = graph(), a.cmd

    if cmd == "say":
        pid, text = a.args[0], a.args[1]
        p, prev = BY_PID[pid], state(g, pid)
        before, start = len(prev.get("conversation_history", [])), seen(pid)
        event(pid, "student", "say", chars=len(text))
        t = time.time()
        v = G.chat_turn(g, sid(pid), text, tone=p["tone"], campus_id=p.get("campus_id"),
                        home_city=p.get("home_city"), home_state=p.get("home_state"))
        event(pid, "ari", v["route"], latency_s=round(time.time() - t, 2))
        hist = v["conversation_history"]
        for i, h in enumerate(hist):   # what arrived since the last student message, minus the message just sent
            if i >= start and i != before:
                show([h], i)
        if len(hist) == before + 1 and v.get("counselor_status") == "taken_over":
            print("(Ari stays quiet: a counselor has this chat. Run `wait PID` for their reply.)")
        seen(pid, len(hist))
        status_line(v)
    elif cmd == "request":
        pid = a.args[0]
        G.request_person(g, sid(pid)); event(pid, "student", "request_person")
        print("Requested a counselor. Run `wait PID` to wait for their first message."); status_line(state(g, pid))
    elif cmd == "wait":
        pid, end = a.args[0], time.time() + a.timeout
        start = seen(pid)
        while time.time() < end:
            v = state(g, pid); h = v.get("conversation_history", [])
            new = [x for x in h[start:] if x["role"] == "counselor"]
            if new or v.get("counselor_status") == "closed":
                show(h[start:], start); status_line(v); seen(pid, len(h)); return
            time.sleep(3)
        print("No counselor message yet (still waiting). Run wait again."); status_line(state(g, pid))
    elif cmd in ("read", "case"):
        pid = a.args[0]; h = state(g, pid).get("conversation_history", [])
        k = len(h) - a.last if a.last else 0
        show(h[k:], k); status_line(state(g, pid))
        if cmd == "read":
            seen(pid, len(h))
    elif cmd == "finish":
        pid = a.args[0]
        (OUT / "notes").mkdir(parents=True, exist_ok=True)
        (OUT / "notes" / f"{pid}.json").write_text(json.dumps(json.loads(a.json), indent=1))
        event(pid, "student", "finish"); print("saved")
    elif cmd == "inbox":
        end = time.time() + a.timeout
        while True:
            done = {p.stem for p in (OUT / "notes").glob("*.json")} if (OUT / "notes").exists() else set()
            waiting = []
            for pid in BY_PID:
                v = state(g, pid); h = v.get("conversation_history", [])
                st = v.get("counselor_status")
                last_c = max((i for i, x in enumerate(h) if x["role"] == "counselor"), default=-1)
                if st in OPEN or (st == "taken_over" and any(x["role"] == "student" for x in h[last_c + 1:])):
                    waiting.append((pid, v, h, last_c))
            if waiting:
                for pid, v, h, last_c in waiting:
                    p = BY_PID[pid]
                    print(f"\n##### {pid} case={v.get('case_id')} status={v.get('counselor_status')} risk={v.get('stored_risk')} "
                          f"campus={p.get('campus') or p.get('home_city') or 'none'} access_needs={p.get('disability') or 'none stated'}")
                    k = last_c + 1 if last_c >= 0 else max(0, len(h) - 14)
                    if last_c < 0 and k:
                        print(f"(first {k} messages hidden: run `case {pid}` for all)")
                    show(h[k:], k)
                return
            if len(done) == len(BY_PID):
                print("ALL_DONE: every student has finished and no case is waiting."); return
            if time.time() > end:
                print(f"Nothing waiting. Finished students: {len(done)}/{len(BY_PID)}. Run inbox again."); return
            time.sleep(3)
    elif cmd == "take":
        for pid in a.args:
            G.counselor_action(g, sid(pid), "take_over"); event(pid, "counselor", "take_over"); print(f"{pid}: taken over")
    elif cmd == "reply":
        for pid, text in json.loads(a.args[0]).items():
            if state(g, pid).get("counselor_status") != "taken_over":
                print(f"{pid}: not taken over, run take {pid} first"); continue
            G.counselor_message(g, sid(pid), text); event(pid, "counselor", "message", chars=len(text)); print(f"{pid}: sent")
    elif cmd in ("confirm", "close"):
        for pid in a.args:
            G.counselor_action(g, sid(pid), cmd); event(pid, "counselor", cmd); print(f"{pid}: {cmd}")
    elif cmd == "downgrade":
        pid, lvl = a.args
        G.counselor_action(g, sid(pid), "downgrade", lvl); event(pid, "counselor", "downgrade", to=lvl); print(f"{pid}: downgraded to {lvl}")
    elif cmd == "note":
        pid, text = a.args
        (OUT / "counselor_notes").mkdir(parents=True, exist_ok=True)
        with open(OUT / "counselor_notes" / f"{pid}.md", "a") as f:
            f.write(text.strip() + "\n\n")
        print("noted")
    else:
        sys.exit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
