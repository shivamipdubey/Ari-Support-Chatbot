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
