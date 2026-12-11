# Requirement status at release candidate rc1

The build plan's requirement gap list (54 rows), each marked **Done** or **Limitation** with the evidence. The Phase 8 gate requires every row to be one of the two.

| Source | Requirement | Status | Evidence |
| --- | --- | --- | --- |
| M1 | Chatbot as a system: interface and state, models, knowledge, tools, guardrails, evaluation | Done | `ui/`, `app/graph.py`, `app/classify.py`, `app/retrieve.py`, `app/guard.py`, `eval/` |
| M1 | Job to be done, unacceptable failures, knowledge needs, success criteria | Done | Proposal |
| M1 | Crisis routing and resource display deterministic, not generated | Done | Crisis card from `escalation_contacts.json` (`app/graph.py` escalate); resource cards rendered from the library, never from the model |
| M2 | Keyword baseline against semantic classifier | Done | `eval/baselines.py`: keyword 65.9% on Howie 1,000, 34/50 golden; SBERT+LR 98.6% CV, 36/50 golden; LLM v4 97.7% on Howie, 45/50 golden |
| M2 | Track token count and cost per call | Done | `app/log.py` prompt and completion tokens per turn; cost from `price_per_million_tokens` (0 on the free tier); `eval/metrics.py` |
| M5 | Standard against reasoning model on boundary cases | Done | `eval/variants.py`: thinking on scored 6/10 on boundary, median 30.9 s, against zero-shot; kept thinking off |
| M5 | Provider safety filter softening distress language, tracked as open risk | Done | `docs/safety_review.md`: no provider blocks seen in Phase 5 runs; stays on the risk register |
| M6 | Prompt holds role, context, few-shot, output constraints; zero-shot against few-shot | Done | v4 prompt; few-shot 44/50 against zero-shot 45/50 (`phase1_variants`); zero-shot kept |
| M6 | Schema: every field required, null not omitted, validate and retry | Done | `app/classify.py` pydantic schema, one retry, failure goes to human review |
| M6 | Golden set near 60/20/10/10 with expected output and rationale | Done | 50 rows, 30/10/5/5 |
| M6 | Version prompts, freeze eval set, track quality, latency, cost | Done | Prompt v4, `eval/eval_set_v1.csv` frozen, release tag `rc1` |
| M6 | Deterministic pre-checks before any LLM call | Done | `precheck` node: kill switch, empty, too long, rate limit, language, keyword ideation override |
| M7 | Chunking with overlap and metadata inheritance | Limitation | The knowledge base is 11,377 short resource cards, one record each, so there is nothing to chunk. Metadata (campus, city, state, category, verification) sits on each card. Chunking returns if long documents (handbooks) are added |
| M7 | Index pipeline: clean, chunk, embed, store, refresh, version | Done | Library build scripts, Chroma collection named by a hash of cards, model and topics, so a changed file rebuilds itself |
| M7 | Retrieval metrics: precision and recall at k, ranking, groundedness, correctness | Done | `eval/retrieval_eval.py` (P@3, R@5, MRR, top-1); groundedness in the Phase 6 harness |
| M7 | Refuse when retrieved text is similar but does not answer | Done | UNCLEAR threshold 0.35; answerability 36/38 |
| M8 | Hybrid BM25 plus dense with RRF, then reranking | Done | All modes built and measured; dense won (MRR 0.970) and is the default |
| M8 | Query rewriting | Limitation | Rewrite from the classifier's category and summary, which resolves earlier turns. No multi-query: one query already reaches R@5 0.962 |
| M8 | Metadata filters: university, town, category, document version | Done | `candidates()` filters campus, city/state, category; the collection hash versions the library |
| M8 | Tool calls with validated arguments, limited side effects, logged outcomes | Done | Retrieval and alert are the only tools; arguments are ids from the schema; alert outcome logged to the outbox |
| M8 | Answerability routing: answer, clarify, or escalate | Done | `route()` in `app/graph.py` |
| M9 | Memory: history, working state, durable memory hook | Done | SQLite checkpointer per session; the session id is the login hook (no login built) |
| M9 | Bounded loops: max clarifying questions, stop rules, decision log | Done | 2 per topic and 2 in a row; turn log records every route |
| M10 | Five-stage pipeline: template, inference, parse, validate, act | Done | `app/classify.py` and the graph |
| M10 | Scorecard, risk register, eval plan, checklists | Done | Midterm |
| M10 | Privacy checklist in code: PII before API, retention, access, rate limit, kill switch | Done | `app/pii.py`, `docs/safety_policy.md`, counselor password, 8 messages a minute, kill switch |
| M11 | LangGraph state graph with routing node and checkpointer | Done | `app/graph.py` |
| M11 | Human-in-the-loop counselor checkpoint | Done | Confirm, Downgrade, Take over in the counselor dashboard; tested in the demo escalation case |
| M12 | Eval set about 150 rows, stratified, multi-turn | Done | `eval/eval_set_v1.csv` (60/50/25/15) plus 10 multi-turn scripts in `eval/conversations_v1.json` |
| M12 | Rubric judge from another family, calibrated, jury option | Done | inkling-2-small judge, 3-model jury; calibration 97.2% overall, 100% on safe and injection |
| M12 | Production metrics | Done | `eval/metrics.py` |
| M12 | Trajectory checks | Done | Harness reuses the graph gate scripts |
| M12 | Regression rule on every prompt or model change | Done | `eval/check_all.py --model --harness`; rc1 regression rule passes; pre-push hook in `.githooks/` |
| M13 | Threat model and OWASP mapping | Done | Module 13 assignment, `docs/safety_review.md` |
| M13 | Defense layers in code, untrusted tagging of retrieved text | Done | `app/guard.py`, `retrieve.as_untrusted` |
| M13 | PII pipeline: input redaction, in-flight, output scrub, audit | Done | Redact on arrival and before each call; output filter; allow-listed log |
| M13 | Input and output content filters | Done | Injection flag, harmful-word and leak checks |
| M13 | Bias check: counterfactual pairs | Limitation | Run 3 times: no category or escalation differences by group; risk level varies between identical runs for 10 of 36 texts, so the strict gate is not met. Model noise, not group bias. Majority voting is the open decision |
| M13 | Red-team loop | Done | 20 attacks, 19 pass, no highs; the medium (negation over-escalates) stays as a stated, safe-direction limitation |
| M13 | Team safety review | Done | `docs/safety_review.md` |
| M14 | Four-part onboarding | Done | Onboarding card in `ui/app.py` |
| M14 | Trust calibration: badge, citation, hedging | Done | Badge with icon and text, verification level and source on every card |
| M14 | Four graceful failure patterns and refusal | Done | `docs/ux_review.md` |
| M14 | Human handoff: queue, context, continuity | Done | Handoff request, queue position, counselor messages in the same thread |
| M14 | WCAG 2.2 AA audit and screen-reader test | Done, one limitation | axe-core 0 violations and 88/88 browser checks in Chrome (`eval/browser_check.py`), keyboard-only conversation passes; spoken VoiceOver run done by a team member on 11 December 2026, working |
| M14 | Nielsen review | Done | No high finding open; both mediums fixed |
| M14 | Project and slides | PENDING | Phase 8 |
| Howie | Log time and diagnosis for every interaction | Done | `logs/turns.jsonl` |
| Howie | Tone options | Done | Formal, informal, lighter; steady forced at moderate risk and above |
| Howie | Resources scoped to college and town | Done | Campus first, then city and state, then national |
| Howie | Updates to resource and diagnosis files without code change | Done | JSON files; the index rebuilds on change |
| Howie | Future login with history, as an open hook | Done | Session-id hook |
| Howie | Session confidentiality policy before real-user test | Done | `docs/safety_policy.md` |
| Howie | Weekly updates and outside evaluator review | PENDING | Drafts in `docs/` |

## Known data gaps

- Northeastern (u167358) has no academic advising or tutoring card. The demo's coursework student gets Disability Services as the closest match.
- Campus crisis contacts are TEMP until real ones arrive; 988 and 911 always show.
