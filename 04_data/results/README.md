# Results: the record of every test run

Each folder holds the saved output of one gate or experiment, written by the script named below. No file holds raw
student text: results are stored by row id, label, route, latency and token counts. The final report
(`docs/Group2_Ari_Final_Report.docx`) cites these files for every number.

| Folder | Written by | What it records | Headline |
| --- | --- | --- | --- |
| `run1_nemotron_super_vl/` | `03_code/classifier` notebook | v2 prompt on Howie's 1,000 conversations | 93.5% category accuracy |
| `run2_v4_calibrated/` | `03_code/classifier` notebook | v4 prompt, severity thresholds calibrated | 97.4% |
| `phase1_howie/` | `eval/run_howie.py` | v4 inside the app (Phase 1) | 97.7% excluding 10 timeouts |
| `phase1_baselines/` | `eval/baselines.py` | Keyword and SBERT + logistic regression baselines | 65.9% and 98.6% (CV); golden 34 and 36 of 50 |
| `phase1_variants/` | `eval/variants.py` | Few-shot, control prompt, thinking mode | No variant beat zero-shot v4 on risk |
| `phase1_golden/` | `eval/golden_gate.py` | 50-row golden gate: `gate_run1..3`, `gate_phase5_redacted`, `gate_check` (latest) | Passed in every quiet-endpoint run |
| `phase2_graph/` | `eval/graph_gate.py` | 10 multi-turn scripts and the single-turn control | 10/10, 25/25 turns |
| `phase3_retrieval/` | `eval/retrieval_eval.py` | 5 retrieval modes on 38 queries | Dense: top-1 0.939, MRR 0.970 |
| `phase4_log/` | `eval/log_gate.py` | One 6-turn session checked for complete, PII-free log rows | Pass |
| `phase5_howie_redacted/` | `eval/run_howie.py` | Howie's 1,000 with name redaction | 97.6% excluding failures |
| `phase5_safety/` | `eval/safety_eval.py` | Red team (`redteam_*`) and bias pairs (`bias_*`) | Red team 20/20 (`redteam_check.json`) |
| `phase6_harness/` | `eval/harness.py` | 150-row harness with judge and jury | 139/150 at rc1, escalation recall 13/13 |
| `phase7_browser/` | `eval/browser_check.py` | 88 browser checks, axe-core reports, accessibility screenshots | 88/88, 0 violations |
| `phase8_demo/` | `eval/demo.py` | Four demo cases, twice | 8/8 |
| `check_howie/` | `eval/run_howie.py` | Howie's 1,000 at rc3 with retries | 97.7%, 0 timeouts |
| `phase9_personas/` | `eval/persona_cli.py`, `persona_report.py`, `persona_screens.py` | 18 simulated students and 1 counselor, two runs: transcripts (redacted), metrics, 40 screenshots, comparison | Counselor 4.72/5, Ari 1.58/5 |
| `run_logs/` | Copied from `logs/` on 11 Dec 2026 | Console output of regression, harness, browser and Howie runs; allow-listed turn logs; alert outbox | Scanned: no free text, emails or phone numbers |
