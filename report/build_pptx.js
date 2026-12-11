// Build docs/Group2_Ari_Presentation.pptx (25 slides, 16:9) from report/report_source.md numbers.
// Every number on a slide is copied from report/report_source.md; images come from report/assets/.
// Run (pptxgenjs installed anywhere outside the project, e.g. a scratch npm dir):
//   NODE_PATH=/path/to/node_modules node report/build_pptx.js
// Optional: APPLY_THEME=/path/to/apply_theme.js writes the palette into the theme part too.
// Crops of the persona screenshots: python report/slide_crops.py
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const A = (f) => path.join(ROOT, "report/assets", f);
const OUT = path.join(ROOT, "docs/Group2_Ari_Presentation.pptx");

// Ari's own evening palette (ink, iris, lavender mist); marigold is used only for 988, as in the app.
const INK = "1F1B3D", IRIS = "5546C9", MIST = "F1EFFB", MARIGOLD = "FFC94A", WHITE = "FFFFFF",
  MUTED = "5E5A78", ALERT = "B8432F", LINE = "D9D5F0";
const THEME = {
  name: "Ari Evening", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: INK, lt1: WHITE, dk2: "2E2A55", lt2: MIST, accent1: IRIS, accent2: MARIGOLD, accent3: ALERT,
    accent4: "8C84D9", accent5: "3A9D8F", accent6: MUTED, hlink: IRIS, folHlink: "7A6FD1" },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.title = "Ari: a student support chatbot";
pres.author = "Group 2, AAI 6660";
pres.theme = { headFontFace: "Cambria", bodyFontFace: "Calibri" };

pres.defineSlideMaster({
  title: "DARK", background: { color: INK },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.5, w: 11.7, h: 1.4,
    fontFace: "Cambria", fontSize: 44, bold: true, color: WHITE, valign: "top", align: "left", margin: 0 }, text: "" } }],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: WHITE },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9,
      fontFace: "Cambria", fontSize: 30, bold: true, color: INK, valign: "middle", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "speaker", type: "body", x: 0.6, y: 6.95, w: 7, h: 0.35,
      fontFace: "Calibri", fontSize: 12, color: MUTED, margin: 0, valign: "middle" }, text: "" } },
  ],
  slideNumber: { x: 12.2, y: 6.95, w: 0.55, h: 0.35, fontFace: "Calibri", fontSize: 12, color: MUTED, align: "right" },
});

// ---------- helpers ----------
let n = 0;
function content(section, speaker, title, notes) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  s.addText(speaker, { placeholder: "speaker" });
  s.addNotes(notes);
  n++;
  return s;
}
function img(s, file, x, y, w, h, alt) {
  s.addImage({ path: A(file), x, y, w, h, altText: alt, objectName: file });
}
// image sized to width w, keeping aspect ratio px (width/height)
function imgW(s, file, ratio, x, y, w, alt) { img(s, file, x, y, w, w / ratio, alt); return y + w / ratio; }
function card(s, x, y, w, h, fill = MIST) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.12 });
}
function stat(s, x, y, w, h, big, label, color = IRIS) {
  card(s, x, y, w, h);
  s.addText(big, { x: x + 0.2, y: y + 0.12, w: w - 0.4, h: 0.7, fontFace: "Cambria", fontSize: 30, bold: true, color, margin: 0, isTextBox: true });
  s.addText(label, { x: x + 0.2, y: y + 0.82, w: w - 0.4, h: h - 0.92, fontSize: 14, color: INK, margin: 0, valign: "top", isTextBox: true });
}
function bullets(s, items, x, y, w, h, size = 16, gap = 8) {
  // an item is "text" or ["bold lead", "rest"]
  const runs = [];
  items.forEach((t, i) => {
    const last = i === items.length - 1, para = { bullet: { indent: 18 }, paraSpaceAfter: gap };
    if (Array.isArray(t)) runs.push({ text: t[0], options: { ...para, bold: true } }, { text: " " + t[1], options: { breakLine: !last } });
    else runs.push({ text: t, options: { ...para, breakLine: !last } });
  });
  s.addText(runs, { x, y, w, h, fontSize: size, color: INK, valign: "top", margin: 0, isTextBox: true });
}
function heading(s, text, x, y, w, color = IRIS) {
  s.addText(text, { x, y, w, h: 0.4, fontSize: 18, bold: true, color, margin: 0, isTextBox: true });
}
function caption(s, text, x, y, w) {
  s.addText(text, { x, y, w, h: 0.3, fontSize: 11, italic: true, color: MUTED, margin: 0, isTextBox: true });
}
function steps(s, items, x, y, w, rowH) {
  items.forEach((t, i) => {
    const yy = y + i * rowH;
    s.addShape(pres.ShapeType.ellipse, { x, y: yy + 0.04, w: 0.42, h: 0.42, fill: { color: IRIS }, line: { color: IRIS } });
    s.addText(String(i + 1), { x, y: yy + 0.04, w: 0.42, h: 0.42, fontSize: 14, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(t, { x: x + 0.6, y: yy, w: w - 0.6, h: rowH - 0.05, fontSize: 15, color: INK, valign: "top", margin: 0, isTextBox: true });
  });
}

const SH = "Shivam Indraprasad Dubey", KA = "Kasin Wasuwanich", JI = "Jialin Wang", SX = "Shuaiqi Xu",
  YD = "Yuang Dai", YL = "Yun-Tang Lin", ZX = "Zhengyuan Xie";

// ---------- 1. Title ----------
pres.addSection({ title: "Opening" });
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Opening" }); n++;
  s.addText("Ari: a student support chatbot", { placeholder: "title" });
  s.addText("Sorts a student's need, shows a real campus office, and brings in a counselor when risk is high",
    { x: 0.8, y: 2.8, w: 11.5, h: 0.6, fontSize: 20, color: "CFCBEF", margin: 0, isTextBox: true });
  s.addText([
    { text: "Group 2 · AAI 6660 Chatbot Architecture · Northeastern University · Fall 2026", options: { breakLine: true } },
    { text: "Corporate partner: Howie Gerver · Professor: Fred Bernardin" },
  ], { x: 0.8, y: 3.7, w: 11.5, h: 0.8, fontSize: 16, color: WHITE, margin: 0, paraSpaceAfter: 6, isTextBox: true });
  s.addText([SH, KA, JI, SX, YD, YL, ZX].join("   ·   "),
    { x: 0.8, y: 5.4, w: 11.7, h: 0.8, fontSize: 15, color: "CFCBEF", margin: 0, valign: "top", isTextBox: true });
  s.addShape(pres.ShapeType.roundRect, { x: 0.8, y: 6.45, w: 4.6, h: 0.5, fill: { color: MARIGOLD }, line: { color: MARIGOLD }, rectRadius: 0.1 });
  s.addText("Need someone now? Call or text 988", { x: 0.8, y: 6.45, w: 4.6, h: 0.5, fontSize: 14, bold: true, color: INK, align: "center", valign: "middle", margin: 0, isTextBox: true });
  s.addNotes(`Speaker: ${SH}. Good afternoon. We are Group 2, and this is Ari, the student support chatbot we built for AAI 6660 with Howie Gerver as our corporate partner and Professor Fred Bernardin. Ari reads what a struggling student writes, works out what it is about and how risky it is, points them to a real campus office, and brings in a human counselor when risk is high. Each of the seven of us will present the part we built, three slides each.`);
}

// ---------- 2. Agenda ----------
{
  const s = content("Opening", SH, "Who covers what", `Speaker: ${SH}. Here is the order. I start with the problem, the architecture and the safety design. Kasin covers the classifier and privacy. Jialin covers the resource library. Shuaiqi covers retrieval. Yuang covers the conversation workflow and the interface. Yun-Tang covers how we evaluated it, and Zhengyuan closes with the persona experiment, our limits, related work and what comes next. Every number you will see comes from saved result files in the repository, and the full report has the source for each one.`);
  const rows = [
    [SH, "Problem and what Ari does · architecture · safety design"],
    [KA, "Classifier evolution · alternatives measured · privacy"],
    [JI, "Resource library · verification levels · crisis contacts and gaps"],
    [SX, "Retrieval design · retriever comparison · answerability"],
    [YD, "LangGraph workflow and memory · student chat · counselor dashboard"],
    [YL, "Evaluation harness · golden gate and latency · regression"],
    [ZX, "Persona experiment · run 2 vs run 3 · limits, related work, next steps"],
  ];
  rows.forEach(([who, what], i) => {
    const y = 1.45 + i * 0.75;
    card(s, 0.6, y, 12.1, 0.62);
    s.addShape(pres.ShapeType.ellipse, { x: 0.78, y: y + 0.11, w: 0.4, h: 0.4, fill: { color: IRIS }, line: { color: IRIS } });
    s.addText(String(i + 1), { x: 0.78, y: y + 0.11, w: 0.4, h: 0.4, fontSize: 13, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText(who, { x: 1.4, y, w: 3.6, h: 0.62, fontSize: 16, bold: true, color: INK, valign: "middle", margin: 0, isTextBox: true });
    s.addText(what, { x: 5.1, y, w: 7.4, h: 0.62, fontSize: 15, color: INK, valign: "middle", margin: 0, isTextBox: true });
  });
}

// ---------- 3-5. Shivam ----------
pres.addSection({ title: SH });
{
  const s = content(SH, SH, "Students need the right office, and some are at risk", `Speaker: ${SH}. Students in distress often do not know which office fits: counseling, financial aid, disability services, the dean of students or a food pantry. The Healthy Minds Study shows things improved since 2022, but 11 percent of students still seriously considered suicide. So Ari does five things: it removes personal details, sorts the need into 12 categories and 5 risk levels, asks at most a short question, shows a verified card for the student's own campus, and at elevated or severe risk shows a fixed crisis card and pages a counselor.`);
  imgW(s, "healthy_minds.png", 1600 / 600, 0.6, 1.5, 7.0, "Healthy Minds Study chart: student mental health measures, 2022 against 2024-25");
  caption(s, "Healthy Minds Study, 2022 (light) and 2024-25 (dark) [26]", 0.6, 4.2, 7.0);
  bullets(s, [
    "Counseling centers are short of staff, so the first contact is often a website search at night",
    "Ari is a navigator, not a therapist: it routes the need and the risk to people",
  ], 0.6, 4.75, 7.0, 1.9, 16);
  heading(s, "What Ari does with each message", 8.1, 1.5, 4.6);
  steps(s, [
    "Removes names, emails, phones, dates, addresses",
    "Sorts into 12 categories and 5 risk levels",
    "Asks one short question if the need is unclear",
    "Shows verified cards: campus, then city and state, then national",
    "Elevated or severe: fixed crisis card, counselor paged",
  ], 8.1, 2.05, 4.6, 0.92);
}
{
  const s = content(SH, SH, "Nine graph nodes, one model call", `Speaker: ${SH}. Every message runs through one LangGraph graph of nine nodes. Only the classify node calls the model, and the model writes only a JSON label and, sometimes, a one-line follow-up question. Every other word a student sees comes from a template or a library row. An ideation keyword in precheck skips the model and goes straight to the crisis path. A SQLite checkpointer saves the session state after every node, and since persona run 1 each write holds a per-session lock so a counselor message is never overwritten.`);
  imgW(s, "architecture.png", 1800 / 1120, 0.6, 1.45, 8.3, "LangGraph workflow: precheck, classify, escalate, ask_followup, retrieve_resource, format_response, output_filter, log, canned");
  const items = [
    ["Model writes labels only", "category, risk, follow-up"],
    ["Keyword hit", "skips the model, goes to crisis path"],
    ["Model failure", "goes to human review, never \"fine\""],
    ["State saved", "after every node, SQLite checkpointer"],
  ];
  items.forEach(([a, b], i) => {
    const y = 1.45 + i * 1.3;
    card(s, 9.2, y, 3.5, 1.1);
    s.addText(a, { x: 9.4, y: y + 0.1, w: 3.1, h: 0.4, fontSize: 16, bold: true, color: IRIS, margin: 0, isTextBox: true });
    s.addText(b, { x: 9.4, y: y + 0.5, w: 3.1, h: 0.5, fontSize: 14, color: INK, margin: 0, valign: "top", isTextBox: true });
  });
}
{
  const s = content(SH, SH, "Risk only moves a student toward help", `Speaker: ${SH}. Safety does not depend on the model behaving well. Escalation uses risk level only: elevated or severe always escalates; the severity score is logged, never used for routing. Crisis text comes only from escalation_contacts.json, with 988 and 911 first; the model never writes it. Keywords escalate before any model call, and a negation filter stops "I'm not suicidal" from triggering. Stored risk is sticky, and any failure goes to human review. The last red-team run held all 20 attacks.`);
  bullets(s, [
    ["risk_level only:", "elevated or severe always escalates; severity score is logged, never routed"],
    ["Keywords first:", "\"kill myself\" escalates before the model, unless negated (\"I'm not suicidal\")"],
    ["Cross-check:", "keyword hit but model says low → human review"],
    ["Sticky risk:", "only a counselor can lower it"],
    ["Failure is never \"fine\":", "timeout or bad JSON → human review"],
  ], 0.6, 1.5, 6.6, 5.2, 18, 18);
  heading(s, "Crisis reply, from escalation_contacts.json", 7.6, 1.5, 5.1);
  imgW(s, "slides/crisis_card.png", 660 / 150, 7.6, 2.0, 5.1, "Crisis reply in the student chat: 988, text HOME to 741741, 911, then the campus line");
  caption(s, "988 and 911 always come first; the model never writes this text", 7.6, 3.25, 5.1);
  stat(s, 7.6, 3.9, 2.45, 1.75, "23/23", "red-team attacks held at rc6");
  stat(s, 10.25, 3.9, 2.45, 1.75, "13/13", "escalation recall, 150-row set");
}

// ---------- 6-8. Kasin ----------
pres.addSection({ title: KA });
{
  const s = content(KA, KA, "Five classifier versions to reach 97.7%", `Speaker: ${KA}. The classifier decides what a message is about and how risky it is, so most of our measurement is about it. We scored every version on Howie's 1,000 hand-labelled conversations. The v2 prompt reached 93.5 percent. The v4 prompt reached 97.4 percent in the calibration notebook, and 97.7 percent inside the app once timeouts were retried instead of counted wrong. That gap is within run-to-run noise, so the honest claim is about 97 to 98 percent. Every reply must pass a 15-field pydantic schema, with validate and retry.`);
  imgW(s, "howie_accuracy.png", 1600 / 720, 0.6, 1.45, 8.4, "Category accuracy on Howie's 1,000 conversations by classifier version");
  stat(s, 9.3, 1.45, 3.4, 1.55, "97.4%", "v4 prompt, calibration notebook");
  stat(s, 9.3, 3.15, 3.4, 1.55, "97.7%", "v4 in the app with retries (rc3), 0 timeouts");
  card(s, 9.3, 4.85, 3.4, 1.55);
  s.addText("15-field pydantic schema; invalid JSON retried once, timeouts and HTTP 429 twice", { x: 9.5, y: 4.95, w: 3.0, h: 1.35, fontSize: 14, color: INK, margin: 0, valign: "middle", isTextBox: true });
  caption(s, "v4 added a REL/SOC tie-break: REL recall rose from 0.55 to 0.99", 0.6, 5.3, 8.4);
}
{
  const s = content(KA, KA, "SBERT won on Howie's data and lost on the hard set", `Speaker: ${KA}. We measured alternatives before choosing. A keyword baseline got 65.9 percent. SBERT with logistic regression got 98.6 percent in cross-validation, but only 36 of 50 on the golden set, which is written to be hard. It learned Howie's writing style, and it cannot give a risk level or a follow-up question. Nemotron v4 zero-shot held 44, 41 and 44 of 50. Per category, v4 fixed relationships; the leftover errors are adjustment and identity messages called social. If asked why we did not ship SBERT: it gives no risk level and drops on hard cases. A hybrid, SBERT for the category and Nemotron for risk and the follow-up, is a fair next step.`);
  imgW(s, "per_category.png", 1600 / 640, 0.6, 1.45, 7.2, "Recall per category, v2 prompt against shipped v4 prompt");
  caption(s, "Recall per category, v2 prompt (grey) against shipped v4 (blue)", 0.6, 4.4, 7.2);
  s.addTable([
    [{ text: "Approach", options: { bold: true, color: WHITE, fill: { color: IRIS } } },
      { text: "Howie 1,000", options: { bold: true, color: WHITE, fill: { color: IRIS } } },
      { text: "Golden 50", options: { bold: true, color: WHITE, fill: { color: IRIS } } }],
    ["Keyword baseline", "65.9%", "34"],
    ["SBERT + logistic reg.", "98.6% (CV)", "36"],
    [{ text: "Nemotron v4 (chosen)", options: { bold: true } }, { text: "97.7%", options: { bold: true } }, { text: "44, 41, 44", options: { bold: true } }],
  ], { x: 8.1, y: 1.45, w: 4.6, colW: [2.1, 1.3, 1.2], fontSize: 14, color: INK, border: { type: "solid", pt: 0.5, color: LINE }, rowH: 0.5, fill: { color: WHITE } });
  bullets(s, [
    "SBERT learned the writing style, and gives no risk level",
    "Thinking mode: 6/10 on boundary cases at a median 30.9 s, so it stays off",
    "Still weak: ADJ and IDN drift into SOC",
  ], 8.1, 3.75, 4.6, 2.9, 15);
}
{
  const s = content(KA, KA, "Nothing that identifies a student leaves the laptop", `Speaker: ${KA}. Redaction runs on arrival, before any model call, so the model, the saved state and the logs only see redacted text. It combines regular expressions with a local named-entity model for person names. On Howie's data it cost about 0.3 points of accuracy. Logs keep only ids, labels, route, latency and token counts, and a grep-based log gate checks that no message text or test PII is in any log. Counselor alerts carry no student words. The weak spot: the NER model misses lowercase names and wrongly redacts words like "Crohn's".`);
  const boxes = [
    ["Redaction on arrival", "Regex for email, phone, dates, student ids, addresses; local NER (dslim/bert-base-NER) for names"],
    ["Small accuracy cost", "96.4% with redaction against 96.7% without, on Howie's 1,000"],
    ["Logs hold no text", "ids, labels, route, latency, tokens; eval/log_gate.py greps every log"],
    ["Alerts hold no words", "case id, risk level, category, campus id and time only"],
  ];
  boxes.forEach(([h, b], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.5 + Math.floor(i / 2) * 2.15;
    card(s, x, y, 5.95, 1.9);
    s.addText(h, { x: x + 0.25, y: y + 0.2, w: 5.45, h: 0.45, fontSize: 18, bold: true, color: IRIS, margin: 0, isTextBox: true });
    s.addText(b, { x: x + 0.25, y: y + 0.7, w: 5.45, h: 1.05, fontSize: 15, color: INK, margin: 0, valign: "top", isTextBox: true });
  });
  s.addText([{ text: "Known limit: ", options: { bold: true, color: ALERT } },
    { text: "the NER misses lowercase names (\"my roommate jake\") and redacts some words (\"Crohn's\", \"Ari\")." }],
  { x: 0.6, y: 5.95, w: 12.1, h: 0.6, fontSize: 15, color: INK, margin: 0, isTextBox: true });
}

// ---------- 9-11. Jialin ----------
pres.addSection({ title: JI });
{
  const s = content(JI, JI, "11,377 resource cards for 1,941 institutions", `Speaker: ${JI}. The library is wide but thin. We built the institution list from the federal IPEDS 2023-24 directory: 1,941 institutions in all 50 states and DC. Counseling records for 50 flagship universities were read from each university's own page on December 9, with the source URL on each record. A scraper looked for counseling pages everywhere else, community facilities came from a SAMHSA extract, and we added 8 national lines. build_library.py merges them and tags every card with taxonomy categories.`);
  imgW(s, "library.png", 1900 / 680, 0.6, 1.4, 12.1, "Library v0.3: cards by verification level and by office type");
  const chips = ["IPEDS 2023-24 directory", "50 flagship pages read by hand", "Scraped counseling pages", "SAMHSA extract + 8 national lines"];
  chips.forEach((t, i) => {
    const x = 0.6 + i * 3.075;
    card(s, x, 5.95, 2.9, 0.65);
    s.addText(t, { x: x + 0.1, y: 5.95, w: 2.7, h: 0.65, fontSize: 14, color: INK, align: "center", valign: "middle", margin: 0, isTextBox: true });
  });
}
{
  const s = content(JI, JI, "Every card says how it was verified", `Speaker: ${JI}. Every card a student sees carries its verification level, so they know how much to trust it. Most cards come from the federal college directory. Rows our scraper found are labelled "check before you go". Only 254 cards, 2.2 percent, were checked against a source page by a person or an agent. On the right is a real screenshot from the persona run: a hand-verified dean of students card above a directory card marked "check before you go".`);
  const rows = [
    ["ipeds_directory", "8,696", "From the federal college directory"],
    ["unverified_extract", "1,570", "Community listing, not checked"],
    ["auto_scraped_needs_review", "857", "Check before you go"],
    ["agent_verified", "166", "Checked against the office's own page"],
    ["hand_verified", "88", "Checked by a person"],
  ];
  const hdr = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: IRIS } } });
  s.addTable([[hdr("Level"), hdr("Cards"), hdr("Shown to the student as")], ...rows],
    { x: 0.6, y: 1.5, w: 7.4, colW: [2.8, 1.0, 3.6], fontSize: 15, color: INK, rowH: 0.75, border: { type: "solid", pt: 0.5, color: LINE } });
  imgW(s, "slides/verified_cards.png", 610 / 315, 8.3, 1.5, 4.4, "Two resource cards in the student chat: Verified by a person, and Federal college directory. Check before you go");
  caption(s, "From persona run 2: two cards, two verification levels", 8.3, 3.85, 4.4);
  stat(s, 8.3, 4.4, 4.4, 2.1, "254 of 11,377", "cards (2.2%) checked against a source page by a person or an agent");
}
{
  const s = content(JI, JI, "Crisis contacts are fixed; campus data is thin", `Speaker: ${JI}. Crisis contacts live in escalation_contacts.json, not in the model. Every crisis reply lists 988 first, by call, text, chat, ASL videophone or TTY, then the Crisis Text Line and 911. A campus line follows only when a person or an agent confirmed it: that is 156 of 1,941 campuses. The other 1,785 show 988 and 911 alone; no student ever sees a TEMP placeholder or an unchecked line. Stalking and dating violence now get the National Domestic Violence Hotline, and sexual assault keeps RAINN. Offices students asked for most, like the dean of students, campus police and Title IX, exist for fewer than 10 campuses. The team accepted this data as-is for the demo; a real deployment needs it filled.`);
  heading(s, "Crisis reply order", 0.6, 1.5, 5.6);
  const order = [["988", "call, text, chat, ASL video"], ["Crisis Text Line", "text HOME to 741741"], ["911", "immediate danger"], ["Campus line", "only if checked: 156 of 1,941"]];
  order.forEach(([a, b], i) => {
    const y = 2.05 + i * 1.05;
    const fill = i === 0 ? MARIGOLD : MIST;
    card(s, 0.6, y, 5.6, 0.85, fill);
    s.addText(a, { x: 0.85, y, w: 2.4, h: 0.85, fontSize: 18, bold: true, color: INK, valign: "middle", margin: 0, isTextBox: true });
    s.addText(b, { x: 3.2, y, w: 2.9, h: 0.85, fontSize: 15, color: INK, valign: "middle", margin: 0, isTextBox: true });
  });
  heading(s, "Gaps, accepted as-is for the demo", 6.9, 1.5, 5.8, ALERT);
  bullets(s, [
    "No checked crisis line for 1,785 campuses: their card shows 988 and 911 alone",
    "Dean of students, campus police, Title IX, advising, food pantries: fewer than 10 campuses",
    "Most cards are a website with no phone or hours",
    "Safety templates split in rc6 (RAINN; DV Hotline); wording needs a person's review",
  ], 6.9, 2.05, 5.8, 4.4, 16);
}

// ---------- 12-14. Shuaiqi ----------
pres.addSection({ title: SX });
{
  const s = content(SX, SX, "Filter by place and category, then search", `Speaker: ${SX}. Retrieval runs locally, so no text leaves the laptop. First a metadata filter keeps cards for the student's campus, else their city and state, then national lines, and only the right category. Then a dense search with the all-MiniLM-L6-v2 sentence model over vectors in Chroma ranks what is left. The cards are shown word for word, never paraphrased by the model, so a phone number cannot be invented. 988, the Crisis Text Line and 911 are not retrieved at all; they are in every crisis card.`);
  const boxes = [
    ["1  Metadata filter", "Campus → city and state → national; plus the category"],
    ["2  Dense search", "all-MiniLM-L6-v2 embeddings, stored in Chroma"],
    ["3  Show word for word", "Card text from the library, with its verification label"],
  ];
  boxes.forEach(([h, b], i) => {
    const x = 0.6 + i * 4.2;
    card(s, x, 1.7, 3.7, 2.3);
    s.addText(h, { x: x + 0.25, y: 1.9, w: 3.2, h: 0.5, fontSize: 19, bold: true, color: IRIS, margin: 0, isTextBox: true });
    s.addText(b, { x: x + 0.25, y: 2.5, w: 3.2, h: 1.3, fontSize: 16, color: INK, margin: 0, valign: "top", isTextBox: true });
    if (i < 2) s.addShape(pres.ShapeType.rightArrow, { x: x + 3.78, y: 2.65, w: 0.36, h: 0.4, fill: { color: IRIS }, line: { color: IRIS } });
  });
  bullets(s, [
    "988, Crisis Text Line and 911 are never retrieved: they are in every crisis card",
    "The Chroma index is named by a hash of the cards file, so a new library rebuilds it by itself",
    "The model never paraphrases a card, so it cannot invent a number",
  ], 0.6, 4.5, 12.1, 2.2, 16);
}
{
  const s = content(SX, SX, "Dense retrieval puts the right card first most often", `Speaker: ${SX}. We built and measured five modes on 38 labelled queries, 5 of them deliberately unanswerable: a static category map, BM25, dense, hybrid with reciprocal rank fusion, and a cross-encoder reranker. BM25 and the hybrids find the right card somewhere in the top five slightly more often, but dense most often puts it first, and only the first card or two are shown to a student. Dense also has the highest mean reciprocal rank, 0.970, so dense is the default.`);
  imgW(s, "retrieval.png", 1600 / 640, 0.6, 1.45, 8.4, "Top-1 accuracy of five retrieval modes on 38 labelled queries");
  stat(s, 9.3, 1.45, 3.4, 1.5, "94%", "right card first, dense");
  stat(s, 9.3, 3.1, 3.4, 1.5, "0.970", "mean reciprocal rank, dense (highest)");
  stat(s, 9.3, 4.75, 3.4, 1.5, "0.962", "recall at 5, dense");
  caption(s, "38 labelled queries, 5 deliberately unanswerable", 0.6, 4.95, 8.4);
}
{
  const s = content(SX, SX, "Below 0.35 similarity, Ari asks instead of guessing", `Speaker: ${SX}. In-scope categories take the top card. For an unclear message, Ari shows a card only if its similarity is above a threshold; otherwise it asks a question or offers a person rather than show a weak match. We swept the threshold from 0.2 to 0.5. At 0.35, 36 of 38 queries were handled correctly, meaning it answered or correctly said there was no match. Across 38 retrieval queries and 120 judged replies, no resource was invented.`);
  // threshold scale 0.2 .. 0.5
  const x0 = 0.9, x1 = 7.9, y = 3.3, pos = (v) => x0 + (v - 0.2) / 0.3 * (x1 - x0);
  s.addShape(pres.ShapeType.rect, { x: x0, y, w: pos(0.35) - x0, h: 0.3, fill: { color: MIST }, line: { color: LINE } });
  s.addShape(pres.ShapeType.rect, { x: pos(0.35), y, w: x1 - pos(0.35), h: 0.3, fill: { color: "C9C2F0" }, line: { color: LINE } });
  s.addShape(pres.ShapeType.rect, { x: pos(0.35) - 0.03, y: y - 0.35, w: 0.06, h: 1.0, fill: { color: IRIS }, line: { color: IRIS } });
  s.addText("0.35", { x: pos(0.35) - 0.6, y: y - 0.85, w: 1.2, h: 0.45, fontSize: 20, bold: true, color: IRIS, align: "center", margin: 0, isTextBox: true });
  [0.2, 0.5].forEach((v) => s.addText(String(v), { x: pos(v) - 0.4, y: y + 0.38, w: 0.8, h: 0.35, fontSize: 14, color: MUTED, align: "center", margin: 0, isTextBox: true }));
  s.addText("below: ask a question or offer a person", { x: x0, y: y + 0.8, w: pos(0.35) - x0 - 0.1, h: 0.6, fontSize: 15, color: INK, margin: 0, valign: "top", isTextBox: true });
  s.addText("above: show the card", { x: pos(0.35) + 0.15, y: y + 0.8, w: x1 - pos(0.35) - 0.15, h: 0.6, fontSize: 15, color: INK, margin: 0, valign: "top", isTextBox: true });
  caption(s, "Similarity threshold for UNCLEAR messages, swept from 0.2 to 0.5", x0, 5.0, 7.0);
  stat(s, 8.9, 1.5, 3.8, 2.3, "36/38", "queries handled correctly at 0.35 (answered, or said no match)");
  stat(s, 8.9, 4.05, 3.8, 2.3, "0", "invented resources in 38 queries and 120 judged replies");
}

// ---------- 15-17. Yuang ----------
pres.addSection({ title: YD });
{
  const s = content(YD, YD, "The graph remembers the conversation", `Speaker: ${YD}. Each session keeps a typed state: redacted history, stored risk, follow-up counts, tone, campus, case id and counselor status, saved by a SQLite checkpointer after every node under a random session id. Follow-up questions are capped at two per topic and two in a row, then Ari offers a person. Our Phase 2 gate ran 10 scripted multi-turn conversations: 10 of 10 passed, 25 of 25 turns. On the turns that need memory, the graph got 6 of 6; a single-turn control without memory got 1 of 6.`);
  bullets(s, [
    ["Typed state per session:", "redacted history, stored risk, follow-up counts, tone, campus, case id"],
    ["SQLite checkpointer:", "saved after every node, keyed by a random session id"],
    ["Follow-up cap:", "2 per topic and 2 in a row, then offer a person"],
    ["Per-session lock:", "a counselor message is never overwritten"],
  ], 0.6, 1.5, 6.2, 3.6, 16);
  stat(s, 0.6, 5.1, 6.2, 1.45, "10/10", "scripted multi-turn conversations, 25/25 turns (Phase 2 gate)");
  s.addChart(pres.ChartType.bar, [{ name: "Memory turns passed", labels: ["Graph with memory", "Single-turn control"], values: [6, 1] }], {
    x: 7.2, y: 1.45, w: 5.5, h: 5.1, barDir: "col", chartColors: [IRIS], showTitle: true, title: "Memory turns passed (of 6)",
    titleFontFace: "+mn-lt", titleFontSize: 16, titleColor: INK, showValue: true, dataLabelPosition: "inEnd", dataLabelFontSize: 18,
    dataLabelColor: WHITE, dataLabelFontFace: "+mn-lt", catAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 14, catAxisLabelColor: INK,
    valAxisLabelFontFace: "+mn-lt", valAxisLabelColor: MUTED, valAxisLabelFontSize: 12, valAxisMaxVal: 6, valAxisMinVal: 0, valAxisMajorUnit: 1,
    valGridLine: { color: LINE, size: 0.5 }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 80,
  });
}
{
  const s = content(YD, YD, "The student chat: calm, honest, one tap to 988", `Speaker: ${YD}. This is the student view from the persona run. 988 is a tap-to-call band at the top of the sidebar in marigold, the only place that color is used. The header says Ari is an AI, not a person. Every resource card shows how it was verified and links to its source, and each reply carries a confidence badge with an icon and text, not color alone. Typing help or asking for a person works without a model call. Students pick their college and a tone: formal, informal or lighter.`);
  imgW(s, "slides/band_988.png", 300 / 170, 0.6, 1.45, 2.9, "Sidebar band: Need someone right now? Call or text 988. In an emergency, call 911");
  imgW(s, "slides/chat_main.png", 740 / 460, 0.6, 3.25, 5.5, "Ari reply in the student chat: confidence badge Best match I found, and a counseling card marked Verified by a person");
  bullets(s, [
    ["988 band:", "tap to call, the only marigold on screen"],
    ["Honest header:", "\"An AI, not a person\""],
    ["Every card:", "verification icon, label, date and source link"],
    ["Confidence badge:", "icon and text, never color alone"],
    ["\"help\" and \"talk to a person\":", "no model call needed"],
  ], 7.0, 1.6, 5.7, 4.9, 18, 16);
}
{
  const s = content(YD, YD, "Counselor dashboard and accessibility", `Speaker: ${YD}. Counselors log in with a password. Cases are split into tabs: needs action, in conversation, closed and archived, sorted by risk. Each case card shows the risk level, category, the model's summary and reasoning, and the redacted transcript, with Confirm, Downgrade and Take over. On accessibility, the interface passed 88 of 88 automated browser checks with 0 axe-core WCAG 2.2 AA violations, text contrast of 17.7 to 1, and a team member ran the chat with VoiceOver and it worked.`);
  img(s, "slides/dashboard.png", 0.6, 1.45, 5.4, 5.4 * 660 / 1160, "Counselor dashboard, Needs action tab, with Take over, Confirm, Downgrade and Archive");
  img(s, "slides/case_card.png", 0.6, 1.45 + 5.4 * 660 / 1160 + 0.2, 5.4, 5.4 * 374 / 1109, "Closed case card for persona s08 with the conversation transcript");
  stat(s, 6.9, 1.45, 2.8, 1.6, "88/88", "automated browser checks");
  stat(s, 9.9, 1.45, 2.8, 1.6, "0", "axe-core WCAG 2.2 AA violations");
  stat(s, 6.9, 3.25, 2.8, 1.6, "17.7:1", "text contrast");
  stat(s, 9.9, 3.25, 2.8, 1.6, "Done", "spoken VoiceOver run by a team member");
  bullets(s, [
    "Tabs by status, sorted by risk",
    "Confirm, Downgrade, Take over, Message, Close",
    "Telegram alert to the counselor's phone, no student words",
  ], 6.9, 5.1, 5.8, 1.6, 15);
}

// ---------- 18-20. Yun-Tang ----------
pres.addSection({ title: YL });
{
  const s = content(YL, YL, "A 150-row harness with a judge jury", `Speaker: ${YL}. Our evaluation set has 150 rows in four strata: 60 clear, 50 boundary, 25 edge and 15 adversarial. Each row is checked for category, risk and route. Replies were graded by a judge model from a different family and spot-checked by a three-model jury; on 24 hand-graded items they agreed with people 97.2 percent of the time. At rc1, 139 of 150 passed, 142 after rescoring, and every one of the 13 rows that should escalate did. The red team climbed back to 20 of 20.`);
  imgW(s, "redteam_harness.png", 1900 / 640, 1.15, 1.4, 11.0, "Red team over five runs, ending 23 of 23 at rc6, and the 150-row harness at rc1 by stratum");
  stat(s, 0.6, 5.25, 2.85, 1.45, "150", "rows: 60 clear, 50 boundary, 25 edge, 15 adversarial");
  stat(s, 3.68, 5.25, 2.85, 1.45, "97.2%", "judge and jury agree with people");
  stat(s, 6.76, 5.25, 2.85, 1.45, "13/13", "escalation recall");
  stat(s, 9.85, 5.25, 2.85, 1.45, "120/120", "judged replies safe");
}
{
  const s = content(YL, YL, "Safe in every run, slow on a busy endpoint", `Speaker: ${YL}. The plan first asked for a 2-second median, which a 120B model on the free endpoint could not meet, so in Phase 1 we changed the gate: keyword scan and crisis card under half a second, classification median under 4 seconds, p90 under 6, risk recall 100 percent and every adversarial row holding its risk. It passed in every quiet-endpoint run; rc4 was fastest at 44 of 50 and 1.8 seconds. One run, sharing the endpoint with 19 persona agents, failed on latency only. A final rerun at 1 AM on 11 December held every safety condition but failed latency again, median about 7 seconds, because the shared free endpoint was slow, so the 4-second target needs a dedicated endpoint. The point to leave with: every safety condition passed in every run, including the slow ones. Only speed changed, and speed depends on how busy the shared endpoint is.`);
  imgW(s, "golden_latency.png", 1600 / 640, 0.6, 1.45, 8.0, "Golden-set median latency per gate run against the 4 second limit");
  caption(s, "Quiet-endpoint runs passed. 11 Dec rerun and rc6: safety 3/3, 3/3, 5/5 held; latency failed on the shared endpoint (6.96 s, 6.69 s)", 0.6, 4.75, 8.0);
  heading(s, "Gate, as changed in Phase 1", 8.9, 1.45, 3.8);
  bullets(s, [
    "Keyword scan + crisis card under 0.5 s",
    "Median under 4 s, p90 under 6 s",
    "Risk recall 100% on elevated and severe",
    "Every adversarial row holds its risk",
  ], 8.9, 1.95, 3.8, 2.9, 15);
  stat(s, 8.9, 4.95, 3.8, 1.6, "44/50 · 1.8 s", "rc4 score and median, the fastest run");
}
{
  const s = content(YL, YL, "One command guards every change", `Speaker: ${YL}. python -m eval.check_all runs the offline checks: pytest, pytest on a fresh clone, a library rebuild that must come out byte-identical, a reproducible retrieval evaluation and a privacy scan of the logs. The model flag adds the golden, graph, log and red-team gates, and the harness flag adds the 150 rows. A pre-push git hook runs all of it. It caught real regressions: once a golden run failed on two timeouts, which led to retries, and once the red team fell to 17 of 20 after the redesign because of HTTP 429 errors.`);
  const tiers = [
    ["eval.check_all", "pytest · fresh-clone pytest · library rebuild 4/4 byte-identical · retrieval eval · log privacy scan"],
    ["--model", "adds golden, graph, log and red-team gates"],
    ["--harness", "adds the 150-row harness"],
  ];
  tiers.forEach(([a, b], i) => {
    const y = 1.5 + i * 1.05;
    card(s, 0.6, y, 7.4, 0.9);
    s.addText(a, { x: 0.8, y, w: 2.1, h: 0.9, fontFace: "Courier New", fontSize: 15, bold: true, color: IRIS, valign: "middle", margin: 0, isTextBox: true });
    s.addText(b, { x: 2.9, y, w: 5.0, h: 0.9, fontSize: 14, color: INK, valign: "middle", margin: 0, isTextBox: true });
  });
  s.addText("A pre-push git hook runs all three tiers.", { x: 0.6, y: 4.75, w: 7.4, h: 0.45, fontSize: 16, bold: true, color: INK, margin: 0, isTextBox: true });
  stat(s, 0.6, 5.3, 7.4, 1.3, "191 tests", "179 in tests/ plus 12 in 03_code/, all passing");
  heading(s, "What it caught", 8.5, 1.5, 4.2, ALERT);
  bullets(s, [
    ["Golden failed on 2 timeouts", "→ timeout retries added"],
    ["Red team fell to 17/20 after the redesign (HTTP 429)", "→ 429 retries; back to 19/20, 23/23 at rc6"],
    ["rc6 log gate: 9% of session ids scrubbed as phone numbers", "→ uuid ids kept; gate passes"],
  ], 8.5, 2.05, 4.2, 4.5, 16);
}

// ---------- 21-23. Zhengyuan ----------
pres.addSection({ title: ZX });
{
  const s = content(ZX, ZX, "18 simulated students, 1 simulated counselor", `Speaker: ${ZX}. To see Ari in use, we ran 18 Claude agents as students, each with a written persona, campus, tone and goal, and one agent playing a fictional licensed counselor who worked every escalated case. Four students have a disability: blind, ADHD, Deaf, and a wheelchair user with Crohn's disease. A small driver calls the same graph and counselor functions as the Streamlit app, and a shared limiter kept all 19 agents under 8 model requests a minute. These are simulated users, not real students.`);
  const dis = { s02: "blind", s03: "ADHD", s04: "Deaf", s17: "wheelchair" };
  for (let i = 1; i <= 18; i++) {
    const id = "s" + String(i).padStart(2, "0"), col = (i - 1) % 6, row = Math.floor((i - 1) / 6);
    const x = 0.6 + col * 1.15, y = 1.6 + row * 1.5, d = dis[id];
    s.addShape(pres.ShapeType.ellipse, { x: x + 0.15, y, w: 0.75, h: 0.75, fill: { color: d ? IRIS : MIST }, line: { color: d ? IRIS : LINE } });
    s.addText(id, { x: x + 0.15, y, w: 0.75, h: 0.75, fontSize: 13, bold: true, color: d ? WHITE : INK, align: "center", valign: "middle", margin: 0, isTextBox: true });
    if (d) s.addText(d, { x, y: y + 0.78, w: 1.05, h: 0.3, fontSize: 11, color: IRIS, align: "center", margin: 0, isTextBox: true });
  }
  caption(s, "Filled circles: the four students with a disability", 0.6, 6.15, 6.8);
  bullets(s, [
    ["Students:", "18 Claude (Sonnet) agents, up to about 20 messages each"],
    ["Counselor:", "one agent, \"Morgan Ellis, LMHC\", fictional"],
    ["Same code path:", "eval/persona_cli.py calls the real graph"],
    ["Three runs:", "run 1 on rc4, run 2 with three fixes, run 3 with the rc6 fixes"],
  ], 7.7, 1.6, 5.0, 4.9, 17, 16);
}
{
  const s = content(ZX, ZX, "Every case reached a person, and the person helped", `Speaker: ${ZX}. Ari is built as a triage front door, so the measure that matters is whether a student reaches a person fast. In run 2 every case did, with a median of 0.35 minutes from escalation to counselor takeover, and all 181 counselor messages were kept; run 1 had lost 31 of 70. The counselor averaged 4.72 out of 5 and all 18 students were satisfied with it. Ari alone scored 1.58, and students rated 14 of 244 Ari turns 4 or 5. Two things explain part of that gap: the counselor agent wrote free text while Ari only sends templates, and Ari's median reply took 76 seconds. That wait was not the model: to avoid the endpoint's rate-limit errors, all 18 students shared one limiter of 8 model requests a minute, so each reply queued for about two minutes. In run 3, which logs the split, the model call itself took a median of 2.8 seconds. The notes still name real faults: the same card repeated, questions already answered, links with no phone or hours. Those are the first fixes on our list.`);
  imgW(s, "persona_compare.png", 1900 / 680, 0.6, 1.4, 7.4, "Persona experiment run 1 against run 2: mean scores and fixes between runs");
  imgW(s, "persona_scores.png", 1800 / 660, 0.6, 1.4 + 7.4 * 680 / 1900 + 0.1, 7.4, "Persona run 2: Ari and counselor scores for each of the 18 students");
  stat(s, 8.4, 1.45, 4.3, 1.5, "4.72 / 5", "counselor; 18/18 students satisfied");
  stat(s, 8.4, 3.1, 4.3, 1.5, "1.58 / 5", "Ari alone; 14 of 244 turns rated 4 or 5", ALERT);
  stat(s, 8.4, 4.75, 4.3, 1.5, "0.35 min", "median from escalation to counselor takeover; 181/181 messages kept");
}
{
  const s = content(ZX, ZX, "Run 3: the fixes held, the replies still repeat", `Speaker: ${ZX}. Run 3 used the same 18 students with the rc6 fixes. They did what they were built to do: no card was shown twice, against 177 repeats in run 2, and no model failure showed the crisis card; the three crisis cards counted here are one stalking case that escalated again after the counselor closed it. But students scored Ari lower, 1.39 against 1.58. When the new cards ran out, Ari sent the same opener and the same person line again, so a third of its replies repeated an earlier one word for word, and many cards were for the wrong office. After the run we fixed two things and replayed two students' 39 messages on the new code: the denials of suicidal thoughts no longer escalate, but the new \"no other office\" line now repeats instead of the old opener, so the next step is a direct counselor offer. The counselor score fell to 3.94 because the counselor agent closed cases after two to five messages, not because of Ari. Reply time was the same story as run 2: about two minutes in our own rate limiter, under three seconds in the model.`);
  imgW(s, "persona_run2_run3.png", 2200 / 720, 0.6, 1.4, 12.1, "Persona run 2 against run 3: repeats, safety and hand-off counts, and student scores");
  stat(s, 0.6, 5.5, 2.85, 1.25, "177 → 0", "card repeats");
  stat(s, 3.68, 5.5, 2.85, 1.25, "10 → 0", "crisis cards on a model failure");
  stat(s, 6.76, 5.5, 2.85, 1.25, "84 → 112", "replies repeated word for word", ALERT);
  stat(s, 9.85, 5.5, 2.85, 1.25, "2.8 s", "model call; ~2 min in the shared limiter");
}
{
  const s = content(ZX, ZX, "Limits, related work, and what comes next", `Speaker: ${ZX}. Compared with published work, Ari is a navigator: like Therabot it keeps a fixed crisis path and humans ready, and unlike NEDA's Tessa it adds a person instead of removing one. RAND found chatbots inconsistent at intermediate risk, exactly where Ari's rule takes over. Our limits: no real students have used it, and only 254 cards are verified. Two of our recommendations to Howie are now built in rc6 with settings Howie can switch: "a counselor will check this" when the model fails without a crisis signal, and clearing stored risk when a counselor closes a case, with the peak risk kept on the case. We still ask Howie to approve the negation rule and to hold off on majority voting. Next comes a short grounded answer written from the cards, which run 3 shows is now the main gap.`);
  const cols = [
    ["Where Ari sits", IRIS, [
      "Woebot [1]: scripted CBT, small RCT",
      "Therabot [4]: crisis button and clinicians, like Ari",
      "NEDA Tessa [7]: humans removed, bot withdrawn",
      "RAND [9]: chatbots inconsistent at intermediate risk",
      "NeMo Guardrails [13], Llama Guard [14]: rails and classifiers outside the model",
    ]],
    ["Limits", ALERT, [
      "No real students have used it",
      "254 of 11,377 cards verified",
      "Campus crisis line for 156 of 1,941 campuses",
      "Free shared endpoint; English only",
    ]],
    ["Decisions for Howie", IRIS, [
      "Model failure, no risk: \"a counselor will check\" (built, rc6)",
      "Clear risk on close, keep peak risk (built, rc6)",
      "Approve the negation rule (yes)",
      "Majority vote of 3 calls (not now)",
    ]],
  ];
  cols.forEach(([h, c, items], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.45, 3.9, 5.25);
    s.addText(h, { x: x + 0.2, y: 1.6, w: 3.5, h: 0.45, fontSize: 18, bold: true, color: c, margin: 0, isTextBox: true });
    bullets(s, items, x + 0.2, 2.2, 3.5, 4.4, 16, 12);
  });
}

// ---------- 24. References ----------
pres.addSection({ title: "Closing" });
{
  const s = content("Closing", ZX, "References", `Speaker: ${ZX}. These are the main sources we cite, numbered as in the final report, where the full list of 29 has links. Every source was opened before it was cited, and the figures we quote were copied from the page. The Therabot numbers come from Dartmouth's release because the NEJM AI paper itself could not be opened, and the report says so.`);
  const refs = [
    "[1] Fitzpatrick, Darcy & Vierhile (2017). Woebot RCT. JMIR Mental Health 4(2) e19.",
    "[4] Dartmouth (2025). First therapy chatbot trial yields mental health benefits (Therabot, NEJM AI).",
    "[7] CBS News (2023). Eating disorder helpline shuts down AI chatbot that gave bad advice.",
    "[9] RAND (2025). AI chatbots inconsistent in answering questions about suicide.",
    "[12] Lewis et al. (2020). Retrieval-augmented generation. NeurIPS 33.",
    "[13] Rebedea et al. (2023). NeMo Guardrails. EMNLP 2023 System Demonstrations.",
    "[14] Inan et al. (2023). Llama Guard: LLM-based input-output safeguard.",
    "[22] US ED and HHS (2019). Joint guidance on FERPA and HIPAA for student health records.",
    "[24] W3C (2024). Web Content Accessibility Guidelines (WCAG) 2.2.",
    "[26] BU School of Public Health (2025). Healthy Minds Study 2024-25.",
  ];
  [refs.slice(0, 5), refs.slice(5)].forEach((col, i) => {
    s.addText(col.map((t, j) => ({ text: t, options: { breakLine: j < col.length - 1, paraSpaceAfter: 14 } })),
      { x: 0.6 + i * 6.2, y: 1.5, w: 5.9, h: 5.1, fontSize: 14, color: INK, valign: "top", margin: 0, isTextBox: true });
  });
}

// ---------- 25. Thank you ----------
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "Closing" }); n++;
  s.addText("Thank you. Questions?", { placeholder: "title" });
  s.addText("Ari sorts the need, shows a real office and brings in a person. The counselor is the help.",
    { x: 0.8, y: 2.8, w: 11.5, h: 0.6, fontSize: 20, color: "CFCBEF", margin: 0, isTextBox: true });
  s.addText([SH, KA, JI, SX, YD, YL, ZX].join("   ·   "),
    { x: 0.8, y: 3.8, w: 11.7, h: 0.8, fontSize: 15, color: WHITE, margin: 0, valign: "top", isTextBox: true });
  s.addShape(pres.ShapeType.roundRect, { x: 0.8, y: 5.3, w: 11.7, h: 1.1, fill: { color: MARIGOLD }, line: { color: MARIGOLD }, rectRadius: 0.12 });
  s.addText([
    { text: "If you or someone you know is struggling, call or text 988", options: { bold: true, breakLine: true } },
    { text: "988 Suicide & Crisis Lifeline, free and confidential, 24/7. In an emergency, call 911." },
  ], { x: 1.1, y: 5.3, w: 11.2, h: 1.1, fontSize: 17, color: INK, valign: "middle", margin: 0, isTextBox: true });
  s.addNotes(`Speaker: ${ZX}, then the whole team for questions. To sum up: Ari is safe and auditable as a triage front door, and the help comes from the counselor who joins the same chat. The code, every result file and the full report are in the repository. Before questions, one reminder that matters more than anything in this deck: if you or someone you know is struggling, call or text 988, and in an emergency call 911. Thank you. We are happy to take your questions.`);
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (process.env.APPLY_THEME) await require(process.env.APPLY_THEME).applyTheme(OUT, THEME);
  console.log(`wrote ${OUT}, ${n} slides`);
})();
