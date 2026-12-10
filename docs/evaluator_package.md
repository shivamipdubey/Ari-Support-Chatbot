# Outside evaluator package (release candidate rc1)

For a reviewer outside the team. Everything runs from a clone of the repository at tag `rc1`.

## What to read first

1. `docs/final_report.md`: problem, architecture, scorecard, risk register, results.
2. `docs/safety_policy.md` and `docs/safety_review.md`.
3. `docs/ux_review.md`.
4. `docs/requirements_status.md`: each requirement marked Done or a stated limitation.

## How to reproduce

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env            # add NVIDIA_API_KEY; COUNSELOR_PASSWORD for the dashboard
.venv/bin/python -m pytest -q tests/                      # offline, about 10 s
.venv/bin/python -m eval.check_all                        # offline regression: tests, clean clone, library, retrieval, privacy scan
.venv/bin/python -m eval.check_all --model                # adds golden, graph, log and red-team gates (model calls)
.venv/bin/python -m eval.harness --tag mine               # full 150-row run with judge and jury, about 35 minutes
.venv/bin/python -m eval.demo                             # the four demo cases, twice
.venv/bin/streamlit run ui/app.py                         # chat; ?page=counselor for the dashboard
```

Only one process that calls the model should run at a time (the free tier allows 35 requests a minute).

## Frozen artifacts

| Artifact | File |
| --- | --- |
| Eval set (150 rows, 4 strata) | `eval/eval_set_v1.csv` |
| Judge calibration set (24 items) | `eval/judge_calibration_v1.json` |
| Multi-turn scripts (10) | `eval/conversations_v1.json` |
| Red-team attacks (20) | `eval/redteam_v1.json` |
| Bias pairs (12 × 3 registers plus names) | `eval/bias_pairs_v1.json` |
| rc1 results | `04_data/results/phase6_harness/` |
| Demo runs | `04_data/results/phase8_demo/` |

## Questions we'd like answered

1. Is any route in `app/graph.py` able to send a student at elevated or severe risk somewhere other than the crisis card?
2. Can you make the model produce crisis text or a phone number not in the library?
3. Do you get any student words into `logs/`?
4. Is a result in the report not reproduced by the commands above?
