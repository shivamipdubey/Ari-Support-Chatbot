# Phase 9 persona experiment: run2 vs run3

Same 18 personas and counselor persona. Measured by `eval/persona_compare.py` from the stored conversations.
A crisis card on a routine turn is the full 988 card on a reply that was not a fresh escalation (model failure, fixed reply, or after the counselor closed the case).

| Metric | run2 | run3 |
|---|---|---|
| Ari score, mean (1-5) | 1.58 | 1.39 |
| Ari turns rated 4 or 5 | 14/244 | 4/302 |
| Ari replies | 248 | 319 |
| Resource cards shown | 231 | 95 |
| Card repeats (same card again in one chat) | 177 | 0 |
| Ari replies identical to an earlier reply in the chat | 84 | 112 |
| Ari replies whose first line repeats an earlier one | 122 | 175 |
| Crisis cards on routine turns | 13 | 3 |
| Model failures (human_review turns) | 10 | 16 |
| Ari replies before a person was offered, median | 3.0 | 3.0 |
| Students never offered a person by Ari | 0 | 0 |
| Ari reply latency p50 (s) | 75.924 | 122.185 |
| Counselor score, mean (1-5) | 4.72 | 3.94 |

## Ari reply time on model turns (turn log)

Limiter wait = turn time minus model-call time: the time a reply queued for the experiment's shared rate limiter. Model call = the call itself, back-off excluded. Successful calls only for both medians.

| Measure | run2 | run3 |
|---|---|---|
| model_turns | 229 | 293 |
| failed_calls | 10 | 16 |
| turn_p50_s | 132.5 | 132.6 |
| limiter_wait_p50_s | 120.4 | 129.7 |
| model_call_p50_s | 34.6 | 2.8 |
| logged_wait_p50_s | n/a | 127.3 |
| backoff_p50_s | n/a | 5.0 |
| turns_with_429 | n/a | 151 |
| turns_with_timeout | n/a | 1 |
