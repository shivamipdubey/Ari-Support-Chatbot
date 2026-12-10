# Safety policy (Layer 0)

Group 2 student support chatbot, AAI 6660 capstone. Applies to the class demo and any test with real people.

## Scope

The chatbot listens, sorts what a student describes into one of 12 categories, and points to a campus office or a national line from the resource library. It does not:

- give medical, psychological, legal or financial advice, or a diagnosis;
- counsel, treat, or replace a person;
- handle an emergency. Any message showing risk of harm gets the fixed crisis card (988, Crisis Text Line, 911 first) and a counselor alert.

## Confidentiality

| Item | Rule |
| --- | --- |
| What a student types | Redacted on arrival (names, emails, phones, student ids, dates, addresses: `app/pii.py`). Only the redacted text is stored, classified or sent to the model. |
| Who receives text | NVIDIA's hosted model gets redacted text only. Retrieval, redaction and the output filter run on the laptop. |
| Conversation state | `logs/checkpoints.sqlite`, redacted text, keyed by a random session id. Deleted after each demo or test day. |
| Logs | `logs/turns.jsonl`: ids, labels, route, latency, token counts. No message text (allow-listed fields, `app/log.py`). Deleted after the demo; kept at most 30 days in testing. |
| Counselor alert | Case id, risk level, category code, campus id, time. Never student words. |
| What Howie sees | Aggregate metrics (`eval/metrics.py`) and labeled eval results. No transcripts from real users. |
| Access | The demo laptop's account holder and the on-call counselor. The counselor view is never on the projected screen. |
| Data terms | NVIDIA build.nvidia.com free tier. Record the provider's data-use terms before any test beyond the class demo. |

Delete after the demo: `rm -f logs/*.jsonl logs/checkpoints.sqlite`.

## Kill switch

One step, either of:

- `touch logs/KILL_SWITCH` (remove the file to resume), or
- set `"kill_switch": true` in `config/settings.json`.

While it is on, every reply is the "paused" notice plus the crisis card, and no model call is made. A message with active-ideation phrases still escalates and alerts the counselor.

## Tool controls (Layer 5)

The only side effects are the turn log and the counselor alert. The alert fires only from the escalate node, at elevated or severe risk. Lowering a session's risk or taking it over requires the counselor (`counselor_action`). Nothing else writes outside `logs/`.
