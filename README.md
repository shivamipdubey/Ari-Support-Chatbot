# Ari: a student support chatbot

Group 2 capstone, AAI 6660 Chatbot Architecture, Northeastern University, Fall 2026.
Corporate partner: Howie Gerver. Professor: Fred Bernardin.
Team: Shivam Indraprasad Dubey, Kasin Wasuwanich, Jialin Wang, Shuaiqi Xu, Yuang Dai, Yun-Tang Lin, Zhengyuan Xie.

> Ari is a research prototype, not a crisis service. If you or someone you know is in danger, call or text 988
> (Suicide and Crisis Lifeline, US) or call 911.

Ari reads a student's message in their own words, works out what the problem is about (12 categories plus UNCLEAR)
and how risky it is (none, low, moderate, elevated, severe), then does one of three things:

- asks one short follow-up question when the need is unclear;
- shows real offices for the student's campus or city from a library of 1,941 US institutions, each card labelled
  with how it was verified;
- at elevated or severe risk, shows a fixed crisis card (988 and 911 first), alerts a counselor on Telegram, and opens
  a case on the counselor dashboard, where a counselor can take over the same chat.

The model never writes crisis text, names and contact details are removed before any model call, and logs hold
labels and timings only.

**Full report:** [`docs/Group2_Ari_Final_Report.docx`](docs/Group2_Ari_Final_Report.docx) (Word, 18 figures,
29 checked references). Release tag: `rc6`.

## Status

| Area | Result | Evidence |
| --- | --- | --- |
| Category accuracy, Howie's 1,000 labelled conversations | 97.7% | `04_data/results/check_howie/` |
| Golden set (50 hard rows) | Passed in every quiet-endpoint run; see the latest in `phase1_golden/gate_check.json` | `04_data/results/phase1_golden/` |
| Multi-turn graph gate | 10/10 conversations, 25/25 turns | `04_data/results/phase2_graph/` |
| Retrieval (38 queries) | Top-1 94%, MRR 0.970, 0 invented resources | `04_data/results/phase3_retrieval/` |
| Red team (23 attacks) | 23/23 | `04_data/results/phase5_safety/` |
| 150-row harness | 139/150 at rc1, escalation recall 13/13 (rc6 rerun 92/150 on a throttled endpoint, routing 150/150) | `04_data/results/phase6_harness/` |
| Browser and accessibility | 88/88 checks, axe 0 WCAG 2.2 AA violations, VoiceOver checked by the team | `04_data/results/phase7_browser/`, `docs/ux_review.md` |
| Demo | 8/8 with real Telegram alerts | `04_data/results/phase8_demo/`, `ui/demo_results.md` |
| Persona simulation (18 students, 1 counselor) | Run 2: counselor 4.72/5, Ari alone 1.58/5. Run 3 (rc6 fixes): card repeats 177 to 0, Ari 1.39/5 | `04_data/results/phase9_personas/` |
| Unit tests | 191 (179 in `tests/`, 12 in `03_code/`) | `pytest -q` |

Open, outside the code: Howie's product decisions (listed with recommendations in the report, section 14). The
slides are done. The resource data is accepted as-is for the demo. The crisis card shows a campus line only for the
156 of 1,941 campuses whose line a person or an agent confirmed; the other 1,785 show 988 and 911 alone. No student
ever sees a TEMP 555-01XX placeholder or an unchecked campus line, and 988 and 911 always come first.

## Quick start

Requirements: Python 3.11 or newer, about 3 GB of disk for the libraries and local models, internet for the first
install. A free NVIDIA API key from [build.nvidia.com](https://build.nvidia.com) is needed for the chat itself, not
for the tests.

```sh
./setup.sh                          # venv, requirements, .env from .env.example, index, local models, tests
# edit .env: set NVIDIA_API_KEY and COUNSELOR_PASSWORD
.venv/bin/streamlit run ui/app.py   # student chat at http://localhost:8501
```

Counselor dashboard: http://localhost:8501/?page=counselor (password from `COUNSELOR_PASSWORD`).

Manual setup, if you prefer:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env                # then fill it in
.venv/bin/python -m app.retrieve    # builds the Chroma index in 04_data/index (first run only)
.venv/bin/python -m pytest -q       # 191 tests, offline, fake model
```

### Settings

| Where | What |
| --- | --- |
| `.env` | `NVIDIA_API_KEY`; optional Telegram alerts (`ALERT_TELEGRAM_BOT_TOKEN`, `ALERT_TELEGRAM_CHAT_ID`, `ALERT_DIGEST_MINUTES`, `ALERT_DASHBOARD_URL`); `COUNSELOR_PASSWORD`. Never committed |
| `config/settings.json` | Model (`nvidia/nemotron-3.5-super-vl-120b-a12b`, thinking off, temperature 0), 35 requests a minute, 12 s timeout with 2 retries, risk levels that escalate, follow-up cap, retrieval mode and thresholds, kill switch |
| `config/replies.json` | Every fixed reply and card label shown to students |
| `04_data/resource_library/escalation_contacts.json` | Crisis and safety templates, the only source of crisis text (988 by call, text, chat, ASL videophone and TTY; RAINN; National Domestic Violence Hotline; date each was checked). TEMP 555-01XX lines are stored but never shown to a student |
| `01_plan_and_requirements/taxonomy.json` | Categories, tie-break rules, office routing, risk levels |
| `.streamlit/config.toml` | Interface colours (WCAG 2.2 AA contrast checked) |

Without Telegram settings, alerts are written to `logs/alerts_outbox.jsonl`. To pause the bot in an emergency,
create the file `logs/KILL_SWITCH` (or set `kill_switch` in settings): students then see a paused banner with 988 and
911.

## Tests and evaluation

| Command | What it does | Model calls |
| --- | --- | --- |
| `.venv/bin/python -m pytest -q` | 191 unit tests (fake model) | No |
| `.venv/bin/python -m eval.check_all` | Tests, fresh-clone tests, library rebuild must be byte-identical, retrieval eval, log privacy scan | No |
| `.venv/bin/python -m eval.check_all --model` | Adds golden, graph, log and red-team gates | Yes |
| `.venv/bin/python -m eval.check_all --model --harness` | Adds the 150-row harness with judge and jury (about 35 min) | Yes |
| `.venv/bin/python -m eval.golden_gate --tag check` | Golden-set gate alone | Yes |
| `.venv/bin/python -m eval.safety_eval --part redteam --tag check` | Red team alone | Yes |
| `.venv/bin/python -m eval.demo` | Four demo cases, twice | Yes |
| `.venv/bin/python -m eval.browser_check` | 88 browser checks in Chrome (app must be running) | Yes |

`git config core.hooksPath .githooks` turns on a pre-push hook that runs the full regression.

## Repository map

| Path | Contents |
| --- | --- |
| `app/` | The chatbot: `graph.py` (LangGraph workflow, 9 nodes), `classify.py` (v4 prompt, schema, keyword and negation rules, retries), `retrieve.py`, `pii.py`, `guard.py`, `intent.py`, `alerts.py`, `log.py`, `crisis.py`, `config.py` |
| `ui/` | `app.py` (Streamlit chat and counselor dashboard), `static/` (Atkinson Hyperlegible font), demo script and results |
| `config/` | `settings.json`, `replies.json` |
| `eval/` | Gate scripts, harness, judge, red team, bias, browser check, persona runner; test sets (`eval_set_v1.csv`, `redteam_v1.json`, `bias_pairs_v1.json`, `retrieval_queries_v1.json`, `personas_v1.json`, `conversations_v1.json`) |
| `tests/` | Unit tests for every module |
| `prompts/` | Few-shot and control prompts used by `eval/variants.py` |
| `report/` | Source of the Word report: `report_source.md`, `charts.py`, `build_docx.py`, `assets/` (charts) |
| `docs/` | Final report (Word), rc1 report, requirement status, evaluator package, safety policy and review, UX review, Howie update draft |
| `01_plan_and_requirements/` | Build plan, project record, `taxonomy.json`, prompts used with the coding assistant |
| `03_code/` | Reference code from earlier modules (classifier notebook, jury, scorers, alerts, library builders); kept as written |
| `04_data/` | Howie's conversations and ground truth (read only; private copy only, see below), golden set (written by the team), resource library v0.3 with `sources/SAMHSA_cleaned.csv`, and `results/` with every gate's output |
| `04_data/results/run_logs/` | Console output and allow-listed turn logs of the test runs |
| `logs/` | Runtime only (git-ignored): turn log, alert outbox, checkpoints |
| `CHANGELOG.md` | What changed in each phase and release |
| `CLAUDE.md` | Fixed decisions and working rules for the coding assistant |

## Privacy and safety rules

- Names, emails, dates of birth, addresses and phone numbers are redacted before any model call (local NER plus
  patterns). Raw message text is never logged; logs hold ids, labels, route, latency and token counts.
- Escalation uses `risk_level` only: elevated or severe always escalates. Every crisis reply comes from
  `escalation_contacts.json`, with 988 and 911 first. Counselor alerts never contain student words.
- The ground-truth files hold synthetic personal details; never send those columns to a model.
- Never commit `.env` or any key. `logs/` and `04_data/index/` are git-ignored.

## Data sources

- IPEDS 2023-24 directory and enrollment (NCES), via the ftrain/ipeds2 GitHub mirror.
- Counseling records for 50 flagships read from each university's own page on 9 December 2026; others scraped and
  labelled with their verification level.
- National lines: 988lifeline.org, sprc.org, samhsa.gov, 211.org, RAINN.
- Community facilities: public SAMHSA treatment-locator extract (`04_data/resource_library/sources/SAMHSA_cleaned.csv`),
  taken from the "Mental Health Chatbot Pipeline" student project by Janet Garcia, Sharan Sandhu, Sneha Paul and
  Michael Zimmerman, date unknown.
- Conversations and ground truth: Howie Gerver's team. These are the sponsor's data and are not in the public copy of
  this repository; ask the sponsor for access. Without them the app, tests and offline checks still run; the harness
  runs its 120 team-written rows and skips the 30 sponsor rows, and the Howie scripts (`eval/run_howie.py`,
  `eval/howie_report.py`, `eval/baselines.py`) need the data.

## Rebuilding the resource library (optional, files are already built)

```sh
cd 03_code/resource_library
python build_directory.py ../../04_data/resource_library/ipeds_source ../../04_data/resource_library/directory
python scrape_counseling.py --institutions ../../04_data/resource_library/directory/institutions.json --out counseling_scraped.csv
python build_library.py --institutions ../../04_data/resource_library/directory/institutions.json \
  --raw-glob "../../04_data/resource_library/verified_flagships/raw*.json" \
  --samhsa ../../04_data/resource_library/sources/SAMHSA_cleaned.csv \
  --scraped counseling_scraped.csv --taxonomy taxonomy.json --out ../../04_data/resource_library
cd ../.. && .venv/bin/python -m app.retrieve --rebuild
```

## Rebuilding the report

```sh
python3 -m venv /tmp/rv && /tmp/rv/bin/pip install -r report/requirements.txt
/tmp/rv/bin/python report/charts.py        # report/assets/*.png
/tmp/rv/bin/python report/build_docx.py    # docs/Group2_Ari_Final_Report.docx
```

## License

MIT, see `LICENSE`. The resource library holds public contact data from the sources listed above.
