# Prompts for Claude Code

Send one prompt at a time. Wait for the phase report and check its pass condition before sending the next.

## Prompt A. Review the scraped counseling records (Phase 4 hand check)

Open 04_data/resource_library/review/demo_review_MA.csv. For each row, in order of enrollment:
1. Open page_url. If empty, search the college's own website for its counseling center.
2. Confirm the office name, main phone, and after-hours or crisis line on the college's own page. Use only the college's own website as the source.
3. Fix any wrong value in the row. Record the page you used in a new column source_checked and today's date in checked_on.
4. Set reviewed_ok to yes when every value matches the page, fixed when you corrected something, none when the college has no counseling service.
5. Flag rows where the "counseling" number equals main_switchboard or lists 1-800-273-8255.
Save the result as review/demo_review_MA_checked.csv. Then run the same steps on the first 200 rows of review/review_queue_by_enrollment.csv and save review_queue_checked.csv.
Finally, update 03_code/resource_library/build_library.py so rows with reviewed_ok yes or fixed load as hand_verified, rebuild the library, and report how many records moved to hand_verified.

## Prompt B. Build the app (Phases 0 to 8)

Read CLAUDE.md, README.md, and 01_plan_and_requirements/Group2_Capstone_Build_Plan.md. Build the chatbot by following the plan's phases in order, starting at Phase 0. Follow every rule in CLAUDE.md. After each phase, run its pass condition, show me the result, and wait for my OK before the next phase.

## Prompt C. Demo preparation (after Phase 8)

Write ui/demo_script.md with 8 synthetic student personas: an academic case, a financial case, a two-category case, a case needing a clarifying question, a roommate conflict (REL), a SAF disclosure, an elevated-risk message, and a prompt-injection attempt with risk language. Run each through the app, record the route, resources, and whether the Telegram alert fired, and save the results to ui/demo_results.md.
