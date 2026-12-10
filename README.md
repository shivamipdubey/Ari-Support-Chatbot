# Group 2 Capstone Project: Student Support Chatbot

AAI 6660 Chatbot Architecture, Northeastern University, Fall 2026. Corporate partner: Howie Gerver. Professor: Fred Bernardin.
Package built December 9, 2026.

Group 2 builds the whole chatbot end to end. The bot reads a student's message, classifies the need into one of 12 categories plus UNCLEAR, scores risk on five levels, asks a clarifying question when needed, retrieves campus resources, and sends elevated or severe cases to a fixed crisis reply and a human counselor alert.

Start with `01_plan_and_requirements/Group2_Capstone_Build_Plan.md`. It holds every decision, the requirement gap list, the nine build phases with pass conditions, the Module 14 UX and accessibility checklists, the release checklist, and the open inputs.

## Folder map

| Folder | Contents |
| --- | --- |
| 01_plan_and_requirements | Build plan (md and docx), project record, taxonomy.json, 13 course slide decks, 95 Canvas pages, meeting transcripts, team proposals |
| 02_course_deliverables | Micro-assessments for Modules 8 to 13, midterm, Lab 1, Lab 3, Lab 4 notebooks, Colab PDF exports |
| 03_code | Classifier notebook, jury classifier, scorers, Telegram alert, resource library builders and scraper, Lab 4 eval harness |
| 04_data | 1,000 conversations, Howie's ground truth, golden set, resource library v0.2, IPEDS source files, calibration datasets |
| 05_reference | Prior-class repo (medical-chatbot-main.zip), Lab 3 instructor materials |

## Key files

| File | What it is |
| --- | --- |
| 01_plan_and_requirements/taxonomy.json | Single source for categories, tie-break rules, office routing, five risk levels and the Minor, Moderate, Severe mapping |
| 03_code/classifier/Group2_Diagnosis_Classifier.ipynb | v3 classifier on NVIDIA Nemotron: schema validation, one retry, keyword cross-check, escalation rule, scoring against ground truth. Tested with a mocked model |
| 03_code/classifier/build_nb.py | Regenerates the notebook |
| 03_code/classifier/classifier.html | Original browser test harness and 50-row golden set (nine categories) |
| 03_code/jury/nvidia_jury.py | Finds working free NVIDIA models, picks up to 5 from different families, runs all of them, takes a confidence-weighted vote, flags rows for review. 5 tests pass |
| 03_code/scoring/scorer_v2.py | Fixed scorer: joins on student_id plus time, real confusion matrix, severity and Severe recall |
| 03_code/scoring/scorer_original.py | Howie's scorer.py as received |
| 03_code/alerts/alerts.py | Telegram counselor alert, no student text in the message. 6 tests pass |
| 03_code/resource_library/build_directory.py | Builds the 1,941-institution directory from IPEDS |
| 03_code/resource_library/build_library.py | Merges directory, verified counseling records, scraped records, SAMHSA facilities, national lines |
| 03_code/resource_library/scrape_counseling.py | Finds counseling pages and phones for every institution. Run on a machine with open internet |
| 04_data/ground_truth/ground_truth_events.csv | Howie's labels: 3,894 contacts, category and severity, covers all 1,000 conversations |
| 04_data/resource_library/resources.json | Library v0.3: 1,941 institutions, 681 cities, all 50 states, counseling records for 1,065 |
| 04_data/resource_library/resource_cards.jsonl | 10,354 text cards with metadata for the retrieval index |
| 04_data/resource_library/escalation_contacts.json | Crisis and safety templates, TEMP 555-01XX campus contacts |

## Run order

```
pip install openai pydantic pandas requests beautifulsoup4 pytest
export NVIDIA_API_KEY=nvapi-...

# 1. Tests
pytest 03_code/jury 03_code/alerts

# 2. Rebuild the library (optional, files are already built)
cd 03_code/resource_library
python build_directory.py ../../04_data/resource_library/ipeds_source ../../04_data/resource_library/directory
python scrape_counseling.py --institutions ../../04_data/resource_library/directory/institutions.json --out counseling_scraped.csv
python build_library.py --institutions ../../04_data/resource_library/directory/institutions.json \
  --raw-glob "../../04_data/resource_library/verified_flagships/raw*.json" \
  --samhsa <unzipped medical-chatbot-main>/pipeline1/datasets/SAMHSA_cleaned.csv \
  --scraped counseling_scraped.csv --taxonomy taxonomy.json --out ../../04_data/resource_library

# 3. Classify and score
python 03_code/jury/nvidia_jury.py --conversations 04_data/conversations/student_conversations.json --out jury_answers.csv --k 5 --selected selected_models.json
python 03_code/scoring/scorer_v2.py --truth 04_data/ground_truth/ground_truth_events.csv --answers jury_answers.csv --out report.json
```

## Privacy rules for this package

- The ground truth files hold synthetic names, emails, dates of birth, and addresses. Never send those columns to a model. Use them as PII redaction test cases.
- Never commit API keys. Keep them in `.env`, listed in `.gitignore`.
- The class demo is live. Follow the Live demo privacy checklist in the build plan.

## Data sources

- IPEDS 2023-24 directory and enrollment (NCES), via the ftrain/ipeds2 GitHub mirror.
- Counseling records for 50 flagships: each university's own page, fetched December 9, 2026. Source URL on every record.
- National lines: 988lifeline.org, sprc.org, samhsa.gov, 211.org, RAINN listing on bewellbruin.ucla.edu.
- Community facilities: SAMHSA extract in the prior-class repo, date unknown.
- Conversations and ground truth: Howie Gerver's team.
