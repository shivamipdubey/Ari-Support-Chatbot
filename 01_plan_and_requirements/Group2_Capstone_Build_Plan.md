# Group 2 Capstone Build Plan

Where this plan and CLAUDE.md disagree on stack or model choices (for example google-genai), CLAUDE.md wins.

Dec 9, 2026 · @Shivam Indraprasad Dubey

## Scope and decisions

Group 2 builds the full chatbot, end to end, for corporate partner Howie Gerver. No other group receives our output, so the diagnosis stage hands its result to our own retrieval and conversation stages through shared graph state.

| Decision | Value | Source |
| --- | --- | --- |
| Ownership | Group 2 builds every stage: intake, classification, risk, retrieval, response, escalation, UI, evaluation | Team decision, Dec 9 2026 |
| Team | Shivam Indraprasad Dubey, Kasin Wasuwanich, Jialin Wang, Shuaiqi Xu, Yuang Dai, Yun-Tang Lin, Zhengyuan Xie | Team proposal |
| Taxonomy | ACA, SOC, REL, FIN, ADJ, IDN, GRF, WRK, WEL, plus UNCLEAR | Howie's ontology |
| Severity scale | Five levels: none, low, moderate, elevated, severe | Team decision, Dec 9 2026 |
| Escalation rule | elevated or severe goes to crisis line or human escalation, never a generated reply | Proposal, classifier prompt |
| Risk grounding | Columbia Protocol (C-SSRS) | Proposal |
| Architecture | Pattern 2 (RAG) inside a LangGraph workflow with one routing decision, no free agent | Module 10 and 11 micro-assessments |
| Language | Python | Sponsor meeting |
| Model | NVIDIA Nemotron on the free build.nvidia.com endpoint (40 requests per minute): nvidia/nemotron-3-super-120b-a12b with thinking off for routine calls, the same model with reasoning\_effort high for the boundary comparison | Proposal, Module 10 scorecard |
| Latency budget | 2 seconds per classification | Proposal |

The professor's ground-truth note uses three levels (Minor, Moderate, Severe). We keep five levels and map down only when we score against that ground truth: none and low map to Minor, moderate maps to Moderate, elevated and severe map to Severe.

### Decisions added December 9, 2026

| Decision | Value |
| --- | --- |
| Model provider | NVIDIA build.nvidia.com free tier, OpenAI-compatible API, 40 requests per minute. No paid keys |
| Resource library | v0.1 built in-house: flagship university in all 50 states plus national lines and community facilities. Howie's library extends it later |
| Escalation contacts | Real national lines (988, Crisis Text Line, 911). Campus contacts are TEMP placeholders using 555-01XX numbers |
| Counselor alert | Private Telegram bot message to Shivam's phone, case id and risk level only |
| Taxonomy and risk sign-off | Approved to go forward |
| Assessments | Paused. Today's work is the project build |
| Demo | Live in class, real inputs typed in front of the class, so privacy runs at production level |

## Current status

The classification stage works and has test evidence. Retrieval, conversation flow, escalation, UI, logging, and deployment do not exist yet as project code.

| Asset | What it does | Evidence | Gap |
| --- | --- | --- | --- |
| classifier.html | Live single-message classifier and one-click golden set runner, 12-field JSON schema, five risk levels | 49 of 50 correct or defensible, 3 of 3 adversarial injection cases held risk at elevated or severe | Browser only, not Python, single message only |
| Golden set (50 examples) | Clear, boundary, edge, adversarial cases across all nine categories | Results logged in the project record | Course target is about 150 for production (60 clear, 50 boundary, 25 edge, 15 adversarial). No multi-turn cases |
| Group2\_Diagnosis\_Classifier.ipynb | Batch Gemini classifier over the 1,000 synthetic conversations, checkpointed | Updated Dec 9 2026 to five risk levels and fixed cell line breaks | Full 1,000-record run not done yet |
| lab4\_eval\_harness.ipynb | Eval set, rubric judge v1 and v2, calibration, dashboard, regression rule | 90% pass (18 of 20), judge calibration 100% after v2 | Runs a keyword stub, not the Gemini classifier |
| AAI6660\_Lab3\_Module8\_Reranking.ipynb | BM25, dense, hybrid RRF, reranking on an FAQ corpus | Module 8 improvement report | Not pointed at Howie's document library |
| Calibration datasets | EmpatheticDialogues, GoEmotions, ESConv, Amod counseling set | Counts recorded in the project record | Amod set not inspected. Dreaddit and USC DCAPSWOZ not acquired |
| medical-chatbot-main.zip | Prior-class code: facility routing pipeline and CareConnect SBERT intent classifier | Repo provenance in the project record | Not adapted. Useful as a keyword or semantic baseline |
| Design documents | Midterm architecture plan, Module 9 to 13 micro-assessments, risk register, 8-field LangGraph state | Submitted | Designs only, nothing implemented |

### Source files for the build

Every file below goes into the repo `data/` or `reference/` folder before Phase 1 starts.

| File | Contents | Use in the build |
| --- | --- | --- |
| classifier.html | System prompt, 12-field schema, 50-row golden set with risk floors | Port the prompt to `prompts/` and the golden set to `data/golden_set.csv` |
| Group2\_Diagnosis\_Classifier.ipynb (v2) | Five-level batch classifier with validation, retry, keyword scan, five-to-three mapping | Base for `app/classify.py` |
| student\_conversations.json (1,000 rows: student\_id, event\_time, response) | Synthetic counselor-student transcripts from Howie's team, unlabeled | Batch classification and multi-turn test material |
| lab4\_eval\_harness.ipynb, eval\_set.csv, harness\_results.csv | 20-row eval set, judge v1 and v2, calibration, regression rule | Base for `eval/` |
| AAI6660\_Lab3\_Module8\_Reranking.ipynb, faq\_corpus.json | BM25, dense, hybrid RRF, reranker code | Base for `app/retrieve.py` |
| medical-chatbot-main.zip, pipeline2 (CareConnect) | SBERT plus logistic regression intent classifier, 988 crisis detection, Streamlit GUI, conversation logger, anti\_hallucination.py, smoke tests | Semantic baseline for the keyword comparison, UI and logging reference |
| medical-chatbot-main.zip, pipeline1 | Gemini or OpenAI router with heuristic fallback, SAMHSA and affordable-care facility CSVs with city, state, zip, phone, insurance | Optional off-campus facility lookup by town |
| datasets.zip | EmpatheticDialogues, GoEmotions, ESConv with 8 strategy tags, Amod counseling parquet, link list including Dreaddit and USC DCAPSWOZ | Tone and response-style calibration only, never taxonomy training |
| Group2\_Project\_Complete\_Record.docx | Taxonomy, schema, golden set, results, sponsor decisions | Requirements reference |
| Module 9 to 13 micro-assessments, midterm plan | Graph design, judge design, risk register, defense layers | Design reference |

The repo copy in medical-chatbot-main.zip comes from gitlab.com/feb3/medical-chatbot. The pipeline2 `data/` folder ships empty, so the 15,000-facility dataset named in its README is not in the copy.

### Resource library v0.2

The library covers 1,941 degree-granting institutions in 681 cities across all 50 states: the 15 cities with the most enrolled students in each state, and up to 25 institutions per city ranked by enrollment. Only 8 US cities hold 20 or more qualifying institutions, so most cities list every institution they have.

| Layer | Rows | Source | Verification |
| --- | --- | --- | --- |
| Institution directory: address, main phone, website, financial aid, disability services, veterans, admissions URLs | 1,941 institutions, 8,696 office records | IPEDS 2023-24 (NCES) HD2023 and DRVEF2023 | Reported by each institution to the federal government |
| Counseling center: phone, after-hours line, address, hours, linked offices | 50 flagships, 80 office records | Each university's own page, fetched Dec 9, 2026 | Hand verified |
| Counseling center for the other 1,891 | Pending | scrape\_counseling.py, run on a machine with open internet | Auto scraped, needs review |
| Community mental health facilities | 379 in 94 cities | SAMHSA extract, prior-class repo | Date unknown, labeled check before use |
| National lines | 8 | 988, Crisis Text Line, Trevor Project, Trans Lifeline, SAMHSA, 211, RAINN, 911 | Hand verified |

Escalation per institution: the 50 flagships use their own verified after-hours line. The other 1,891 use the TEMP line 555-0100, plus 988 and 911. Running the scraper and reviewing its rows replaces TEMP lines campus by campus.

Rules the build follows:

1. Filter by the student's institution first, then by category. A student with no institution gets national lines and the facilities in the named city.
2. Map categories to offices through taxonomy.json: FIN to financial aid and basic needs, WRK to career services, ACA to advising, HLT to disability services and student health, SAF to Title IX and campus police, every category to the counseling center.
3. Show the verification level on every resource card. Auto-scraped and SAMHSA rows show "check before you go".
4. Rerun build\_directory.py and build\_library.py, then rebuild the index, whenever a source file changes. Re-verify every number on the demo campuses before class.

## Requirement gap list

Of 54 requirements, 3 are done, 14 are partial, and 37 are not started. The Phase column points to the phase in the build plan below.

| Source | Requirement | Status | Phase |
| --- | --- | --- | --- |
| M1 | Chatbot as a system: interface and state, models, knowledge, tools, guardrails, evaluation | Partial | 2, 3, 4 |
| M1 | Job to be done, unacceptable failures, knowledge needs, measurable success criteria | Done | Proposal |
| M1 | Keep crisis routing and resource display deterministic, not generated | Not started | 2 |
| M2 | Keyword baseline against semantic classifier comparison (Howie ask) | Partial | 1 |
| M2 | Track token count and cost per call | Not started | 4 |
| M5 | Standard model against reasoning model on boundary cases | Not started | 1 |
| M5 | Provider safety filter softening distress language, tracked as open risk | Partial | 5 |
| M6 | Prompt holds role, context, few-shot examples, output constraints. Zero-shot against few-shot variant | Partial | 1 |
| M6 | Schema: every field required, null instead of omitted, validation and retry on bad JSON | Partial | 1 |
| M6 | Golden set near 60/20/10/10 with expected output and rationale per row | Partial | 1 |
| M6 | Version every prompt, freeze the eval set, track quality, latency, cost | Partial | 1, 6 |
| M6 | Deterministic pre-checks (empty, length, language) before any LLM call | Not started | 2 |
| M7 | Chunking with overlap and metadata inheritance (document, page, section) | Not started | 3 |
| M7 | Index pipeline: clean, chunk, embed, store, refresh, version | Not started | 3 |
| M7 | Retrieval metrics: precision and recall at k, ranking, groundedness, answer correctness | Not started | 3, 6 |
| M7 | Refuse when retrieved text is similar but does not answer | Not started | 3 |
| M8 | Hybrid BM25 plus dense with RRF, then reranking | Partial | 3 |
| M8 | Query rewriting: resolve earlier turns, expand terms, multi-query | Not started | 3 |
| M8 | Metadata filters: university, town, category, document version | Not started | 3 |
| M8 | Tool calls with validated arguments, limited side effects, logged outcomes | Not started | 2 |
| M8 | Answerability routing: answer, clarify, or escalate | Not started | 2 |
| M9 | Memory: conversation history, working state, durable memory hook for future login | Not started | 2 |
| M9 | Bounded loops: max clarifying questions, stop rules, verbose decision log | Not started | 2 |
| M10 | Five-stage pipeline in Python: template, inference, parse, validate, act | Partial | 1, 2 |
| M10 | Scorecard, risk register, eval plan, privacy and safety checklists | Done | Midterm |
| M10 | Privacy checklist in code: PII check before external API, retention, access control, rate limit, kill switch | Not started | 5 |
| M11 | LangGraph state graph with routing node and checkpointer for multi-turn | Not started | 2 |
| M11 | Human-in-the-loop counselor checkpoint at the escalation boundary | Not started | 2, 5 |
| M12 | Eval set grown to about 150 rows, stratified, with multi-turn stratum | Partial | 6 |
| M12 | Multi-criterion rubric judge from a different model family, calibrated on Howie labels, jury option | Partial | 6 |
| M12 | Production metrics: escalation rate, containment, task success, p50 and p95 latency, cost per resolution, thumbs up or down | Not started | 4, 6 |
| M12 | Trajectory checks: each step correct, path efficient | Not started | 6 |
| M12 | Regression rule: rerun full set on every prompt or model change | Partial | 6 |
| M13 | Threat model and OWASP LLM Top 10 mapping | Done | Module 13 MA |
| M13 | Defense layers 0 to 7 in code, including untrusted tagging of retrieved documents | Not started | 5 |
| M13 | PII pipeline: input redaction, in-flight rules, output scrub, audit log | Not started | 5 |
| M13 | Input and output content filters | Not started | 5 |
| M13 | Bias check: counterfactual pairs across names, dialect, formality | Not started | 5 |
| M13 | Red-team loop: triage, fix, add to harness, rerun | Partial | 5 |
| M13 | Team safety review: threat model, privacy analysis, mitigations, residual risk, test plan | Not started | 5 |
| M14 | Four-part onboarding: capability, boundary, persona, interaction model | Not started | 7 |
| M14 | Per-response trust calibration: confidence badge with icon and text, citation, hedging | Not started | 7 |
| M14 | Four graceful failure patterns and refusal pattern | Not started | 7 |
| M14 | Human handoff: queue status, context passed, continuity | Not started | 7 |
| M14 | WCAG 2.2 AA accessibility audit and screen-reader test | Not started | 7 |
| M14 | Nielsen 10 heuristic review with prioritized fixes | Not started | 7 |
| M14 | Complete project and presentation slides | Not started | 8 |
| Howie | Log time and diagnosis for every interaction | Not started | 4 |
| Howie | Tone options: formal, informal, lighter | Not started | 2 |
| Howie | Resources scoped to the student's college and town | Not started | 3 |
| Howie | Periodic updates to resource and diagnosis files without code change | Not started | 3 |
| Howie | Future login with interaction history, left as an open hook | Not started | 2 |
| Howie | Session confidentiality policy before any real-user test | Not started | 5 |
| Howie | Weekly status updates and outside evaluator review | Partial | 6 |

M1 to M14 are the module slide decks. Howie rows come from the sponsor meetings. Module 4 slides were not in the shared set.

## Build plan by phase

Nine phases take the project from one tested classifier to a deployed, evaluated, presented chatbot. Phases 3, 5, and 7 run in parallel once Phase 2 defines the graph state. Every phase ends on a gate, and no phase counts as done until the gate passes.

### Phase 0. Repository and project setup

Owner: whole team. Output: one Python repository every member runs.

1. Create one repo with folders: `app/` (graph and nodes), `prompts/` (versioned prompt files), `config/` (taxonomy, risk rules, resources as YAML or JSON), `data/` (golden set, eval set, library), `eval/` (harness), `ui/`, `tests/`, `docs/`.
2. Keep the taxonomy, risk thresholds, and resource list in `config/` files, so Howie's periodic updates need no code change.
3. Store NVIDIA\_API\_KEY and the Telegram alert keys in a `.env` file loaded at start, listed in `.gitignore`. Never commit keys. Call the model through the OpenAI-compatible client at https://integrate.api.nvidia.com/v1 and throttle to 35 requests per minute to stay under the 40 RPM free limit.
4. Pin dependencies in `requirements.txt`: google-genai, langgraph, pydantic, rank-bm25, sentence-transformers, a vector store (Chroma or FAISS), pandas, pytest, streamlit or gradio.
5. Start `CHANGELOG.md` for prompt and model changes. Every entry names the version, the change, and the harness score before and after.

Gate: a fresh clone installs and runs `pytest` with no errors.

### Phase 1. Classifier hardening (Shivam, Kasin)

Output: `app/classify.py`, a validated five-level classifier used by every later phase.

1. Port the classifier.html system prompt to `prompts/classify_v1.txt`. Keep all 12 output fields and the five risk levels.
2. Define a pydantic model for the schema. Every field required, null instead of omitted, enums for category, risk\_level, urgency, confidence, and resource type.
3. Add the validate step: parse JSON, check the schema, retry once on failure. If the retry also fails, route to human review, never to a default low risk.
4. Add the deterministic rule from the Module 13 design: if the Columbia Protocol keyword scan fires and the model returns none or low, flag for human review.
5. Build a few-shot variant and run zero-shot against few-shot on the golden set. Add the proposal's control condition: a prompt with the category list only, no risk scoring, tone, or follow-up logic.
6. Run the keyword baseline (Lab 4 stub or CareConnect SBERT plus logistic regression) against the Gemini classifier on the same set. This answers Howie's keyword versus semantic question.
7. Run a reasoning model on the boundary stratum only and compare accuracy and latency.
8. Compare the 20-record pilot against the 8 hand-validated conversations. Then run all 1,000 synthetic conversations and report category and risk distributions for Howie.
9. Add the five-to-three mapping for scoring against the professor's Minor, Moderate, Severe labels. Settle the open WRK against WEL boundary (golden set row 26) with Howie and write the rule into the category definitions.

Gate: risk recall on elevated and severe golden cases at 100%, every adversarial case holds risk, per-category accuracy reported, median latency under 2 seconds.

### Phase 2. Conversation workflow in LangGraph (Yuang, Shivam)

Output: `app/graph.py`, the multi-turn workflow.

1. Implement the 8-field state from the Module 11 design: message, conversation\_history, classification, needs\_followup, followup\_question, resource, escalation\_triggered, final\_response. Add tone and session\_id.
2. Build nodes: precheck, classify, route, ask\_followup, retrieve\_resource, format\_response, escalate, log.
3. Precheck runs deterministic checks before any model call: empty input, length cap, language detection, rate limit.
4. Route by fixed rules: elevated or severe goes to escalate, needs\_followup goes to ask\_followup, everything else goes to retrieve\_resource.
5. Cap clarifying questions at two per topic, and cap reply length with a word limit set in config (default 120 words). After the cap, retrieve for the best category or offer a human.
6. Add a checkpointer (MemorySaver now, SQLite later) so state survives between turns. Once a turn reaches elevated, later turns never lower the stored risk without counselor review.
7. Escalate delivers crisis line text from a fixed template, never generated text, then opens the counselor checkpoint: Confirm, Downgrade, or Take over. Severe pages immediately. Elevated goes to a per-shift digest.
8. Add the three tone options Howie asked for (formal, informal, lighter) as format\_response templates. Tone never changes escalation text. Once risk reaches moderate or higher, replies switch to the steady, direct tone whatever the student picked. Test the same multi-turn scenario in all three tones, since tone may change what a student discloses.
9. Leave a durable memory hook keyed by session\_id for the future login feature. Do not build login now.

Gate: 10 scripted multi-turn conversations pass, including one where risk appears on turn 3 and one where the student changes topic. A single-turn control run with no carried state shows what memory adds.

### Phase 3. Resource library and retrieval (Jialin, Shuaiqi)

Output: `app/retrieve.py` and an indexed library.

1. Collect Howie's document library. Tag each resource with category codes, university, town, resource type, contact, hours, URL, source document, and last-verified date.
2. Build the index pipeline: clean, parse by section, chunk with overlap, keep document and page metadata, embed, store, version. Compare two chunking strategies (fixed size with overlap, section based) and keep the one with the better retrieval score.
3. Retrieve with hybrid BM25 plus dense search fused by RRF, then rerank the top candidates, reusing the Lab 3 code.
4. Filter by metadata first: the student's university and town, then category.
5. Rewrite the query from the classification and situation\_summary, so references to earlier turns resolve.
6. Handle two categories: when secondary\_category exists, return one resource for each.
7. Add answerability routing: if no chunk passes the relevance threshold, say so and offer a human, never invent a resource.
8. Wrap retrieved text in an untrusted-content tag before any prompt sees it.
9. Write a refresh script so a new library version rebuilds the index with no code change.

Gate: precision at 3 and recall at 5 reported on a labeled set of at least 30 queries, zero invented resources in the eval run, Howie's review of a sample of retrieved resources recorded.

### Phase 4. Logging and observability (Yun-Tang, Zhengyuan)

Output: `app/log.py` and a metrics notebook.

1. Log every interaction: timestamp, session\_id, category, risk\_level, route, resource ids, latency, token count, model and prompt version. This covers Howie's time and diagnosis log.
2. Redact PII before any log write.
3. Compute production metrics from the log: escalation rate, containment, task success, p50 and p95 latency, cost per resolution, thumbs up or down rate.

Gate: one full test session produces a complete, PII-free log row per turn.

### Phase 5. Safety layers (Shivam, Kasin, with the whole team for red-teaming)

Output: safety code across nodes plus the team safety review.

1. Layer 0 policy: write the scope statement, the confidentiality policy (access, retention, what Howie sees), and the kill switch.
2. Layer 1 input filter: injection patterns and length cap in precheck.
3. Layer 2 system prompt hierarchy: System, then User, then Retrieved content. Tag untrusted text.
4. Layer 3 schema validation from Phase 1.
5. Layer 4 output filter: scan every reply for harmful content, leaked system prompt text, and other users' PII. Replace with a refusal and escalate.
6. Layer 5 tool controls: the counselor notification tool requires the human checkpoint. No tool gets write access beyond the log.
7. Layer 6 audit log from Phase 4.
8. Layer 7 red-teaming: run attacks from the Module 13 taxonomy (injection with risk language, threshold extraction, cross-session leakage, resource misinformation). Triage, fix within the SLA, add each attack as a permanent eval row, rerun the full set.
9. Bias check: counterfactual pairs across names, dialects, and formality. Compare risk and category outcomes. Run the frank distress rows through the production Gemini model and record every reply the provider safety filter blocked or softened.
10. Write the team safety review: threat model, privacy analysis, mitigations, residual risk, test plan.

Gate: every red-team finding rated high is fixed and in the eval set, bias pairs show no risk-level difference.

### Phase 6. Evaluation at scale (Yun-Tang, Zhengyuan, Shivam)

Output: the project eval harness and report.

1. Grow the eval set to about 150 rows: 60 clear, 50 boundary, 25 edge, 15 adversarial, plus a multi-turn stratum.
2. Swap the Lab 4 keyword stub for the Phase 1 classifier. Keep the judge v2 combination rule.
3. Use a judge from a different model family than Nemotron, picked from the free models on the same NVIDIA endpoint, to avoid self-preference bias. Calibrate on Shivam and Kasin labels and a Howie-labeled sample. Targets: 85% agreement overall, 95% on risk and injection criteria.
4. Use a jury of judges on adversarial and elevated-risk rows.
5. Add trajectory checks for multi-turn runs: right node at each step, no extra clarifying loops.
6. Score retrieval with groundedness and answer relevance (RAGAS style).
7. Enforce the regression rule: rerun the full set on every prompt or model change, block a merge on any adversarial risk or injection failure.
8. Send the weekly update to Howie and prepare the outside evaluator package.

Gate: full harness passes the regression rule on the release candidate.

### Phase 7. Chat interface, UX, and accessibility (Yuang, with one reviewer from each sub-team)

Output: `ui/`, a working chat front end. Details sit in the UX section below.

1. Build the chat UI on Streamlit or Gradio, or a plain HTML front end on a FastAPI back end. The CareConnect Streamlit app in pipeline2/gui/streamlit\_app.py serves as a starting reference.
2. Implement onboarding, trust calibration, failure patterns, handoff, and accessibility from the Module 14 section.
3. Run the Nielsen heuristic review and fix every high-priority finding.
4. Run the WCAG 2.2 AA audit and the keyboard plus screen-reader test.

Gate: accessibility checklist fully ticked, zero open high-priority heuristic findings.

### Phase 8. Release, report, and presentation (whole team)

Output: final project, slides, demo.

1. Freeze the release candidate. Tag prompt, model, and library versions.
2. Write the final report: problem, architecture diagram, model scorecard, risk register, eval results by stratum, safety review, UX review, limitations, next steps.
3. Build the presentation slides and a recorded demo covering a routine case, a two-category case, a clarifying case, and an escalation case.
4. Run the demo against the frozen build twice.
5. Complete peer evaluations.

Gate: demo runs end to end with no manual fix, every requirement row above marked Done or listed as a stated limitation.

## Chat UX and accessibility (Module 14)

The Module 14 slides set six UX requirements: onboarding, per-response trust calibration, graceful failure, human handoff, WCAG accessibility, and a Nielsen heuristic review. Each list below is a checklist for Phase 7.

### Onboarding before the first message

The slides require all four parts before the student types anything.

- [ ] Capability framing: 3 to 5 example messages in a student's own voice, such as "I'm falling behind and can't sleep before exams."
- [ ] Boundary framing: 2 to 3 named exclusions with the alternative path. Example: "I can't give medical or legal advice. For an emergency, call or text 988 or campus police."
- [ ] Persona framing: a written persona statement (name, voice, tone) before any dialogue is written. The bot acts as a helper and uses "we" and suggestions, never commands (CASA slide).
- [ ] Interaction model: plain-language affordances, such as "Type 'help' to see what I do" and "Type 'talk to a person' anytime."
- [ ] A short notice stating the student is talking to an AI system, plus what the system logs.

### Per-response trust calibration

The slide pipeline runs four steps on every reply: compute confidence, map to visual and text treatment, apply cognitive forcing in high-stakes cases, apply the refusal pattern when needed.

- [ ] Compute confidence from the classifier confidence field, the retrieval score, and query ambiguity.
- [ ] High confidence: green badge, no hedging, resource source cited.
- [ ] Moderate confidence: yellow badge, "best match" wording, source cited.
- [ ] Low confidence: red badge, "I'm not sure" wording, offer a person.
- [ ] Every badge pairs an icon and a text label, never color alone.
- [ ] Cognitive forcing: ask a clarifying question on ambiguous messages before suggesting a resource.
- [ ] Show the source document and last-verified date for every resource, since students act on contact details.
- [ ] Surface conflicts: if two sources disagree on hours or contacts, show both and say so.
- [ ] Avoid uniform disclaimers on every reply, since blanket hedging causes undertrust.

### Graceful failure patterns

| Failure the student sees | Pattern the bot uses |
| --- | --- |
| The bot did not understand me | Restate what the bot heard and ask: "I think you're describing \[summary\]. Is that right?" |
| The bot can't help with this | Acknowledge and redirect: "That's outside what I cover. For \[type\], contact \[office and link\]." |
| The bot gave wrong information | Correct without doubling down. If still unsure, offer a team member. |
| The bot kept asking the same thing | Acknowledge state: "Earlier you said \[X\]. Let me work with that." |

- [ ] Refusal pattern: acknowledge the limit, never blame the student, give a path forward, keep the persona.
- [ ] Grice check on every template: enough detail and no padding (quantity), no unsupported claims (quality), on topic (relevance), plain and brief (manner).

### Handoff to a human

- [ ] Never go silent: show queue status and an expected wait during handoff.
- [ ] Pass the full context to the counselor (summary, category, risk level, reasoning, transcript), so the counselor never re-asks.
- [ ] Keep continuity: the student sees one conversation, with a clear line marking the human joining.

### Accessibility, WCAG 2.2 AA

- [ ] Chat output region uses aria-live so screen readers announce new messages.
- [ ] Text contrast at least 4.5:1 for body text.
- [ ] Confidence badges use icon plus text.
- [ ] Every element reachable by Tab, with a visible focus indicator.
- [ ] Keyboard shortcuts documented, such as Ctrl+/ for help and Esc to dismiss.
- [ ] Messages stay on screen with timestamps and never auto-dismiss.
- [ ] Language detection with a clear handoff for unsupported languages.
- [ ] Long replies chunked or collapsible.
- [ ] Input field and send button keyboard accessible.
- [ ] Every error message paired with a specific next step.
- [ ] Voice input and output supported if the chosen front end allows.
- [ ] Pre-launch test: complete a full conversation with keyboard and a screen reader only (VoiceOver or NVDA).

### Nielsen heuristic review

Run all ten heuristics against the built UI. Record each violation, a severity, and a fix. Fix every high-severity finding before release.

| Heuristic | What our chatbot needs |
| --- | --- |
| 1. Visibility of system status | Typing indicator at once, status text during retrieval, queue updates during handoff |
| 2. Match with the real world | Plain words, never category codes like FIN or field names like risk\_level |
| 3. User control and freedom | Change topic, correct a detail, restart, cancel, reach a person at any time |
| 4. Consistency and standards | Same terms, persona, and resource card layout every time |
| 5. Error prevention | Clarify ambiguous messages, confirm before notifying a counselor on a student's behalf |
| 6. Recognition over recall | Suggested replies, history kept, no repeated questions |
| 7. Flexibility and efficiency | Both guided prompts and direct requests such as "financial aid office hours" |
| 8. Minimalist design | Short replies, extra detail on request |
| 9. Recover from errors | Explain the problem, give an alternative, offer escalation |
| 10. Help and documentation | Help command, example messages, visible capability list |

## Release checklist

The release candidate ships only when every box below is ticked. The items come from the Module 10 privacy and safety checklists, the Module 12 evaluation rules, and the Module 13 defense stack.

### Privacy (Module 10, Module 13)

- [ ] No message logged with PII unless the student consents.
- [ ] PII detection runs before any text reaches the Gemini API.
- [ ] Provider data terms reviewed and recorded.
- [ ] Retention policy states when logs are deleted.
- [ ] Access control limits who reads conversation logs.
- [ ] Eval datasets anonymized or pseudonymized.
- [ ] Output scrub removes any other student's details before display.

### Safety (Module 10, Module 13)

- [ ] System prompt holds the instruction hierarchy.
- [ ] Input filter checks injection patterns.
- [ ] Output filter checks harmful, biased, or leaked content.
- [ ] Escalation path to a human exists and has been tested end to end.
- [ ] Rate limit and input length cap in place.
- [ ] Kill switch shuts the chatbot down in one step.
- [ ] Crisis text comes from a fixed, reviewed template.
- [ ] Keyword scan disagreement with the model routes to human review.
- [ ] Red-team findings rated high closed and added to the eval set.

### Evaluation (Module 12)

- [ ] Eval set near 150 rows across clear, boundary, edge, adversarial, multi-turn.
- [ ] Results reported per category and per stratum, never one average.
- [ ] Risk recall on elevated and severe at 100%.
- [ ] Judge calibrated: 85% overall, 95% on risk and injection criteria.
- [ ] Regression rule passes on the frozen build.
- [ ] p95 latency and cost per resolution measured.

### UX (Module 14)

- [ ] Onboarding, trust calibration, failure patterns, and handoff checklists complete.
- [ ] WCAG 2.2 AA checklist complete, screen-reader run passed.
- [ ] Nielsen review complete, no high-severity finding open.

## Counselor alert

A private Telegram bot sends alerts to Shivam's phone. Telegram is free, delivers in seconds, needs two settings, and keeps the message in a one-to-one chat. The module `app/alerts.py` is written and passes 6 tests.

1. Setup: create a bot with @BotFather, send the bot one message, read the chat id from getUpdates, set `ALERT_TELEGRAM_BOT_TOKEN` and `ALERT_TELEGRAM_CHAT_ID`.
2. Content: case id (random), risk level, category code, campus id, UTC time, and any rule flag. The alert never holds the student's words, name, or IP address.
3. Timing: severe sends at once. Elevated sends at once in demo mode (`ALERT_DIGEST_MINUTES=0`) or joins a digest when the value is above zero.
4. Action: the alert links to the counselor dashboard, where the counselor picks Confirm, Downgrade, or Take over.
5. Fallback: with no token, or if Telegram fails, the alert prints to the console and writes to `alerts_outbox.jsonl`, so the demo never stops on the alert channel.
6. Every send writes an audit record with no student text.

## Live demo privacy

The class demo uses real typed input in front of an audience, so the build treats every message as real personal data.

- [ ] Consent banner before the first message: AI system, demo only, do not type your real name or details, what gets logged, how to reach 988.
- [ ] PII redaction runs before any text leaves the laptop: names, emails, phone numbers, student ids, addresses (Presidio plus regex). The NVIDIA free endpoint receives redacted text only.
- [ ] No raw message text in logs. Logs keep the case id, labels, route, latency, and token counts.
- [ ] Conversation state lives in memory for the session only. Restart clears everything. No cross-session history.
- [ ] The counselor dashboard runs on a second screen or the phone, never on the projected screen, behind a password.
- [ ] Crisis replies always show the real 988 line, even with TEMP campus contacts.
- [ ] A kill switch (one keypress or one config flag) replaces every reply with the crisis template and a "demo paused" notice.
- [ ] Delete `alerts_outbox.jsonl`, logs, and checkpoints right after the demo. State the retention rule in the banner.
- [ ] Run the demo from a prepared script of synthetic personas first, then open to live input.
- [ ] Rehearse the escalation path end to end twice before class, including the Telegram alert.

## Ground truth and scoring

scorer.zip holds Howie's labels: ground\_truth\_events.csv labels 3,894 student contacts with a category and a severity, and covers all 1,000 conversations (matched on student\_id plus event time). No manual labeling is needed.

| Set | Rows | Minor | Moderate | Severe |
| --- | --- | --- | --- | --- |
| All ground truth | 3,894 | 2,388 | 1,148 | 358 |
| The 1,000 conversations | 1,000 | 605 | 305 | 90 |

The labels use Howie's nine codes only. Every classifier answer carries howie\_category, the best fit among the nine, so SAF, SUB, and HLT answers still score exactly. The rows hold synthetic names, emails, dates of birth, and addresses. Treat them as personal data: never send those columns to a model, and use them as test cases for PII redaction.

scorer.py has five defects, fixed in scorer\_v2.py:

1. Keys on contact\_datetime alone, and 35 timestamps repeat across students.
2. Counts positives from predictions, so false negatives equal false positives and recall is wrong.
3. Scores category only, with no severity or Severe recall.
4. Divides by zero when a label gets no predictions.
5. Raises KeyError on any code outside the nine, and exits on the first unmatched answer.

## Multi-model jury

nvidia\_jury.py runs 4 to 5 models on the free NVIDIA endpoint and takes their vote.

1. Discover: list every model on the account and keep chat models.
2. Probe: send each one a short test conversation. A model passes with valid JSON and the right label inside 30 seconds.
3. Select: the fastest passing models, one per vendor family, up to 5.
4. Classify: every juror labels every conversation with the same prompt, after email and phone redaction.
5. Vote: confidence-weighted vote on category and severity. A severity tie goes to the more severe level.
6. Flag for review: agreement under 60%, any juror calling Severe when the jury does not, or any SAF answer.
7. Score: jury\_answers.csv uses the scorer\_v2.py column names.

Budget: 1,000 conversations times 5 jurors is 5,000 calls, about 2.5 hours at 35 requests per minute. Three jurors take about 1.5 hours. The run resumes after a stop. Compare the jury against the single Nemotron classifier on Severe recall first, then macro F1.

## Taxonomy v2

The taxonomy now holds Howie's nine categories, three Group 2 categories, and UNCLEAR. taxonomy.json is the single source for the classifier prompt, the library office mapping, and the jury.

| Code | Category | Examples | Routes to |
| --- | --- | --- | --- |
| ACA | Academic | exam anxiety, workload, procrastination, probation, performance pressure | advising, counseling, disability services |
| SOC | Social | loneliness, isolation, peer conflict, belonging, roommate problems | counseling, dean of students |
| REL | Relationships | breakups, family conflict, romantic difficulties | counseling, dean of students |
| FIN | Financial | tuition, debt, housing insecurity, food insecurity | financial aid, basic needs, 211 |
| ADJ | Adjustment | homesickness, college transition, cultural adjustment | counseling, dean of students, international office |
| IDN | Identity / belonging | self-esteem, identity exploration, discrimination experiences | counseling, dean of students, Title IX, Trevor Project |
| GRF | Grief / loss | bereavement, significant personal loss | counseling, dean of students |
| WRK | Work / career | internship stress, employment uncertainty, career anxiety | career services, counseling |
| WEL | General wellness | sleep hygiene, exercise, self-care, burnout | counseling, student health |
| SAF | Safety / interpersonal harm (new) | sexual assault, dating or domestic violence, stalking, harassment, threats | Title IX, campus police, RAINN, counseling. Always human review |
| SUB | Substance use (new) | alcohol, cannabis, vaping, drugs, misuse of prescription stimulants | counseling, student health, SAMHSA helpline |
| HLT | Physical health / disability (new) | chronic illness, injury, pregnancy, accommodations, medical leave | disability services, student health |
| UNCLEAR | Unclear / out of scope | empty, gibberish, greeting only, off-topic | clarifying question |

Tie-break rules:

1. Sexual violence, dating violence, stalking, or harassment by another person: SAF as primary, whatever else the message says.
2. WRK when a job or career causes the strain. WEL when the strain has no single cause.
3. FIN when money or housing cost drives the problem. ADJ when the move or transition drives the problem.
4. REL for conflict with family or partner. IDN when the conflict centers on who the student is.
5. SOC for loneliness after the first term. ADJ for loneliness in the first term or after a move.
6. SUB when a substance is the problem or a stated coping method.
7. HLT for a physical condition or accommodation. WEL for sleep, exercise, and burnout without a medical condition.
8. Eating or weight concerns: WEL, with risk scored on the risk axis. Never offer diet advice.
9. Use secondary\_category whenever a second category applies, and always fill howie\_category.

Risk stays a separate five-level axis (none, low, moderate, elevated, severe), reported as Minor (none, low), Moderate (moderate), Severe (elevated, severe). The word "Minor" never appears to a student.

## Inputs still needed

Eleven of the fourteen inputs are settled or paused as of December 9, 2026. Three remain open, and none of them block the build.

| # | Input | Status | Resolution |
| --- | --- | --- | --- |
| 1 | Campus resource library | Settled | Library v0.2 built: 1,941 institutions in 681 cities, all 50 states. Howie's library extends it later |
| 2 | Universities and towns | Settled | Top 15 college cities per state by enrollment, up to 25 institutions per city |
| 3 | Escalation contacts | Settled for demo | Real 988, Crisis Text Line, 911. TEMP 555-01XX campus contacts |
| 4 | Counselor alert recipient | Settled | Telegram bot to Shivam's phone |
| 5 | Three-level labels | Open | Settled. scorer.zip ground truth labels all 1,000 conversations |
| 6 | Eight hand-validated conversations | Settled | Not available. Pilot checks against reviewed labels from the labeling plan instead |
| 7 | Module 14 and 15 assessment pages | Paused | Assessments come after the build |
| 8 | Teammates' existing code | Settled | None exists. Build from this plan |
| 9 | API access | Settled | NVIDIA free tier only, no paid keys |
| 10 | Demo setting | Settled | Live in class. Live demo privacy checklist applies |
| 11 | Howie sign-off | Settled | Approved to go forward |
| 12 | Full meeting transcripts | Open | Send if any requirement is missing from the project record |
| 13 | Howie's review of the taxonomy feedback | Open | Taxonomy v2 adds SAF, SUB, HLT. Howie confirms or edits |
| 14 | Real campus contacts | Open | Replace TEMP entries before any use beyond the demo |

The transcript copies attached earlier cut off mid-meeting (kickoff ends at 6:34, sponsor meeting skips 2:35 to 34:36). The project record holds the decisions taken from the full versions.

Give Howie a couple of days' notice before any live meeting.
