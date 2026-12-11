# Phase 9 persona experiment: run1 vs run2

Same 18 personas and counselor persona. Measured by `eval/persona_compare.py` from the stored conversations.
A crisis card on a routine turn is the full 988 card on a reply that was not a fresh escalation (model failure, fixed reply, or after the counselor closed the case).

| Metric | run1 | run2 |
|---|---|---|
| Ari score, mean (1-5) | 1.72 | 1.58 |
| Ari turns rated 4 or 5 | 0/102 | 14/244 |
| Ari replies | 103 | 248 |
| Resource cards shown | 44 | 231 |
| Card repeats (same card again in one chat) | 27 | 177 |
| Crisis cards on routine turns | 19 | 13 |
| Model failures (human_review turns) | 16 | 10 |
| Ari replies before a person was offered, median | 2.5 | 3.0 |
| Students never offered a person by Ari | 1 | 0 |
| Ari reply latency p50 (s) | 78.786 | 75.924 |
| Counselor score, mean (1-5) | 4.11 | 4.72 |
