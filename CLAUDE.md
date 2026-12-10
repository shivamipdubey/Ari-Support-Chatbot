# Group 2 student support chatbot: rules for Claude Code

Read README.md and 01_plan_and_requirements/Group2_Capstone_Build_Plan.md before any work.

## Fixed decisions
- Python 3.11+. LangGraph with a SQLite checkpointer. Streamlit interface. Chroma for retrieval.
- Model: nvidia/nemotron-3.5-super-vl-120b-a12b through the OpenAI client at https://integrate.api.nvidia.com/v1, key NVIDIA_API_KEY from .env. Stay under 35 requests per minute.
- Classifier: copy the v4 CLASSIFIER_SYSTEM_PROMPT, the pydantic schema, and the validate-and-retry logic from 03_code/classifier/build_nb.py into app/classify.py. Category accuracy on Howie's labels is 97.4%. Keep it.
- Categories and routing: 01_plan_and_requirements/taxonomy.json (12 categories plus UNCLEAR).
- Escalation uses risk_level only. elevated or severe always escalates. severity_score is logged, never used for routing.
- Every crisis and safety reply comes from 04_data/resource_library/escalation_contacts.json, never from the model. 988 and 911 always come first.
- Resources: 04_data/resource_library/resources.json and resource_cards.jsonl (library v0.3). Show the verification level on every resource card. Rows marked auto_scraped_needs_review show "check before you go".
- Counselor alerts: 03_code/alerts/alerts.py (Telegram). Alerts never contain student words.

## Privacy rules
- Never send name, email, date of birth, address, or phone fields to a model. Redact PII before any model call.
- Never log raw message text. Logs hold case id, labels, route, latency, token counts.
- Never commit .env or any key.

## Working rules
- Work one phase at a time. After each phase, run its pass condition and show the output, then go on without waiting for approval (changed by the user on 2026-12-10). Make any fix the tests show is needed.
- Write tests in tests/ for every module. Run pytest before reporting a phase done.
- Do not change files in 04_data/ground_truth or 04_data/conversations.
- Keep 03_code/ as the reference. New app code goes in app/, ui/, tests/.
