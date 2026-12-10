"""Split after_hours into after_hours_phone / after_hours_note / other_24h_lines and add needs_person_check for PERSON_CHECK rows.
Usage: split_after_hours.py file.csv [--write]"""
import csv, re, sys

KEYPAD = {c: str(d) for d, cs in {2: "ABC", 3: "DEF", 4: "GHI", 5: "JKL", 6: "MNO", 7: "PQRS", 8: "TUV", 9: "WXYZ"}.items() for c in cs}
PHONE = re.compile(r"(?:\b1[\s.-]?)?\(?\b(\d{3})\)?[\s.-]*([A-Z0-9]{3})[\s.-]*([A-Z0-9]{4})\b(?:\s*\((\d{4}|\d{3}-\d{3}-\d{4})\))?")
PRESS = re.compile(r"\(?\b(?:press(?: or say)?|option|dial|ext\.?|x)\s*(\d)\)?", re.I)

# Rows whose after_hours is not a college counseling line, decided by hand (institution -> phone, note, other_24h_lines).
MANUAL = {
    "Bridgewater State University": ("", "No counseling after-hours line", "BSU Police 508-531-1212; BAMSI Crisis 508-580-0801; 988"),
    "Berklee College of Music": ("", "TELUS Health app, 24/7 (no phone listed)", "Public Safety 617-747-8888"),
    "Quinsigamond Community College": ("", "No counseling after-hours line", "ESP (Community Healthlink) 866-549-2142; MA Mental Health Hotline 866-903-3787; 988"),
    "Springfield Technical Community College": ("", "No counseling after-hours line", "Campus Police 911; BHN Mobile Crisis 413-733-6661; 988; Crisis Text Line 741741"),
    "American International College": ("", "No counseling after-hours line; page says call 988 outside business hours", "Campus Police; 911; 988"),
    "The New England Conservatory of Music": ("", "No counseling after-hours line", "MA Behavioral Health Help Line 833-773-2445; 988"),
    "Ivy Tech Community College": ("", "", "988"),
    "Houston Community College": ("", "No counseling after-hours line", "National Domestic Violence Hotline 800-799-7233; Hope Alliance Crisis Hotline 800-460-7233"),
    "Los Angeles City College": ("", "", "LACC Sheriff's Office 323-953-2911; 988; LA County Help Line 800-854-7771"),
    "City College of San Francisco": ("", "", "415-647-7273 (likely SF community crisis line, unconfirmed)"),
    "Trident Technical College": ("", "", "843-574-6911 (likely Public Safety, unconfirmed)"),
}
# Rows a person must confirm, decided by hand. Queue rows the check agent marked already carry the flag from merge_checked.py.
# CU Denver and MSU Denver list 303-615-9911, the shared Auraria 24/7 crisis line; neither page names who runs it (2026-12-10).
# Des Moines Area Community College: counseling phone still equals the main switchboard after the agent check (2026-12-10).
PERSON_CHECK = {"Emerson College", "Boston College", "Amherst College", "Wellesley College", "Lawrence Memorial Hospital School of Nursing",
                "Benjamin Franklin Cummings Institute of Technology", "Northeastern University Professional Programs",
                "University of Colorado Denver/Anschutz Medical Campus", "Metropolitan State University of Denver",
                "Des Moines Area Community College"}


def digits(m):
    tail = m.group(4) if m.group(4) and len(m.group(4)) == 4 else m.group(3)
    return "".join(KEYPAD.get(c, c) for c in m.group(1) + m.group(2) + tail)


def split(text):
    t = (text or "").strip()
    m = PHONE.search(t)
    if not m:
        return "", t, ""
    phone = digits(m)
    rest = t[:m.start()] + t[m.end():]
    p = PRESS.search(rest)
    if p:
        kind = "ext" if re.match(r"\(?(ext|x)", p.group(0), re.I) else "press"
        phone += f" {kind} {p.group(1)}"
        rest = rest[:p.start()] + rest[p.end():]
    note = re.sub(r"\(\s*\)", "", rest)
    note = re.sub(r"\s*,\s*,", ",", note)
    note = re.sub(r"\s+,", ",", note)
    note = re.sub(r"^[\s,;:()-]+|[\s,;:(-]+$", "", note).strip()
    if note.count("(") != note.count(")"):
        note = note.replace("(", "").replace(")", "")
    return phone, note, ""


def _selfcheck():
    assert split("(413) 545-HELP (4357)") == ("4135454357", "", "")
    assert split("617-552-3310, ext. 2 (Psychological Emergency Clinician)") == ("6175523310 ext 2", "Psychological Emergency Clinician", "")
    assert split("844-BTR-MYND (844-287-6963)")[0] == "8442876963"
    assert split("(617) 989-4390 (Option 2)") == ("6179894390 press 2", "", "")
    assert split("508-793-7678, option 2 (Uwill), after hours") == ("5087937678 press 2", "Uwill, after hours", "")
    assert split("TimelyCare app, 24/7") == ("", "TimelyCare app, 24/7", "")
    assert split("1-844-287-6963 (BetterMynd), 24/7")[0] == "8442876963"


_selfcheck()

if __name__ == "__main__":
    path, write = sys.argv[1], "--write" in sys.argv
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        ah = r.pop("after_hours")
        r["after_hours_phone"], r["after_hours_note"], r["other_24h_lines"] = MANUAL.get(r["institution"]) or split(ah)
        flags = [f for f in r["review_flags"].split(";") if f]
        if r["institution"] in PERSON_CHECK:
            if "needs_person_check" not in flags: flags.append("needs_person_check")
        r["review_flags"] = ";".join(flags)
        if not write and ah:
            print(f"{r['institution'][:38]:38} | {ah[:60]:60} -> {r['after_hours_phone']} | {r['after_hours_note'][:50]} | {r['other_24h_lines'][:40]}")
    if write:
        cols = list(rows[0].keys())
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(rows)
        print(path, len(rows), "rows; needs_person_check:", sum("needs_person_check" in r["review_flags"] for r in rows))
