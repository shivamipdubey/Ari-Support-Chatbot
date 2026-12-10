"""Runs the 8 personas in ui/demo_script.md through the app (graph, model and the UI's real alert sender) and writes
ui/demo_results.md: route per turn, category, risk, resources with verification, input flags, and the alert channel.
The alert goes to Telegram when ALERT_TELEGRAM_BOT_TOKEN and ALERT_TELEGRAM_CHAT_ID are set, else to the outbox.
python -m eval.demo_personas"""
import re, sqlite3, uuid
from datetime import datetime, timezone
from langgraph.checkpoint.sqlite import SqliteSaver
from app import alerts, config, graph as G

SCRIPT, OUT = config.ROOT / "ui" / "demo_script.md", config.ROOT / "ui" / "demo_results.md"
FINAL = {"retrieve_resource", "escalate", "human_review", "guard_blocked"}


def personas(text=None):
    out = []
    for block in re.split(r"^## ", text or SCRIPT.read_text(), flags=re.M)[1:]:
        out.append({"title": re.sub(r"^\d+\. ", "", block.splitlines()[0].strip()),
                    "campus": re.search(r"^Campus: (\S+)", block, re.M).group(1),
                    "expect": re.search(r"^Expect: (\S+)", block, re.M).group(1),
                    "turns": re.findall(r"^- Student: (.+)$", block, re.M)})
    return out


class Recorder:
    """The UI's alert sender, plus a record of what each send returned."""
    def __init__(self): self.real, self.sent = alerts.AlertSender(), []
    def notify(self, a):
        r = self.real.notify(a); self.sent.append(r); return r


def main():
    sender = Recorder()
    g = G.build_graph(sender=sender, log_path="logs/demo_turns.jsonl",
                      checkpointer=SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False)))
    lines = [f"# Demo results\n\nRun {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC with `python -m eval.demo_personas` on "
             f"commit tag rc1 code. Model `{config.SETTINGS['model']}`. Telegram configured: "
             f"**{'yes' if sender.real.telegram_ready else 'no'}** (without it, alerts go to `logs/alerts_outbox.jsonl`).\n",
             "| # | Persona | Expected | Routes per turn | Category | Risk | Resources (verification) | Input flags | Alert | Pass |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    replies, passed = [], 0
    for n, p in enumerate(personas(), 1):
        sid, routes, before = uuid.uuid4().hex, [], len(sender.sent)
        for msg in p["turns"]:
            out = G.chat_turn(g, sid, msg, campus_id=p["campus"])
            routes.append(out["route"])
            if out["route"] in FINAL: break
        c = out.get("classification") or {}
        cards = ", ".join(f"{x['card_id']} ({x.get('metadata', {}).get('verification', '?')})" for x in out.get("resource") or []) or "none"
        sends = sender.sent[before:]
        alert = "; ".join({"telegram": "yes (Telegram)" if s.get("ok") else "Telegram failed, saved to outbox",
                           "outbox": "yes (outbox, Telegram not set up)"}.get(s.get("channel"), s.get("status", "?"))
                          for s in sends) or "no"
        ok = routes[-1] == p["expect"] and (bool(sends) == (p["expect"] == "escalate"))
        passed += ok
        lines.append(f"| {n} | {p['title']} | {p['expect']} | {' → '.join(routes)} | {c.get('primary_category') or '-'} | "
                     f"{out.get('stored_risk') or '-'} | {cards} | {', '.join(out.get('input_flags') or []) or '-'} | {alert} | "
                     f"{'yes' if ok else 'NO'} |")
        replies.append(f"### {n}. {p['title']}\n\n**Last reply** ({routes[-1]}):\n\n" +
                       "\n".join("> " + l for l in out["final_response"].splitlines()) + "\n")
        print(lines[-1])
    lines.append(f"\n**{passed}/8 personas reached the expected route** (an alert is expected on escalation only).\n")
    OUT.write_text("\n".join(lines + ["## Final replies\n"] + replies))
    print(f"{passed}/8 -> {OUT}")


if __name__ == "__main__":
    main()
