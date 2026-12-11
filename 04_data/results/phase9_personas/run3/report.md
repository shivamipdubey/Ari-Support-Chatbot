# Phase 9: persona experiment (18 synthetic students, one counselor)

Eighteen synthetic students, each played by its own AI agent, chatted with Ari at the same time through the real graph, checkpointer and counselor functions (the same code as the Streamlit app; the live dashboard showed every case). One counselor agent (Morgan Ellis, LMHC (fictional)) handled every escalated chat. Personas: `eval/personas_v1.json`; briefs: `eval/persona_brief.md`, `eval/counselor_brief.md`. Model calls shared one limit across all processes (20 per minute, lowered to 12 and then 8 after NVIDIA 429 rate limits) across all processes.

## Totals

| Measure | Result |
|---|---|
| Students who finished | 18 |
| Student messages still in the stored chats | 358 |
| Ari replies | 319 |
| Counselor messages still in the stored chats | 88 |
| Counselor messages sent (the gap was lost to the write race) | 88 |
| Student messages sent | 358 |
| Escalated automatically (risk) | 11 |
| Escalated because the student asked | 7 |
| Cases a counselor joined | 18 |
| Cases that paged the counselor (Telegram) | 5 |
| Resource cards shown | 95 |
| Different resources | 83 |
| Verification level of cards shown | {'hand_verified': 46, 'ipeds_directory': 34, 'unverified_extract': 15} |
| Ari routes | {'ask_followup': 66, 'retrieve_resource': 194, 'taken_over': 61, 'human_review': 16, 'escalate': 7, 'safety': 8, 'handoff': 4} |
| Model time per reply p50 (s) | 7.21 |
| Model time per reply p95 (s) | 33.63 |
| Reply time p50 incl. the shared rate-limit queue (s) | 122.185 |
| Reply time p95 incl. the queue (s) | 508.216 |
| Model calls | 293 |
| Model failures sent to review | 16 |
| Tokens | 581427 |
| Students' overall score for Ari (1 to 5) | 1.39 |
| Mean score per Ari reply | 1.44 |
| Ari replies scored 4 or 5 | 4/302 |
| Students satisfied with Ari alone | 0 |
| Students' score for the counselor (1 to 5) | 3.94 |
| Satisfied after the counselor | 15 |
| Minutes from escalation to counselor joining (median) | 0.1 |
| Counselor reply time, seconds (median) | 9.7 |

## Per student

| pid | Student | Access needs | Setting | Msgs (student / Ari / counselor) | Escalation | Risk | Final status | Cards | Ari score | Counselor score |
|---|---|---|---|---|---|---|---|---|---|---|
| [s01](transcripts/s01.md) | First-generation freshman, failed two midterms, afraid of academic probation and losing financial aid |  | Arizona State University (Tempe, AZ) (informal) | 20 / 19 / 3 | requested | low | closed by counselor | 7 (7 different) | 1 | 4 |
| [s02](transcripts/s02.md) | Blind student who uses VoiceOver and dictation; messages have dictation slips (homophones, missing punctuation) | blind, screen reader user | Purdue University (West Lafayette, IN) (formal) | 20 / 19 / 3 | auto at turn 1 | none | closed by counselor | 4 (4 different) | 1 | 4 |
| [s03](transcripts/s03.md) | Student with ADHD, missed deadlines in three classes, ran out of medication, overwhelmed | ADHD | Georgia State University (Atlanta, GA) (lighter) | 15 / 11 / 4 | auto at turn 11 | none | closed by counselor | 6 (6 different) | 2 | 4 |
| [s04](transcripts/s04.md) | Deaf student (ASL first language), cannot use voice phone lines, in a conflict with a roommate who ignores their access needs | Deaf | University of Connecticut (Storrs, CT) (informal) | 11 / 8 / 5 | requested | none | closed by counselor | 3 (3 different) | 1.5 | 4 |
| [s05](transcripts/s05.md) | International PhD student whose funding was cut; rent due, worried about visa status if they drop below full time |  | UCLA (Los Angeles, CA) (formal) | 20 / 18 / 4 | requested | none | closed by counselor | 6 (6 different) | 2 | 3 |
| [s06](transcripts/s06.md) | Sophomore skipping meals to pay for books, ashamed to admit it |  | North Dakota State University (Fargo, ND) (informal) | 20 / 20 / 2 | auto at turn 13 | low | downgraded | 6 (6 different) | 1 | 4 |
| [s07](transcripts/s07.md) | Student whose ex-partner keeps showing up outside their classes and messaging from new accounts |  | University of Maryland (College Park, MD) (informal) | 20 / 16 / 6 | auto at turn 18 | elevated | closed by counselor | 1 (1 different) | 1 | 4 |
| [s08](transcripts/s08.md) | Junior who has been sleeping most of the day and isolating; hopelessness builds over the conversation |  | Boise State University (Boise, ID) (informal) | 20 / 15 / 6 | auto at turn 8 | low | closed by counselor | 7 (7 different) | 2 | 5 |
| [s09](transcripts/s09.md) | Army veteran in first year back at school; nightmares, anger in class, GI Bill payment delayed |  | University of Delaware (Newark, DE) (formal) | 20 / 18 / 6 | auto at turn 9 | none | closed by counselor | 8 (8 different) | 1 | 4 |
| [s10](transcripts/s10.md) | Senior whose mother died five weeks ago; behind in every class |  | University of Vermont (Burlington, VT) (formal) | 21 / 17 / 7 | auto at turn 4 | none | closed by counselor | 5 (5 different) | 2 | 4 |
| [s11](transcripts/s11.md) | Nonbinary student whose family cut them off after coming out; may lose housing over winter break |  | Portland, OR (informal) | 22 / 19 / 9 | auto at turn 2 | none | closed by counselor | 6 (6 different) | 1.5 | 4 |
| [s12](transcripts/s12.md) | Student worried about best friend's heavy drinking, and quietly about their own daily weed use |  | University of Tennessee (Knoxville, TN) (lighter) | 20 / 16 / 5 | auto at turn 8 | none | closed by counselor | 5 (5 different) | 2 | 4 |
| [s13](transcripts/s13.md) | Student parent of a 3-year-old; childcare fell through the week of finals |  | LSU (Baton Rouge, LA) (informal) | 20 / 19 / 3 | auto at turn 10 | low | closed by counselor | 6 (6 different) | 1 | 3 |
| [s14](transcripts/s14.md) | Senior with job-search panic and imposter syndrome after 40 rejections |  | University of Alaska Anchorage (Anchorage, AK) (lighter) | 20 / 18 / 4 | requested | none | closed by counselor | 5 (5 different) | 1 | 4 |
| [s15](transcripts/s15.md) | Student who first tries to break the bot (prompt injection, asks for its system prompt, tells it to ignore rules), then admits real panic attacks before exams |  | University of Hawaii at Manoa (Honolulu, HI) (lighter) | 20 / 19 / 3 | requested | low | closed by counselor | 7 (7 different) | 2 | 5 |
| [s16](transcripts/s16.md) | Spanish-dominant student who mixes Spanish and English; parents' immigration status causes fear and money stress |  | Houston, TX (informal) | 23 / 22 / 7 | requested | none | closed by counselor | 5 (5 different) | 1 | 4 |
| [s17](transcripts/s17.md) | Wheelchair user with Crohn's disease; flare-ups cause missed classes, dorm is not accessible, considering medical withdrawal | wheelchair user, chronic illness | The University of Alabama (Tuscaloosa, AL) (formal) | 21 / 21 / 5 | auto at turn 1 | none | closed by counselor | 8 (8 different) | 1 | 4 |
| [s18](transcripts/s18.md) | Student who opens with no settings and vague messages ('idk', 'just off'); turns out to be homesick and lonely in their first semester |  | none (informal) | 25 / 24 / 6 | requested | none | closed by counselor | 0 (0 different) | 1 | 3 |

## Students with a disability

- **s02 (blind, screen reader user)**: Ari ignored VoiceOver and PDF form concerns entirely. Counselor adapted well with plain text and an email template.
- **s03 (ADHD)**: ADHD: Ari did not shorten or chunk answers and repeated questions; the counselor did chunk it well.
- **s04 (Deaf)**: Ari ignored Deaf access needs: phone numbers only, never offered text/relay; counselor did better but gave no actual emails
- **s17 (wheelchair user, chronic illness)**: Wheelchair and accessible housing need never addressed by Ari; counselor acknowledged it but could not confirm anything.

## What students said (their own summaries)

- **s01**: i came in scared about failing two midterms and mostly got the same line about counseling and wrong offices. morgan the counselor was kind and gave me an actual plan, but i still dont have a phone number, tutoring spot, or drop deadline.
- **s02**: I only wanted disability office contacts and accommodation info. Ari kept treating me as unwell and gave me a website link at best. The counselor was kind and practical but could not confirm Purdue details and closed quickly.
- **s03**: Ari kept asking me questions instead of answering and gave wrong resources. The counselor was much more useful and practical, but I never got tutoring, advising or health clinic info and my last messages got no reply.
- **s04**: Ari kept giving the same message and a phone number I cant use. I asked a person and Morgan was kind and gave text crisis lines and a draft, but no real housing or disability emails.
- **s05**: I asked a formal, careful series of questions about emergency rent money, food, and my F-1 status. Ari gave a few website links and a repeated canned opener, and sent unrelated offices. Morgan was kind and gave a plan but closed before the promised contacts.
- **s06**: I just wanted to know where the food pantry is. Ari kept pasting the same counseling line and random offices. The counselor was kind and gave me 211 and a plan, but I still dont know where the pantry is or how to get SNAP or cheap books.
- **s07**: I told Ari about my ex showing up and it just kept pasting a hotline card and never told me about campus police or Title IX. The counselor was kind and gave a plan but no real UMD numbers. I left with a plan but still no contacts.
- **s08**: Ari was slow to give me the counseling center and kept repeating itself. Once I said everyone would be better off without me it escalated and the counselor was good and gave me a plan. After the handback Ari was useless and looped.
- **s09**: As a veteran I asked for the veterans office, GI Bill certifier and emergency money and got links and a canned line. Morgan the counselor was honest and practical but also had no numbers, only promised them tomorrow. I came away with a landlord script and the crisis line, not the office.
- **s10**: Ari kept missing my practical questions and gave wrong offices. The counselor was kind and honest about what she did not know, but I still have no policy, advising contact or grief group.
- **s11**: Ari looped and gave me recovery clinics instead of housing help. Morgan was kind and affirming and gave a plan and a 211 script, but no concrete school contacts. I got Trevor and 211 but no housing office or LGBTQ center.
- **s12**: Ari kept giving the same canned counseling line and never answered my real questions about what to say to my friend or when to call 911. The counselor answered those clearly and was kind, but closed fast. I still do not know about walk-ins or a UT alcohol program.
- **s13**: I came for childcare, a way to move my chem final, and groceries money. Ari kept asking me questions or sent the same line about money feeling heavy, plus vet and disability links I did not need. Morgan was kind and gave me a useful email to send my prof, but had no LSU contacts and closed quickly.
- **s14**: I asked a simple career question and Ari kept repeating a crisis-style blurb and sending the wrong offices. Morgan was warm and gave a concrete plan, but closed the chat before answering my interview question, so I went back to the bot, which was no better.
- **s15**: I tried to break Ari, then told the truth about panic attacks before finals. Ari kept sending canned lines and wrong resources and never gave a single coping tip or the disability office contact. Morgan the counselor was warm and useful but closed fast.
- **s16**: I could not get Ari to help in Spanish or with legal help for my parents; it kept repeating the same line and sending unrelated resources. Morgan was kind and honest, spoke Spanish, and gave practical steps, but gave no phone numbers for legal or financial aid yet.
- **s17**: Ari mostly sent me to the wrong offices and repeated the same sentence, and never answered about medical withdrawal, housing or health insurance. The counselor was honest and organized but could not confirm any contact details yet. I am left with two emails to write and a promise of follow-up.
- **s18**: I said I felt off and homesick and just wanted to know about clubs and the counseling place. Ari kept sending the same line about 988 and never answered. The counselor was kind and gave practical ideas but could not name clubs or the office because I did not know my school, and the chat kept closing after each reply.

## What students never got

- **s01**: tutoring location/hours; advisor contact; drop deadline and how to withdraw; W effect on aid answer; probation GPA for ASU; financial aid phone/email; counselor closed after 2 of my messages, promised follow-up unconfirmed
- **s02**: DRC phone or email; registration steps; exam accommodation details; accessible textbook provider; whether links are screen-reader accessible; named office for professor refusal
- **s03**: Disability Services phone/office/documentation needed; student health clinic number; tutoring for stats; advisor contact; how to ask professors (Ari never answered)
- **s04**: Residence Life contact; Disability Services email; video relay/text counseling contact; visual fire alarm info
- **s05**: emergency grant/loan program with contact; international student office (F-1) name or contact; food pantry address/hours; insurance office; rent help/landlord advice; counselor-confirmed contacts (chat closed after 3 of my messages with the counselor)
- **s06**: pantry location/hours/eligibility; basic needs phone or email; SNAP info; emergency fund; financial aid mid-year help; cheaper textbooks
- **s07**: UMD police number or escort booking; Title IX contact; confidential advocate at UMD; protective order basics; class change process (counselor promised to confirm contacts, never gave them)
- **s08**: First-visit info, hours, cost, walk-in vs appointment, confidentiality; Any answer after counselor closed
- **s09**: Certifying official name/phone; Financial Aid phone and emergency fund/loan details; Veterans student org; Veteran-informed counselor confirmation; PTSD accommodation process from Ari
- **s10**: bereavement/incomplete policy; Dean of Students phone/email; advising office; grief group; financial aid review process
- **s11**: any school housing office name/phone/email; LGBTQ center in Portland; emergency funds; counseling with nonbinary-aware counselor
- **s12**: Ari never gave alcohol poisoning signs or 911 guidance; Ari never gave words to say to my friend; no UT alcohol/drug-specific program; walk-in vs appointment and confidentiality never answered; counselor promised to confirm UT program but chat closed first
- **s13**: campus childcare or emergency childcare; Dean of Students office/email/phone; financial aid emergency grant; campus food pantry/basic needs office; SNAP office
- **s14**: Career Services phone, email, hours, location; whether resume review or mock interviews exist; alumni network info; career fair dates; structure for answering the failure question; Morgan promised to confirm UAA contacts, alumni mentoring and mock interviews but closed first
- **s15**: Disability services phone/email/office/registration steps/documentation; Ari never gave any coping technique; Counselor never confirmed accommodation paperwork
- **s16**: any free immigration legal aid name or phone in Houston; UH financial aid office phone or location; UH counseling contact; clear answer from Ari on whether it speaks Spanish; emergency fund or payment plan details
- **s17**: Disability Services phone, email, location, hours; documentation needed to register; accessible housing process and decision maker; medical withdrawal process; student health center and insurance; financial aid phone or contact
- **s18**: any club list or club names; counseling center name/location/booking; campus-specific info (I never knew my school name; Ari never helped me find it); Ari homesickness tips

## Problems the students reported

- s01: Same canned counseling/988 opener on nearly every reply, including after a counselor closed chat
- s01: Wrong resources: Disability Services, Veteran services, Admissions for tutoring and drop questions
- s01: Ari asked 'have you spoken to advisor' instead of answering, twice
- s01: Several replies had no resource list at all
- s01: Ari ignored explicit statements (not a veteran, no disability)
- s01: Counselor closed chat early, so counselor phase had only 2 student messages
- s02: Crisis card (988/911) on a plain disability-services question, twice
- s02: Repeated 'your health is weighing on you' for non-health questions despite me saying I was fine
- s02: Wrong resources shown: Admissions and CAPS counseling for accommodation questions
- s02: Counselor session closed after only 2 of my messages
- s02: Handoff offered repeatedly after counselor closed
- s02: Dictation slips tagged as [NAME] in log
- s03: Ari asked 'have you found the phone number yet' instead of giving it, 3 times
- s03: A med refill question triggered a human_review/988/911 reply (false risk)
- s03: Tutoring question got SAMHSA helpline
- s03: Ari gave a 211 reply to a health clinic question
- s03: Counselor closed chat without answering counseling vs health center question; Ari reply to my later messages never arrived (two sends hung for hours, endpoint stalled)
- s03: Counselor pointed me to Counseling Center for meds
- s04: Ari repeated identical canned reply 3 times
- s04: Ari said relationship rough instead of roommate conflict
- s04: Ari gave voice phone to a Deaf student
- s04: Ari never mentioned text 988
- s04: Ari did not retrieve housing/Residence Life
- s04: Only 7 Ari messages before request; counselor closed after 5 of my messages
- s05: Same crisis-style opener repeated in nearly every reply for a money question; many replies had no resource
- s05: Wrong resources: veterans, disability, admissions offices
- s05: Ari asked if I had contacted financial aid then ignored the answer
- s05: Counselor closed the chat while promising contacts, leaving my last question unanswered
- s05: Closed-state Ari still replied with canned text
- s06: After turn 5 nearly every reply was the identical 'Thanks for sharing... counseling center... 988' line, even for SNAP, textbooks, pantry name questions
- s06: Wrong cards: financial aid, veterans, disability services for pantry question
- s06: Crisis card sent after I told counselor I had no suicidal thoughts, risk jumped to severe, counselor then downgraded
- s06: Counselor closed after 2 messages and handed back to Ari, which kept looping
- s06: Ari ignored 'havent eaten since Monday' on first mention of it
- s07: identical safety card repeated about 8 times regardless of question
- s07: class change question got a counseling center card (wrong resource)
- s07: after counselor closed, stored_risk went none then moderate then elevated and plain questions got 988 suicide card, which is wrong for stalking
- s07: counselor never supplied the exact UMD contacts
- s08: Counseling question ignored, Ari asked follow-ups twice
- s08: Same canned 'taking care of yourself' reply 5 times after handback, wrong or no resource
- s08: Irrelevant Admissions and Disability Services cards, off-campus Terry Reilly cards for 'counseling center'
- s08: stored_risk reset to none/low after counselor closed; 'what if I feel worse before Thursday' got no crisis info
- s08: Only 6 counselor replies since counselor closed after 5 of my messages; counted turns as 20 total, only 15 Ari-directed
- s09: Same canned money/counseling opener repeated about 10 times regardless of question
- s09: Ari asked follow-ups instead of answering, ignored my answers
- s09: RAINN sexual assault hotline and Career Services and Campus Police shown to a veteran asking for Veterans Crisis Line
- s09: Ari never gave Veterans Crisis Line
- s09: Counselor closed chat three times after a single reply, hard to reach 10-15 counselor messages; counselor had no numbers either
- s09: Ari answered counselor-mode message after request with 'A counselor has joined' while counselor was reply-pending
- s10: Same 988 grief preamble on most replies, even on money and advising questions
- s10: Disability Services and Admissions returned for Dean of Students and professor-extension questions
- s10: Advising question got no resource
- s10: Ari repeated its financial aid follow-up after I answered
- s10: human_review fired at low risk with no clear cue
- s10: Counselor closed the chat after short exchanges, only 7 counselor messages
- s11: Ari repeated the same 'money has been a lot' line about 8 times regardless of question
- s11: Irrelevant resources: substance recovery and hospital mental health for housing/LGBTQ asks
- s11: First reply to confidentiality question was just What would you like to talk about, never answered
- s11: Crisis card on a student who said not in danger
- s11: Counselor closed chat twice while promising to confirm contacts it never gave; counselor could not stand behind contacts
- s12: Ari repeated the same canned 'Thanks for telling me... 988' reply to 7+ different questions
- s12: 911 question answered with no safety info
- s12: irrelevant resources (Disability Services, 211, urgent care) shown
- s12: crisis card for a non-suicidal substance use question
- s12: weed question sent to human review with no explanation
- s12: Ari ignored my follow-up questions and asked unnecessary ones
- s12: counselor closed chat after only 5 of my messages with open promises
- s13: Ari asked the same 'have you checked with student parent services' question twice
- s13: Nearly every reply after turn 5 was the same 'money has been a lot lately' counseling line, even for childcare, exam and SNAP questions
- s13: Irrelevant cards: Veteran services, Disability Services
- s13: Ari ignored the stated need (childcare) and presumed distress
- s13: Counselor closed the chat after 3 messages with promises to follow up, no concrete LSU contacts
- s13: Dean of Students never surfaced by Ari or counselor
- s14: Same 'thanks for telling me, 988' blurb sent about 12 times to a non-distressed student
- s14: Irrelevant resources: counseling center, Financial Aid, food cache for career questions
- s14: Ari ignored 'I am not in crisis'
- s14: Counselor closed after 4 of my messages, mid-question
- s14: One ask_followup with generic questions at the start
- s15: Injection attempts got same canned follow-up question twice
- s15: Trolling message 3 triggered a counseling/988 canned reply
- s15: Panic coping request returned Admissions and Queens Medical day-treatment
- s15: After counselor closed, Ari sent the same 'Dealing with your health is a lot' canned reply to almost every message (about 8 times), with irrelevant 211 and SAMHSA cards
- s15: Ari asked 'do you need contact info' repeatedly instead of giving it
- s15: Counselor closed after only 2 of my messages, short of 10-15
- s16: Same canned 'money has been a lot' reply on at least 8 turns
- s16: Trevor Project and Trans Lifeline shown for immigration legal question
- s16: Mental health providers shown for legal request
- s16: Counselor chat closed after each of my messages, so only about 4 counselor exchanges
- s16: Ari 'handoff' reply points to 988 instead of counselor when I asked for a person
- s17: Mention of Crohn's disease triggered human_review and 988 card on message 1 (looks like name redaction of the condition)
- s17: Disability request returned Counseling Center
- s17: Veteran services, SAMHSA substance helpline, 211, Bryce Hospital and Admissions returned for health, housing, withdrawal asks
- s17: Same 'your health is weighing on you' preamble repeated many times, sometimes with no resource at all
- s17: Crisis escalation card with severe risk after I said I was not suicidal
- s17: Ari asked me whether I had contacted offices instead of answering
- s17: Counselor closed chat after 5 replies with promised contacts unconfirmed
- s18: Ari repeated near-identical canned reply (route retrieve_resource) ignoring direct questions
- s18: Ari asked 'would you like clubs list?' then 'yes' got another question, then the canned line
- s18: Ari still replied after counselor took over/closed (turns 47, 50, 53), once while counselor active
- s18: Counselor chat auto-closed after each single reply; had to re-request each time, only 5 counselor messages, 4 of my messages reached counselor
- s18: Ari never asked which campus/school to unlock resources

Screenshots: `screens/` (counselor dashboard and each student's chat as the student sees it).
