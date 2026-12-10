# UX and accessibility review (Phase 7)

Dec 10, 2026. Front end: `ui/app.py` (Streamlit). Run: `.venv/bin/streamlit run ui/app.py`; counselor view at `?page=counselor` (set `COUNSELOR_PASSWORD` in `.env`).
"Verified" means checked by `tests/test_ui.py` (Streamlit AppTest, fake model) or by code; "needs a person" means it cannot be checked headless.

## Module 14 checklists

| Item | Status | Where |
| --- | --- | --- |
| Capability framing, 3 to 5 example messages | Verified: 4 clickable examples | onboarding card |
| Boundary framing with alternative path | Verified: no medical, legal or financial advice; 988 and 911 | onboarding card, `help` |
| Persona statement | Done: "Ari, a campus support guide" in onboarding and `help`; replies use suggestions, not commands | `config/replies.json` |
| Interaction model ("help", "talk to a person") | Verified: both commands answered without a model call | `app/graph.py` precheck |
| AI notice and what is logged | Verified | onboarding card |
| Confidence badge, icon plus text | Verified: ✅ Good match / ⚠️ Best match / ❓ not sure (classifier confidence plus retrieval score) | `graph.confidence`, `ui.render_reply` |
| Source and last-verified date on every resource | Verified: verification icon, label, date, source link on every card | `ui.render_card` |
| Cognitive forcing on ambiguous messages | Done: the classifier's clarifying question, capped at 2 per topic | Phase 2 |
| Surface conflicting sources | Not built: the library holds one record per office, so no conflicts exist yet | limitation |
| Restate when not understood, redirect when out of scope | Done: `unclear` and precheck replies | `config/replies.json` |
| Refusal pattern keeps persona, gives a path | Done: every refusal names 988 or a person | `guard_refusal`, precheck |
| Handoff: never silent, queue status, context passed, continuity | Verified: confirm step, "a counselor has been asked to join" status, counselor sees summary, reasoning, redacted transcript; counselor messages appear in the same chat | `ui.counselor`, `graph.counselor_message` |

## Nielsen heuristic review

| # | Heuristic | Finding | Severity | Fix / status |
| --- | --- | --- | --- | --- |
| 1 | Visibility of system status | "Reading your message…" status while the graph runs; queue status during handoff | none | done |
| 2 | Match with the real world | No category codes or field names on the student page (test checks "FIN" never shows) | none | done |
| 3 | User control and freedom | Start over, talk to a person, change college or tone at any time | none | done |
| 4 | Consistency | Same card layout and badge every time | none | done |
| 5 | Error prevention | Counselor request needs an explicit checkbox before the button works | none | done |
| 6 | Recognition over recall | Examples before the first message; reply chips after every follow-up question | medium | fixed |
| 7 | Flexibility and efficiency | Guided examples and direct requests ("financial aid office") both work | none | done |
| 8 | Minimalist design | Some scraped counseling cards are long (after-hours lists) | medium | fixed: cards past 60 words collapse behind "Show full details" |
| 9 | Recover from errors | Timeouts and bad input explain what happened and offer 988 or a person | none | done |
| 10 | Help and documentation | `help` command, onboarding capability list | none | done |
| — | Student's own message shows redacted ("[NAME]") after the reply | Can surprise a student; it shows what is stored | low | open: note in onboarding already says names are removed |

No high-severity findings are open.

## WCAG 2.2 AA

| Check | Status |
| --- | --- |
| New messages announced (aria-live) | Done in code (`role="status"` polite live region with the newest reply). Needs a person: confirm with VoiceOver |
| Body text contrast at least 4.5:1 | Verified: text 17.7:1, primary 6.7:1, sidebar 16.1:1 (`.streamlit/config.toml`) |
| Badges use icon plus text, never color alone | Verified |
| Every element reachable by Tab with visible focus | Needs a person: Streamlit's default focus ring, not yet walked through |
| Keyboard shortcuts documented | Partial: "help" and "talk to a person" commands; Ctrl+/ and Esc are not available in Streamlit without a custom component |
| Messages stay on screen with timestamps | Verified |
| Language handoff for unsupported languages | Done: non-Latin scripts get a fixed reply with 988 Spanish options; Spanish in Latin script passes to the model |
| Long replies chunked | Done: each resource in its own bordered card |
| Input and send keyboard accessible | Streamlit chat input (Enter sends) |
| Every error paired with a next step | Verified for precheck, timeout and refusal replies |
| Voice input and output | Not available in Streamlit; stated limitation |
| Full conversation with keyboard and screen reader only | Needs a person (VoiceOver on macOS): not done |

## Gate status

Not fully met: the screen-reader run and the keyboard walk-through need a person, and voice and Ctrl+/ are stated limitations.
Zero high-severity heuristic findings are open.
