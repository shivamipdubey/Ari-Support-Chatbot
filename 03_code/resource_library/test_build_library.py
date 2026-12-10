"""Runs build_library.py on a small fixture and checks how --reviewed rows load."""
import csv, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
NAMES = {1: "Alpha College", 2: "Beta University", 3: "Gamma College"}


def _inst(unitid, name):
    return {"unitid": unitid, "institution": name, "state": "MA", "city": "Boston", "address": "1 Main St", "zip": "02115",
            "main_phone": "617-555-0000", "website": "https://example.edu", "enrollment_total_2023": 100}


def _csv(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


def _row(name, ok, phone, flags="", src="https://x.edu/counseling"):
    return {"state": "MA", "city": "Boston", "institution": name, "office": f"{name} Counseling", "phone": "6175552000",
            "page_url": "", "main_switchboard": "617-555-0000", "reviewed_ok": ok, "source_checked": src,
            "checked_on": "2026-12-10", "review_flags": flags, "after_hours_phone": phone,
            "after_hours_note": "24/7", "other_24h_lines": "Campus Police 617-555-9111"}


def _build(tmp_path):
    (tmp_path / "inst.json").write_text(json.dumps([_inst(u, n) for u, n in NAMES.items()]))
    (tmp_path / "samhsa.csv").write_text("facility_name,city,state,zip,phone,affordability_tier,sliding_fee_scale,accepts_medicaid\n")
    _csv(tmp_path / "scraped.csv", [{"unitid": "1", "status": "found", "office_name": "Old scraped office", "page_url": "https://a.edu/old",
                                     "phone": "617-555-1111", "after_hours": "617-555-1112", "scraped_on": "2026-12-01"}])
    _csv(tmp_path / "ma.csv", [_row("Alpha College", "fixed", "6175552001 press 2", src="https://a.edu/counseling"),
                               _row("Beta University", "unresolved", "6175553001"),
                               _row("Gamma College", "yes", "6175554001", flags="needs_person_check")])
    _csv(tmp_path / "queue.csv", [_row("Gamma College", "yes", "6175554001")])  # later file, no flag: flag must stick
    out = tmp_path / "out"
    subprocess.run([sys.executable, str(HERE / "build_library.py"), "--institutions", str(tmp_path / "inst.json"),
                    "--raw-glob", str(tmp_path / "none*.json"), "--samhsa", str(tmp_path / "samhsa.csv"),
                    "--scraped", str(tmp_path / "scraped.csv"), "--reviewed", str(tmp_path / "ma.csv"), str(tmp_path / "queue.csv"),
                    "--taxonomy", str(HERE / "taxonomy.json"), "--out", str(out)], check=True, capture_output=True)
    lib = {i["unitid"]: i for i in json.load(open(out / "resources.json"))["institutions"]}
    cards = [json.loads(l) for l in open(out / "resource_cards.jsonl")]
    return lib, cards


def _couns(inst):
    return [o for o in inst["offices"] if o["office_type"] == "counseling_center"]


def test_reviewed_rows(tmp_path):
    lib, cards = _build(tmp_path)

    # yes/fixed without the flag: agent_verified, beats the scraped row, split fields kept
    [alpha] = _couns(lib[1])
    assert alpha["verification"] == "agent_verified" and alpha["after_hours"] == "6175552001 press 2"
    assert alpha["after_hours_note"] == "24/7" and alpha["other_24h_lines"] == "Campus Police 617-555-9111"
    assert alpha["source_url"] == "https://a.edu/counseling" and alpha["verified_on"] == "2026-12-10"

    # card shows source_checked URL and checked_on date
    card = next(c for c in cards if c["card_id"] == alpha["office_id"])
    assert "https://a.edu/counseling" in card["text"] and "2026-12-10" in card["text"] and "Check before you go" in card["text"]

    # 988 and 911 stay first: campus line only after national lines
    esc = lib[1]["escalation"]
    assert esc["source"] == "campus_agent_verified" and esc["show_after_national"]
    assert esc["after_hours_fallback"] == "988" and esc["emergency"] == "911"

    # unresolved rows never load
    assert not _couns(lib[2]) and lib[2]["escalation"]["source"] == "temp"

    # needs_person_check from any file sticks: loads as auto_scraped_needs_review, one counseling office only
    gamma = _couns(lib[3])
    assert len(gamma) == 1 and gamma[0]["verification"] == "auto_scraped_needs_review"
    assert "needs_person_check" in gamma[0]["flags"] and lib[3]["escalation"]["source"] == "campus_unverified"
