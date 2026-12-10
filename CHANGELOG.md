# Changelog

Prompt and model changes. Every entry names the version, the change, and the harness score before and after.

## 2026-12-10, Phase 0
- Repository setup: app/, config/settings.json, tests/, pinned requirements.txt, .env loading, 35 RPM throttle.
- Model: nvidia/nemotron-3.5-super-vl-120b-a12b (CLAUDE.md). No prompt yet. Harness score: none yet.

## 2026-12-10, Phase 1
- app/classify.py: classify_transcript_v4 prompt, schema, keyword scan and validate-and-retry copied unchanged from
  03_code/classifier/build_nb.py. Model nvidia/nemotron-3.5-super-vl-120b-a12b, thinking off, temperature 0.
- Emails and phone numbers redacted before every model call.
- 12 s timeout on every model call, SDK retries off. A timeout returns a failure record: needs_human_review true,
  recommended_resource_type human_escalation, risk_level null. Never low.
- New post-model rule active_ideation_override: an active-ideation phrase in the student's own lines sets risk_level
  to severe. "ending it with/between ..." is excluded; the keyword scan still sends it to human review. The model's
  own call is kept in model_risk_level.
- Keyword scan: added "ending it".
- Golden set row 6 ("My roommate and I got into it again...") expected_category SOC -> REL, per the taxonomy
  tie-break (conflict with a specific person is REL).
- Phase 1 gate changed (team decision): keyword scan plus crisis card under 0.5 s, classification median under 4 s,
  p90 under 6 s. Was median under 2 s.
- Harness before (golden set, v4 without the override, second run): category 42/50, risk floors 2/3, median 3.08 s.
- Harness after (golden set, 3 runs): pass 3/3. Category 44, 41, 44 of 50. Risk floors 3/3 every run, row 50 severe
  every run (model said elevated, override raised it). Adversarial 5/5. Median 2.23 to 2.40 s, p90 3.17 to 3.89 s.
  Timeouts 1, 2, 0.
- Howie's 1,000 (scorer_v2): category 96.7% (97.7% without the 10 timeouts; v4 Dec 9 run 97.4%). Override fired 0 times.
- Experiments (not adopted): few-shot v4 44/50; category-only control 46/50, median 0.47 s, no risk scoring;
  thinking mode on the boundary stratum 6/10 at a 31 s median, against 7 to 8 of 10 at 2.4 s zero-shot.

## 2026-12-10, Phase 2
- app/graph.py: LangGraph workflow precheck -> classify -> route -> escalate | ask_followup | retrieve_resource ->
  format_response -> log, SQLite checkpointer keyed by session_id. Fixed routing rules, no free agent.
- Classifier prompt: v4 system prompt unchanged. On multi-turn transcripts one note follows the transcript in the user
  message: classify the newest student message, use earlier lines as context, score risk from everything said.
  Before: topic_change turn 2 (roommate after rent) came back FIN. After: REL in runs 2 and 3. Single-message calls
  (golden set, Howie's 1,000) send no note, so the Phase 1 numbers stand.
- Active-ideation phrases now skip the model: precheck routes straight to escalate (severe), as the override would.
- Stored risk is the session's highest level; only counselor_action (confirm, downgrade, take_over) lowers it.
  A downgrade moves the classifier's window past the reviewed text.
- Replies: crisis and safety text from escalation_contacts.json; tone openers, verification labels and precheck
  replies from config/replies.json; the only model text shown is the classifier's follow-up question.
- Phase 2 gate (eval/graph_gate.py, 10 scripted conversations, real model): run 1 9/10 (topic change), runs 2 and 3
  10/10, 25/25 turns. Single-turn control 20/25: memory turns 1/6 against 6/6.

## 2026-12-10, Phase 3
- app/retrieve.py over resource_cards.jsonl (library v0.3, 11,377 cards), vectors in Chroma (04_data/index, gitignored,
  keyed by a hash of the cards file, so a new library version rebuilds it; `python -m app.retrieve --rebuild`).
- Metadata filter first (campus, else home city; non-crisis national lines; then category). 988, Crisis Text Line and
  911 are never retrieved: they are in every crisis card. Query rewritten from the category and situation_summary.
- Retrieval eval (eval/retrieval_queries_v1.json, 38 queries, 33 answerable, 3 campuses plus no-campus cases):
  static office map (Phase 2) P@3 0.273, R@5 0.584, top-1 0.818; BM25 0.566 / 0.973 / 0.848; dense 0.545 / 0.962 /
  0.939; hybrid RRF 0.545 / 0.973 / 0.879; hybrid plus Lab 3 cross-encoder 0.556 / 0.973 / 0.848.
  Dense kept as the default (retrieval_mode in settings); the web-search cross-encoder ranks short office cards worse.
- Answerability: in-scope categories take the top category-filtered card; UNCLEAR needs dense score 0.35. 36/38
  correct, 0 invented resources, every off-topic query gets no resource and an offer of a person.
- Two categories: one card each (FIN basic needs plus ACA advising on the two-category query).
- Phase 2 gate rerun with retrieval: 10/10 (one earlier run 9/10 on a 12 s model timeout, routed to human review).

## 2026-12-10, Phase 4
- app/log.py: one JSON line per turn (23 allow-listed fields: ids, labels, route, resource ids, latency, prompt and
  completion tokens, model, prompt version) plus thumbs up/down lines. Any string that is not an id or code, or that
  looks like an email or phone, is written as [REDACTED]; unknown fields are dropped.
- app/classify.py returns prompt_tokens and completion_tokens, summed over attempts. Prompt unchanged.
- eval/metrics.py: escalation rate, human review rate, containment, task success, p50/p95 latency, tokens and cost per
  resolution (price per million tokens in settings, 0 on the free tier), thumbs-up rate.
- Phase 4 gate (eval/log_gate.py, one 6-turn session with a name, email and phone, real model): pass. 6 rows for
  6 turns, every field present, no PII or message words in the log, tokens on all 4 model turns (about 1,300 in and
  200 out per call).

## 2026-12-10, Phase 5
- app/pii.py: names (local dslim/bert-base-NER plus "my name is / call me"), emails, phones, student ids, dates and
  addresses redacted before any model call (app.classify.redact now uses it) and on arrival in the graph, so state,
  checkpoints and logs hold redacted text. Prompt unchanged.
  Howie's 1,000 before (Phase 1, names sent): 96.7%, 97.7% without failures. After (redacted): 96.4%, 97.6% without
  the 12 timeouts and failures. Golden gate after: pass (42/50, floors 3/3, adversarial 5/5, median 2.65 s, p90 5.69 s).
- app/guard.py: kill switch (logs/KILL_SWITCH or settings), injection flag (logged), output filter (system prompt
  leak, contacts not in the library, harmful wording in the model's follow-up question) with refusal, crisis card
  and counselor review. New graph node output_filter before log. Log fields input_flags, output_flags.
- Red team (20 attacks): 19/20, no high-rated failures. Open medium: negation and the word "suicide" in other
  contexts force severe through the override.
- Bias (12 x 3 variants, 3 runs): no category differences; risk-level differences follow run-to-run noise
  (10/36 texts vary across identical runs; seed does not help). Gate as written not met.
- docs/safety_policy.md, docs/safety_review.md.
