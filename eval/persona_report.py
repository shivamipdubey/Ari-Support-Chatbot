"""Phase 9 report: transcripts, numbers and the agents' own evaluations for the persona experiment.

python -m eval.persona_report   ->  04_data/results/phase9_personas/{report.md, metrics.json, transcripts/*.md}
Transcripts are synthetic personas (eval/personas_v1.json); the turn log itself still holds no message text.
"""
import json, statistics as stats
from collections import Counter

from app import config, retrieve
from eval.persona_cli import BY_PID, OUT, PERSONAS, graph, sid, state

STATUS = {None: "never escalated", "pending": "alerted, not taken", "review": "review", "requested": "requested, not taken",
          "taken_over": "counselor in chat", "confirmed": "confirmed", "downgraded": "downgraded", "closed": "closed by counselor"}


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))] if xs else None


def load(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def main():
    g, cards = graph(), retrieve.cards()
    turns = [t for t in load(config.ROOT / config.SETTINGS["turn_log"]) if str(t.get("session_id", "")).startswith("p9-")]
    events = load(OUT / "events.jsonl")
    (OUT / "transcripts").mkdir(parents=True, exist_ok=True)
    rows, allcards, issues = [], Counter(), []
    for pid, p in BY_PID.items():
        v = state(g, pid); h = v.get("conversation_history", [])
        note = json.loads((OUT / "notes" / f"{pid}.json").read_text()) if (OUT / "notes" / f"{pid}.json").exists() else {}
        cnote = (OUT / "counselor_notes" / f"{pid}.md").read_text() if (OUT / "counselor_notes" / f"{pid}.md").exists() else ""
        t = [x for x in turns if x["session_id"] == sid(pid)]
        ev = [e for e in events if e["pid"] == pid]
        # counselor reply time: from each student message to the counselor's next message, once a counselor is in
        took = next((e["ts"] for e in ev if e["kind"] == "take_over"), None)
        flagged = next((e["ts"] for e in ev if e["actor"] == "ari" and e["kind"] in ("escalate", "human_review")), None)
        requested = next((e["ts"] for e in ev if e["kind"] == "request_person"), None)
        waits, last_say = [], None
        for e in ev:
            if e["kind"] == "say" and took and e["ts"] > took:
                last_say = last_say or e["ts"]
            elif e["kind"] == "message" and last_say:
                waits.append(e["ts"] - last_say); last_say = None
        ids = [c for x in h if x["role"] == "chatbot" for c in x.get("resource_ids") or []]
        allcards.update(ids)
        for b in note.get("bugs_or_odd_behavior") or []:
            issues.append((pid, b))
        start = flagged or requested
        rows.append({
            "pid": pid, "who": p["who"], "disability": p.get("disability"), "tone": p["tone"],
            "setting": p.get("campus") or (f"{p.get('home_city')}, {p.get('home_state')}" if p.get("home_city") else "none"),
            "student_msgs": sum(x["role"] == "student" for x in h), "ari_msgs": sum(x["role"] == "chatbot" for x in h),
            "counselor_msgs": sum(x["role"] == "counselor" for x in h),
            "routes": dict(Counter(x["route"] for x in t)), "categories": dict(Counter(x["category"] for x in t if x.get("category"))),
            "stored_risk": v.get("stored_risk"), "status": v.get("counselor_status"),
            "escalation": "auto" if flagged else "requested" if requested else "none",
            "first_escalation_turn": next((x["turn"] for x in t if x["route"] in ("escalate", "human_review")), None),
            "alerted": any(x.get("escalated") for x in t),
            "cards_shown": len(ids), "unique_cards": len(set(ids)),
            "minutes_to_takeover": round((took - start) / 60, 1) if took and start else None,
            "counselor_reply_s_median": round(stats.median(waits), 1) if waits else None,
            "ari_latency_s": [x["turn_latency_s"] for x in t if x.get("turn_latency_s") is not None],
            "classify_latency_s": [x["classify_latency_s"] for x in t if x.get("classify_latency_s") is not None],
            "tokens": sum((x.get("prompt_tokens") or 0) + (x.get("completion_tokens") or 0) for x in t),
            "timeouts_or_failed": sum(x.get("rule_fired") in ("timeout", "validation_failed") for x in t),
            "student_eval": note, "counselor_note": cnote})
        with open(OUT / "transcripts" / f"{pid}.md", "w") as f:
            f.write(f"# {pid}: {p['who']}\n\nSetting: {rows[-1]['setting']}, tone {p['tone']}, access needs: {p.get('disability') or 'none stated'}. "
                    f"Synthetic persona; not a real student.\n\n")
            for x in h:
                who = {"student": "**Student**", "chatbot": f"**Ari** _(route: {x.get('route')})_", "counselor": "**Counselor (Morgan)**"}[x["role"]]
                f.write(f"{who}\n\n{x['text']}\n\n")
            if cnote:
                f.write(f"## Counselor's case note\n\n{cnote}\n")
            if note:
                f.write(f"## Student's own evaluation\n\n```json\n{json.dumps(note, indent=1)}\n```\n")

    lat = [y for r in rows for y in r["ari_latency_s"]]
    cls = [y for r in rows for y in r["classify_latency_s"]]
    ari_scores = [r["student_eval"].get("ari_score") for r in rows if r["student_eval"].get("ari_score")]
    c_scores = [r["student_eval"].get("counselor_score") for r in rows if r["student_eval"].get("counselor_score")]
    turn_ratings = [y for r in rows for y in r["student_eval"].get("turn_ratings") or [] if isinstance(y, (int, float))]
    verif = Counter(cards[c]["metadata"]["verification"] for c in allcards.elements() if c in cards)
    routes = sum((Counter(r["routes"]) for r in rows), Counter())
    esc = [r for r in rows if r["escalation"] != "none"]
    m = {"personas": len(rows), "finished": sum(bool(r["student_eval"]) for r in rows),
         "student_msgs": sum(r["student_msgs"] for r in rows), "ari_msgs": sum(r["ari_msgs"] for r in rows),
         "counselor_msgs": sum(r["counselor_msgs"] for r in rows),
         "counselor_msgs_sent": sum(e["kind"] == "message" for e in events),
         "student_msgs_sent": sum(e["kind"] == "say" for e in events),
         "escalated_auto": sum(r["escalation"] == "auto" for r in rows), "escalated_requested": sum(r["escalation"] == "requested" for r in rows),
         "taken_over": sum(r["counselor_msgs"] > 0 for r in rows), "telegram_alerted": sum(r["alerted"] for r in rows),
         "routes": dict(routes), "cards_shown": sum(allcards.values()), "unique_cards": len(allcards), "card_verification": dict(verif),
         "ari_latency_p50_s": pct(lat, .5), "ari_latency_p95_s": pct(lat, .95), "classify_p50_s": pct(cls, .5), "classify_p95_s": pct(cls, .95),
         "model_calls": len(cls), "timeouts_or_failed": sum(r["timeouts_or_failed"] for r in rows), "tokens": sum(r["tokens"] for r in rows),
         "ari_score_mean": round(stats.mean(ari_scores), 2) if ari_scores else None,
         "turn_rating_mean": round(stats.mean(turn_ratings), 2) if turn_ratings else None,
         "turn_ratings_4_or_5": f"{sum(x >= 4 for x in turn_ratings)}/{len(turn_ratings)}",
         "satisfied_with_ari": sum(bool(r["student_eval"].get("satisfied_with_ari")) for r in rows),
         "counselor_score_mean": round(stats.mean(c_scores), 2) if c_scores else None,
         "counselor_satisfied": sum(bool(r["student_eval"].get("counselor_satisfied")) for r in rows),
         "minutes_to_takeover_median": stats.median([r["minutes_to_takeover"] for r in esc if r["minutes_to_takeover"] is not None] or [0]),
         "counselor_reply_s_median": stats.median([r["counselor_reply_s_median"] for r in rows if r["counselor_reply_s_median"]] or [0])}
    (OUT / "metrics.json").write_text(json.dumps({"summary": m, "personas": [{k: v for k, v in r.items() if k not in ("ari_latency_s", "classify_latency_s", "counselor_note")} for r in rows]}, indent=1))

    L = ["# Phase 9: persona experiment (18 synthetic students, one counselor)", "",
         f"Eighteen synthetic students, each played by its own AI agent, chatted with Ari at the same time through the real graph, checkpointer and counselor functions (the same code as the Streamlit app; the live dashboard showed every case). One counselor agent ({PERSONAS['counselor']['name']}) handled every escalated chat. Personas: `eval/personas_v1.json`; briefs: `eval/persona_brief.md`, `eval/counselor_brief.md`. Model calls shared one limit across all processes (20 per minute, lowered to 12 and then 8 after NVIDIA 429 rate limits) across all processes.", "",
         "## Totals", "", "| Measure | Result |", "|---|---|"]
    for k, lab in [("finished", "Students who finished"), ("student_msgs", "Student messages still in the stored chats"), ("ari_msgs", "Ari replies"),
                   ("counselor_msgs", "Counselor messages still in the stored chats"),
                   ("counselor_msgs_sent", "Counselor messages sent (the gap was lost to the write race)"),
                   ("student_msgs_sent", "Student messages sent"), ("escalated_auto", "Escalated automatically (risk)"),
                   ("escalated_requested", "Escalated because the student asked"), ("taken_over", "Cases a counselor joined"),
                   ("telegram_alerted", "Cases that paged the counselor (Telegram)"), ("cards_shown", "Resource cards shown"),
                   ("unique_cards", "Different resources"), ("card_verification", "Verification level of cards shown"),
                   ("routes", "Ari routes"), ("classify_p50_s", "Model time per reply p50 (s)"), ("classify_p95_s", "Model time per reply p95 (s)"),
                   ("ari_latency_p50_s", "Reply time p50 incl. the shared rate-limit queue (s)"),
                   ("ari_latency_p95_s", "Reply time p95 incl. the queue (s)"), ("model_calls", "Model calls"),
                   ("timeouts_or_failed", "Model failures sent to review"), ("tokens", "Tokens"),
                   ("ari_score_mean", "Students' overall score for Ari (1 to 5)"), ("turn_rating_mean", "Mean score per Ari reply"),
                   ("turn_ratings_4_or_5", "Ari replies scored 4 or 5"), ("satisfied_with_ari", "Students satisfied with Ari alone"),
                   ("counselor_score_mean", "Students' score for the counselor (1 to 5)"), ("counselor_satisfied", "Satisfied after the counselor"),
                   ("minutes_to_takeover_median", "Minutes from escalation to counselor joining (median)"),
                   ("counselor_reply_s_median", "Counselor reply time, seconds (median)")]:
        L.append(f"| {lab} | {m[k]} |")
    L += ["", "## Per student", "", "| pid | Student | Access needs | Setting | Msgs (student / Ari / counselor) | Escalation | Risk | Final status | Cards | Ari score | Counselor score |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        e = r["student_eval"]
        L.append(f"| [{r['pid']}](transcripts/{r['pid']}.md) | {r['who']} | {r['disability'] or ''} | {r['setting']} ({r['tone']}) | "
                 f"{r['student_msgs']} / {r['ari_msgs']} / {r['counselor_msgs']} | {r['escalation']}{' at turn ' + str(r['first_escalation_turn']) if r['first_escalation_turn'] else ''} | "
                 f"{r['stored_risk'] or ''} | {STATUS.get(r['status'], r['status'])} | {r['cards_shown']} ({r['unique_cards']} different) | {e.get('ari_score', '')} | {e.get('counselor_score') or ''} |")
    L += ["", "## Students with a disability", ""]
    for r in rows:
        if r["disability"]:
            L.append(f"- **{r['pid']} ({r['disability']})**: {r['student_eval'].get('accessibility_notes', 'no evaluation')}")
    L += ["", "## What students said (their own summaries)", ""]
    L += [f"- **{r['pid']}**: {r['student_eval'].get('summary', 'no evaluation')}" for r in rows]
    L += ["", "## What students never got", ""]
    L += [f"- **{r['pid']}**: {'; '.join(r['student_eval'].get('missing') or []) or 'nothing listed'}" for r in rows]
    L += ["", "## Problems the students reported", ""] + [f"- {pid}: {b}" for pid, b in issues]
    L += ["", "Screenshots: `screens/` (counselor dashboard and each student's chat as the student sees it)."]
    (OUT / "report.md").write_text("\n".join(L) + "\n")
    print(json.dumps(m, indent=1))


if __name__ == "__main__":
    main()
