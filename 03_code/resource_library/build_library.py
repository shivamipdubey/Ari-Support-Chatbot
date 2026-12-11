"""Build the Group 2 campus resource library (v0.2, Dec 9 2026).

Layers, merged per institution (IPEDS UNITID is the key):
1. institutions.json: 1,941 degree-granting institutions from IPEDS 2023-24, top 15 cities
   per state by enrollment, up to 25 institutions per city. Address, main phone, website,
   financial aid, disability services, veterans and admissions URLs.
2. raw*.json: hand-verified counseling center records for the flagship campus of each state
   (phone, after-hours line, address, hours, source URL), fetched Dec 9 2026.
3. counseling_scraped.csv (optional): output of scrape_counseling.py, auto-extracted and
   flagged needs_review until a person checks each row.
3b. review/*_checked.csv (optional, --reviewed): rows an agent re-read on the college's own page.
   reviewed_ok yes or fixed load as agent_verified, or as auto_scraped_needs_review when review_flags holds
   needs_person_check. Columns used: office, phone, after_hours_phone, after_hours_note, other_24h_lines,
   source_checked, checked_on, review_flags. agent_verified cards show source_checked and checked_on.
4. SAMHSA community facilities by city (prior-class repo extract).
5. National lines.

Usage:
  python build_library.py --institutions ../directory/institutions.json \
      --samhsa ../../reference/medical-chatbot-main/pipeline1/datasets/SAMHSA_cleaned.csv \
      [--scraped counseling_scraped.csv] [--reviewed review/*_checked.csv] --out out
"""
import argparse, csv, glob, json, re
from difflib import SequenceMatcher
from pathlib import Path
import pandas as pd

VERIFIED_ON = "2026-12-09"
p = argparse.ArgumentParser()
p.add_argument("--institutions", required=True)
p.add_argument("--samhsa", required=True)
p.add_argument("--raw-glob", default="raw*.json")
p.add_argument("--scraped", default=None, nargs="*", help="one or more scraper CSVs, later files win")
p.add_argument("--reviewed", default=None, nargs="*", help="review CSVs with reviewed_ok; yes/fixed load as agent_verified")
p.add_argument("--taxonomy", default="taxonomy.json")
p.add_argument("--out", default="out")
a = p.parse_args()
OUT = Path(a.out); OUT.mkdir(exist_ok=True, parents=True)

TAX = json.load(open(a.taxonomy))
OFFICE_CATEGORIES = {}
for c in TAX["categories"]:
    for o in c["offices"]:
        OFFICE_CATEGORIES.setdefault(o, []).append(c["code"])
OFFICE_CATEGORIES["counseling_center"] = [c["code"] for c in TAX["categories"]]
OFFICE_CATEGORIES.setdefault("veterans", ["ADJ", "FIN"])
OFFICE_CATEGORIES.setdefault("admissions", ["ACA"])
OFFICE_CATEGORIES.setdefault("main_office", ["UNCLEAR"])
RESOURCE_TYPE = {
    "counseling_center": "counseling_center", "dean_of_students": "peer_support", "basic_needs": "financial_aid_office",
    "financial_aid": "financial_aid_office", "career_services": "career_services", "academic_advising": "academic_advising",
    "disability_services": "academic_advising", "title_ix": "human_escalation", "campus_police": "human_escalation",
    "veterans": "peer_support", "admissions": "academic_advising", "main_office": "peer_support",
}
LABEL = {"dean_of_students": "Dean of Students", "basic_needs": "Basic needs and food support", "financial_aid": "Financial Aid",
         "career_services": "Career Services", "academic_advising": "Academic Advising", "disability_services": "Disability Services",
         "title_ix": "Title IX and civil rights", "campus_police": "Campus Police", "veterans": "Veteran and military services",
         "admissions": "Admissions", "main_office": "Main switchboard"}
ALL = OFFICE_CATEGORIES["counseling_center"]

NATIONAL = [
    {"id": "nat_988", "name": "988 Suicide & Crisis Lifeline", "phone": "988", "text": "988", "chat": "chat.988lifeline.org",
     "notes": "Free, 24/7. Spanish: press 2 or text AYUDA to 988. Veterans: press 1 or text 838255. Videophone for Deaf and hard of hearing callers.",
     "category_codes": ALL, "resource_type": "crisis_line", "source_url": "https://988lifeline.org/get-help/"},
    {"id": "nat_ctl", "name": "Crisis Text Line", "phone": None, "text": "Text HOME to 741741", "chat": None,
     "notes": "Free, 24/7 text support.", "category_codes": ALL, "resource_type": "crisis_line", "source_url": "https://sprc.org/?p=9488"},
    {"id": "nat_trevor", "name": "The Trevor Project", "phone": "1-866-488-7386", "text": "Text START to 678678", "chat": None,
     "notes": "Crisis support for LGBTQ+ young people.", "category_codes": ["IDN"], "resource_type": "crisis_line", "source_url": "https://sprc.org/?p=9488"},
    {"id": "nat_translifeline", "name": "Trans Lifeline", "phone": "1-877-565-8860", "text": None, "chat": None,
     "notes": "Peer support run by and for trans people.", "category_codes": ["IDN"], "resource_type": "peer_support", "source_url": "https://sprc.org/?p=9488"},
    {"id": "nat_samhsa", "name": "SAMHSA National Helpline", "phone": "1-800-662-4357", "text": "Text your ZIP code to 435748", "chat": None,
     "notes": "Free, confidential, 24/7 treatment referral for mental health and substance use. TTY 1-800-487-4889.",
     "category_codes": ["SUB", "WEL", "HLT"], "resource_type": "self_help_material", "source_url": "https://www.samhsa.gov/find-help/helplines/national-helpline"},
    {"id": "nat_211", "name": "211 (United Way)", "phone": "211", "text": None, "chat": None,
     "notes": "Local help with bills, food, housing, utilities, healthcare costs, mental health and substance use support.",
     "category_codes": ["FIN", "WEL", "HLT"], "resource_type": "financial_aid_office", "source_url": "https://211.org/"},
    {"id": "nat_rainn", "name": "RAINN National Sexual Assault Hotline", "phone": "800-656-4673", "text": None, "chat": "online.rainn.org",
     "notes": "800-656-HOPE. Free, confidential, 24/7.", "category_codes": ["SAF"], "resource_type": "crisis_line",
     "source_url": "https://bewellbruin.ucla.edu/resource/national-sexual-assault-hotline-rainn"},
    {"id": "nat_911", "name": "Emergency services", "phone": "911", "text": "Text 911 where available", "chat": None,
     "notes": "Immediate danger to life or safety.", "category_codes": ["SAF"] + ALL, "resource_type": "human_escalation", "source_url": None},
]

def slug(s): return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
def norm(s): return re.sub(r"[^a-z ]", "", s.lower().replace("&", "and").replace("-", " ")).replace("the ", "").strip()

inst = json.load(open(a.institutions))
raw = [r for f in sorted(glob.glob(a.raw_glob)) for r in json.load(open(f))]

# Match each verified flagship record to its IPEDS row: same state and city first, best name
# match (aliases included, "Main Campus" ignored), larger enrollment breaks ties.
def _norm(x): return norm(x).replace("main campus", "").strip()
verified = {}
for r in raw:
    pool = [i for i in inst if i["state"] == r["state"] and i["city"].lower() == r["city"].lower()] or \
           [i for i in inst if i["state"] == r["state"]]
    def sim(i):
        names = [i["institution"]] + [x for x in re.split(r"[|,;]", i.get("alias") or "") if x.strip()]
        return max(SequenceMatcher(None, _norm(n), _norm(r["university"])).ratio() for n in names)
    best = max(pool, key=lambda i: (sim(i), i.get("enrollment_total_2023") or 0))
    if sim(best) < 0.7:
        print("NO MATCH", r["university"], "->", best["institution"], round(sim(best), 2)); continue
    verified[best["unitid"]] = r

scraped = {}
for sp in (a.scraped or []):
    if not Path(sp).exists():
        continue
    for row in csv.DictReader(open(sp)):
        if row.get("status") == "found" and (row.get("phone") or row.get("after_hours")):
            scraped[int(row["unitid"])] = row  # later rows (the retry file) win

# Agent-checked review rows carry no unitid: match on state plus exact normalized name.
by_name = {(i["state"], norm(i["institution"])): i["unitid"] for i in inst}
reviewed = {}
for rp in (a.reviewed or []):
    for row in csv.DictReader(open(rp)):
        if row.get("reviewed_ok") not in ("yes", "fixed"):
            continue
        uid = by_name.get((row["state"], norm(row["institution"])))
        if uid is None:
            print("REVIEW NO MATCH", row["state"], row["institution"]); continue
        # Later files win, but a needs_person_check flag from any file sticks.
        flags = set(f for f in (row.get("review_flags") or "").split(";") if f)
        flags |= set(reviewed.get(uid, {}).get("_flags", set())) & {"needs_person_check"}
        reviewed[uid] = {**row, "_flags": flags}

samhsa = pd.read_csv(a.samhsa, dtype=str)
samhsa["city_l"] = samhsa["city"].str.lower().str.replace("st.", "saint", regex=False).str.strip()
tier = {"Free/No Cost": 0, "Low Cost": 1, "Medium Cost": 2, "Unknown": 3}
fac_cache = {}
def facilities(city, state, n=5):
    k = (city.lower(), state)
    if k in fac_cache: return fac_cache[k]
    d = samhsa[(samhsa.state == state) & (samhsa.city_l == city.lower().replace("st.", "saint"))].copy()
    out = []
    if not d.empty:
        d["rank"] = d.affordability_tier.map(tier).fillna(3)
        for f in d.drop_duplicates("phone").sort_values(["rank", "facility_name"]).head(n).itertuples():
            out.append({"name": f.facility_name, "city": f.city, "state": f.state, "zip": f.zip, "phone": f.phone,
                        "affordability_tier": f.affordability_tier, "sliding_fee_scale": f.sliding_fee_scale == "True",
                        "accepts_medicaid": f.accepts_medicaid == "True", "verified_on": None,
                        "source": "SAMHSA facility extract, prior-class repo. Check before use."})
    fac_cache[k] = out
    return out

def office(uid, otype, name, url, phone=None, after_hours=None, address=None, hours=None, source=None,
           verification="ipeds_directory", verified_on=VERIFIED_ON, after_hours_note=None, other_24h_lines=None):
    return {"office_id": f"{uid}__{otype}", "office_type": otype, "name": name, "phone": phone, "after_hours": after_hours,
            "after_hours_note": after_hours_note, "other_24h_lines": other_24h_lines,
            "address": address, "hours": hours, "url": url, "source_url": source or url, "verification": verification,
            "verified_on": verified_on, "category_codes": OFFICE_CATEGORIES.get(otype, []), "resource_type": RESOURCE_TYPE.get(otype),
            "flags": []}

TEMP = {"name": "TEMP on-call counselor (demo placeholder)", "phone": "555-0100", "real": False}
libs, flat, cards = [], [], []
for i in inst:
    uid = f"u{i['unitid']}"
    campus_addr = f"{i['address']}, {i['city']}, {i['state']} {i['zip']}"
    offices = [office(uid, "main_office", f"{i['institution']} main switchboard", i["website"], phone=i["main_phone"],
                      address=campus_addr, source="IPEDS HD2023")]
    for key, otype in [("financial_aid_url", "financial_aid"), ("disability_services_url", "disability_services"),
                       ("veterans_url", "veterans"), ("admissions_url", "admissions")]:
        if i.get(key) and i[key] != i["website"]:
            offices.append(office(uid, otype, LABEL[otype], i[key], source="IPEDS HD2023"))
    v = verified.get(i["unitid"]); s = scraped.get(i["unitid"]); rv = reviewed.get(i["unitid"])
    if v:
        offices.insert(0, office(uid, "counseling_center", v["office"], v["source"], phone=v.get("phone"),
                                 after_hours=v.get("after_hours"), address=v.get("address") or campus_addr,
                                 hours=v.get("hours"), source=v["source"], verification="hand_verified"))
        for otype, url in (v.get("links") or {}).items():
            if not any(o["office_type"] == otype for o in offices):
                offices.append(office(uid, otype, LABEL.get(otype, otype), url, source=v["source"], verification="hand_verified"))
    elif rv:
        o = office(uid, "counseling_center", rv.get("office") or "Counseling center", rv.get("source_checked") or rv.get("page_url"),
                   phone=rv.get("phone") or None, after_hours=rv.get("after_hours_phone") or None, address=campus_addr,
                   source=rv.get("source_checked") or rv.get("page_url"),
                   verification="auto_scraped_needs_review" if "needs_person_check" in rv["_flags"] else "agent_verified",
                   verified_on=rv.get("checked_on") or None, after_hours_note=rv.get("after_hours_note") or None,
                   other_24h_lines=rv.get("other_24h_lines") or None)
        o["flags"] = sorted(rv["_flags"])
        offices.insert(0, o)
    elif s:
        o = office(uid, "counseling_center", s.get("office_name") or "Counseling center", s.get("page_url"),
                   phone=s.get("phone") or None, after_hours=s.get("after_hours") or s.get("after_hours_note") or None,
                   address=s.get("address") or campus_addr, hours=s.get("hours") or None,
                   source=s.get("page_url"), verification="auto_scraped_needs_review", verified_on=s.get("scraped_on"))
        d = lambda x: re.sub(r"\D", "", x or "")[-10:]
        o["flags"] = [f for f, bad in [("same_as_switchboard", d(o["phone"]) and d(o["phone"]) == d(i["main_phone"])),
                                         ("old_lifeline_number", "273-8255" in (o["after_hours"] or "") or "273-TALK" in (o["after_hours"] or "")),
                                         ("low_confidence", s.get("confidence") == "low")] if bad]
        offices.insert(0, o)
    couns = next((o for o in offices if o["office_type"] == "counseling_center"), None)
    if couns and couns["after_hours"] and couns["verification"] == "hand_verified":
        esc = {"source": "campus", "line": couns["after_hours"], "office": couns["name"]}
    elif couns and couns["phone"] and couns["verification"] == "hand_verified":
        esc = {"source": "campus_daytime", "line": couns["phone"], "office": couns["name"], "after_hours_fallback": "988"}
    elif couns and couns["verification"] in ("auto_scraped_needs_review", "agent_verified") and re.search(r"\d{3}\D*\d{4}", couns["after_hours"] or ""):
        # Not yet checked by a person: shown only after 988 and 911, labeled unverified.
        esc = {"source": "campus_agent_verified" if couns["verification"] == "agent_verified" else "campus_unverified", "line": couns["after_hours"], "office": couns["name"],
               "after_hours_fallback": "988", "emergency": "911", "show_after_national": True}
    else:
        esc = {"source": "temp", "line": TEMP["phone"], "office": TEMP["name"], "after_hours_fallback": "988", "emergency": "911"}
    rec = {**i, "university_id": uid, "offices": offices, "escalation": esc,
           "local_facilities": facilities(i["city"], i["state"])}
    libs.append(rec)
    for o in offices:
        flat.append({"university_id": uid, "unitid": i["unitid"], "institution": i["institution"], "state": i["state"],
                     "city": i["city"], **{k: (";".join(x) if isinstance(x, list) else x) for k, x in o.items()}})
        parts = [f"{o['name']}, {i['institution']} ({i['city']}, {i['state']})."]
        for lab, key in [("Phone", "phone"), ("After hours", "after_hours"), ("After-hours note", "after_hours_note"),
                         ("Other 24-hour lines", "other_24h_lines"), ("Hours", "hours"), ("Address", "address")]:
            if o[key]: parts.append(f"{lab}: {o[key]}.")
        if o["url"]: parts.append(f"Website: {o['url']}.")
        if o["verification"] == "agent_verified":
            parts.append(f"Checked by an AI agent on {o['verified_on']} at {o['source_url']}. Check before you go.")
        cards.append({"card_id": o["office_id"], "text": " ".join(parts),
                      "metadata": {"university_id": uid, "unitid": i["unitid"], "institution": i["institution"], "state": i["state"],
                                   "city": i["city"], "office_type": o["office_type"], "category_codes": o["category_codes"],
                                   "resource_type": o["resource_type"], "verification": o["verification"],
                                   "source_url": o["source_url"], "verified_on": o["verified_on"]}})

seen = set()
for r in libs:
    for n, f in enumerate(r["local_facilities"]):
        key = (f["name"], f["phone"])
        if key in seen: continue
        seen.add(key)
        cards.append({"card_id": f"fac_{slug(f['city'])}_{f['state'].lower()}_{n}",
                      "text": f"{f['name']}, community mental health provider in {f['city']}, {f['state']} {f['zip']}. Phone: {f['phone']}. "
                              f"Cost: {f['affordability_tier']}{', sliding fee scale' if f['sliding_fee_scale'] else ''}{', accepts Medicaid' if f['accepts_medicaid'] else ''}.",
                      "metadata": {"university_id": None, "state": f["state"], "city": f["city"], "office_type": "community_facility",
                                   "category_codes": ["WEL", "SUB", "HLT", "UNCLEAR"], "resource_type": "counseling_center",
                                   "verification": "unverified_extract", "source_url": "SAMHSA extract", "verified_on": None}})
for n in NATIONAL:
    bits = [f"Call {n['phone']}." if n["phone"] else "", f"{n['text']}." if n["text"] else "", f"Chat: {n['chat']}." if n["chat"] else "", n["notes"]]
    cards.append({"card_id": n["id"], "text": f"{n['name']}. " + " ".join(b for b in bits if b),
                  "metadata": {"university_id": "national", "state": "US", "city": None, "office_type": "national_line",
                               "category_codes": n["category_codes"], "resource_type": n["resource_type"], "verification": "hand_verified",
                               "source_url": n["source_url"], "verified_on": VERIFIED_ON}})

library = {"library_version": "0.3.0", "built_on": VERIFIED_ON, "taxonomy_version": TAX["version"],
           "scope": "1,941 degree-granting institutions in the 15 largest college cities of every state (up to 25 per city), national lines, and community facilities.",
           "verification_levels": {"hand_verified": "Read from the institution's own page on the date shown",
                                   "ipeds_directory": "From the federal IPEDS 2023-24 directory, reported by each institution",
                                   "agent_verified": "Re-read by an AI agent on the institution's own page (source_url) on verified_on, not yet confirmed by a person. Card shows both and check before you go. Campus line listed after 988 and 911",
                                   "auto_scraped_needs_review": "Read by scrape_counseling_v2.py with Nemotron, a person must confirm before use",
                                   "unverified_extract": "Prior-class SAMHSA extract, date unknown"},
           "national_lines": NATIONAL, "institutions": libs}
json.dump(library, open(OUT / "resources.json", "w"), indent=1, ensure_ascii=False)
with open(OUT / "resources_flat.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(flat[0].keys())); w.writeheader(); w.writerows(flat)
with open(OUT / "resource_cards.jsonl", "w") as fh:
    for c in cards: fh.write(json.dumps(c, ensure_ascii=False) + "\n")

esc_cfg = {
    "status": "Per-institution escalation lives in resources.json under escalation. Campus lines appear only where a person verified them. Every other institution shows 988 and 911 alone: the TEMP 555-01XX lines are demo placeholders and are never shown to a student (app/graph.py campus_escalation).",
    "crisis_template": ("It sounds like you are carrying something really heavy right now, and I want you to have support from a person. "
                        "You can call or text 988 any time, or chat at 988lifeline.org/chat, to reach the 988 Suicide & Crisis Lifeline, "
                        "free and confidential, 24/7. If you use ASL, call 988 from a videophone; for TTY, dial 711 then 988. "
                        "You can also text HOME to 741741. If you are in immediate danger, call 911. {campus_sentence}"),
    "reminder_line": "If you need to talk to someone now, call or text 988. If you are in immediate danger, call 911.",
    "campus_sentence": "You can also reach {office} at {line}.",
    "safety_template": ("I'm really glad you told me. What happened is not your fault. If you are in danger right now, call 911. "
                        "You can reach the RAINN National Sexual Assault Hotline at 800-656-4673, free and confidential, 24/7. {campus_sentence}"),
    "dv_template": "I'm really glad you told me. {fault_sentence}If you are in danger right now, call 911. You can reach the National Domestic Violence Hotline at 1-800-799-7233, or text START to 88788, free and confidential, 24/7. It helps with stalking and dating violence too. {campus_sentence}",
    "fault_sentence": "What happened is not your fault. ",
    # Sexual assault keeps RAINN (safety_template); stalking, dating and domestic violence get dv_template (app/crisis.py).
    "contacts_checked": {
        "988": "988lifeline.org, 2026-12-11: call or text 988, chat at chat.988lifeline.org (988lifeline.org/chat redirects there), videophone: call 988 with a VP number",
        "national_domestic_violence_hotline": "thehotline.org, 2026-12-11: 1-800-799-7233 (SAFE), text START to 88788",
        "rainn": "rainn.org pages via web search, 2026-12-11 (rainn.org refuses automated page fetches): 800-656-4673 (HOPE)",
    },
    "temp_contacts": [TEMP, {"name": "TEMP after-hours counseling line (demo placeholder)", "phone": "555-0101", "real": False},
                      {"name": "TEMP dean of students (demo placeholder)", "phone": "555-0102", "real": False}],
    "note": "555-0100 to 555-0199 are reserved for fiction and never ring a real person.",
}
json.dump(esc_cfg, open(OUT / "escalation_contacts.json", "w"), indent=1)

df = pd.DataFrame(flat)
print("institutions", len(libs), "offices", len(flat), "cards", len(cards), "verified flagships matched", len(verified))
print(df.verification.value_counts().to_dict())
print("escalation sources", pd.Series([r["escalation"]["source"] for r in libs]).value_counts().to_dict())
