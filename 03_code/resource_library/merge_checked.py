"""Merge agent check results into a review CSV. Usage: merge_checked.py in.csv out.csv prefix nbatches"""
import csv, json, re, sys
from pathlib import Path

src, dst, prefix, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
S = Path(__file__).parent
rows = list(csv.DictReader(open(src)))
res = {r["row_id"]: r for b in range(n) for r in json.load(open(S / f"{prefix}_out_{b}.json"))}
if prefix == "q":  # retry pass for rate-limited rows overrides the first pass
    res.update({r["row_id"]: r for f in sorted(S.glob("r_out_*.json")) for r in json.load(open(f))})
d = lambda x: re.sub(r"\D", "", x or "")[-10:]
OLD = re.compile(r"273[\W_]*8255|273[\W_]*TALK", re.I)

for i, row in enumerate(rows):
    r = res.get(i)
    if r is None:
        row.update(source_checked="", checked_on="", review_notes="not checked", review_flags="")
        continue
    orig_phone, orig_ah = row["phone"], row["after_hours"]
    if r["reviewed_ok"] != "unresolved":  # unresolved rows keep their original values
        for k in ("office", "phone", "after_hours"):
            row[k] = r[k]
    row["reviewed_ok"] = r["reviewed_ok"]
    row["source_checked"] = r["source_checked"]
    row["checked_on"] = "2026-12-10"
    row["review_notes"] = r.get("changes", "")
    flags = []
    same = lambda p: d(p) and d(p) == d(row["main_switchboard"])
    if same(row["phone"]): flags.append("counseling_equals_switchboard")
    elif same(orig_phone): flags.append("counseling_equals_switchboard(fixed)")
    if any(OLD.search(x or "") for x in (row["phone"], row["after_hours"])): flags.append("old_lifeline_1-800-273-8255")
    elif OLD.search(orig_ah or "") or OLD.search(r.get("changes", "")): flags.append("old_lifeline_1-800-273-8255(on_page_or_fixed)")
    if r.get("needs_person_check"): flags.append("needs_person_check")
    row["review_flags"] = ";".join(flags)

with open(dst, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

from collections import Counter
print(Counter(r["reviewed_ok"] for r in rows), "flagged:", sum(bool(r["review_flags"]) for r in rows))
