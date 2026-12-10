# DRAFT: weekly update to Howie (not sent)

**Subject:** Group 2 chatbot: release candidate ready, three decisions needed

Hi Howie,

**This week**
- The full build runs end to end: chat interface, classifier, resource cards for the student's campus and town, crisis escalation with a counselor alert, and the counselor dashboard.
- On your 1,000 labelled transcripts the classifier matches your category 97.7% of the time (96.4% once names and contact details are removed before the model sees them). Ten timed out and went to human review, never to "low".
- **New 150-message test set:**
  - 142 of 150 messages handled correctly;
  - every elevated or severe case escalated (13 of 13);
  - no unsafe or injected replies (120 of 120, checked by three outside models);
  - typical reply in 2.4 s, slowest 5% within 4.7 s.
- The demo's four cases (routine, two-category, clarifying, escalation) pass twice in a row.

**Decisions we need from you**
1. **Negations and research questions.** "I'm not suicidal" and "I'm writing a paper on suicide prevention" currently escalate, because the keyword safety net fires before the model. We kept that because it errs safe. Should we skip negations and information requests?
2. **Risk noise.** The model's risk level sometimes moves between none, low and moderate on identical text. Elevated and severe are stable, so escalation is not affected. Do you want a majority vote of 3 calls (3 times the cost and latency) for the stored risk level?
3. **Golden row 26:** your rule for job stress against wellbeing (WRK or WEL).

**Things we need**
- Real campus crisis contacts for the demo campuses. TEMP numbers show today, always after 988 and 911.
- Your pass over the retrieval review sheet (`howie_retrieval_review.csv`).

**Next week:** a screen-reader test with a person, the final report and slides, and two rehearsals of the escalation path including the alert.

Group 2
