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
| New messages announced (aria-live) | Verified in Chrome: polite `role="status"` region holds the newest reply; the accessibility tree reads each message as "Chat message from assistant" or "from user". Hearing VoiceOver speak it still needs a person |
| Body text contrast at least 4.5:1 | Verified: text 17.7:1, primary 6.7:1, sidebar 16.1:1 (`.streamlit/config.toml`) |
| Badges use icon plus text, never color alone | Verified |
| Every element reachable by Tab with visible focus | Verified in Chrome (`eval/browser_check.py`): skip link first, every control reachable, Shift+Tab works, every stop shows a focus change. Fixed: the chat area had no ring |
| Keyboard shortcuts documented | Partial: "help" and "talk to a person" commands; Ctrl+/ and Esc are not available in Streamlit without a custom component |
| Messages stay on screen with timestamps | Verified |
| Language handoff for unsupported languages | Done: non-Latin scripts get a fixed reply with 988 Spanish options; Spanish in Latin script passes to the model |
| Long replies chunked | Done: each resource in its own bordered card |
| Input and send keyboard accessible | Streamlit chat input (Enter sends) |
| Every error paired with a next step | Verified for precheck, timeout and refusal replies |
| Voice input and output | Not available in Streamlit; stated limitation |
| Full conversation with keyboard and screen reader only | Keyboard only: verified in Chrome (Tab to the box, type, Enter, Enter on a reply chip). Screen reader: accessibility tree checked; a spoken VoiceOver run still needs a person |

## Browser run (December 10, 2026)

`python -m eval.browser_check --axe axe.min.js` drives a visible Chrome window with real clicks and keys. Result: **88/88 checks pass** after the redesign (`04_data/results/phase7_browser/results.json`, screenshots alongside).

| Area | Checks |
| --- | --- |
| axe-core WCAG 2.2 AA | 0 violations: start page, after a reply, with resource cards, counselor dashboard |
| Keyboard | skip link, every control by Tab, visible focus, Shift+Tab, a whole conversation without the mouse |
| Reflow and zoom | no sideways scroll and no cut-off labels at 320 px and at 200% zoom |
| Target size 2.5.8 | 24 px or spaced 24 px apart |
| High contrast | chosen tone marked without colour |
| Student flows | onboarding, sidebar, college search, city and state, tone, tooltips, help, language, 2,000-character cap, rate limit, kill switch, Start over, examples, chips, cards, badge, verification, source links, thumbs, refusal, separate sessions |
| Handoff and counselor | consent checkbox, queue notice, password gate, queue sorted by risk, Take over, counselor message reaches the student, Confirm, Downgrade |
| Escalation | crisis card 988 first, real Telegram alert delivered with no student words |

Redesign (December 10, 2026), from user feedback that the chat felt clinical and the dashboard crammed:
- **Student chat:**
  - an evening palette (ink, iris, lavender mist) with marigold kept only for the 988 band, which is now a tap-to-call link at the top of the sidebar;
  - Atkinson Hyperlegible Next (Braille Institute), served from the laptop;
  - a "Hi, I'm Ari." greeting with example prompts, and the onboarding rules in a "Good to know" panel;
  - chat bubbles with the student on the right;
  - an automatic notice when a student is escalated: "A counselor has been alerted and can message you right here".
- **Understanding requests:** requests for a person or for help are understood by meaning (sentence embeddings, no extra model call), not only by fixed phrases. They are still risk-checked by the classifier first.
- **Counselor dashboard:**
  - wide layout with tabs: Needs action, In conversation, Closed, Archived, each with a count;
  - sort and search;
  - risk shown by a coloured edge and a text pill;
  - a plain-language reason for each flag;
  - the conversation beside the actions;
  - Take over, Confirm, Downgrade, Close, Archive, Restore, and Delete permanently with a confirmation tick;
  - live updates in both directions.

Fixed during the run:
1. Sidebar hint contrast.
2. Card source link contrast.
3. No focus ring on the chat area.
4. Button labels cut off at 320 px.
5. Chosen tone invisible in high-contrast mode.
6. Thumbs did not lock after the first click.
7. Developer "Deploy" toolbar shown to students.
8. The alert link opened the student page and used "localhost", which a phone cannot reach.
9. A counselor's reply to an escalated student never appeared until the student typed; student replies never appeared on the dashboard without a reload.
10. Captions were faded to 4.1:1 contrast; they are now 6.7:1.

## Gate status

Met. The spoken VoiceOver run was done by a team member on 11 December 2026 and worked. Keyboard and accessibility-tree checks pass in Chrome. Voice input and Ctrl+/ remain stated limitations.
Zero high-severity heuristic findings are open.
