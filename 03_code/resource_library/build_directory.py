"""Build the national institution directory from IPEDS 2023-24 (NCES).

Selection: degree-granting, open, 100+ students, in the 50 states. Per state, the 15
cities with the most enrolled students. Per city, up to 25 institutions by enrollment.

Inputs: HD2023.csv (directory) and DRVEF2023.csv (enrollment) from IPEDS.
Output: institutions.csv, institutions.json
"""
import json, sys
from pathlib import Path
import pandas as pd

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "out"); OUT.mkdir(exist_ok=True, parents=True)
CITIES_PER_STATE, PER_CITY, MIN_ENR = 15, 25, 100
STATES = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
SECTOR = {1: "Public 4-year", 2: "Private nonprofit 4-year", 3: "Private for-profit 4-year",
          4: "Public 2-year", 5: "Private nonprofit 2-year", 6: "Private for-profit 2-year",
          7: "Public under 2-year", 8: "Private nonprofit under 2-year", 9: "Private for-profit under 2-year"}

def url(u):
    u = str(u).strip()
    if u in ("", "nan", "-1", "-2", "."):
        return None
    return u if u.startswith("http") else "https://" + u

def phone(p):
    p = "".join(ch for ch in str(p) if ch.isdigit())
    if len(p) >= 10:
        return f"{p[:3]}-{p[3:6]}-{p[6:10]}" + (f" ext {p[10:]}" if len(p) > 10 else "")
    return None

hd = pd.read_csv(SRC / "HD2023.csv", encoding="latin1", low_memory=False)
ef = pd.read_csv(SRC / "DRVEF2023.csv", encoding="latin1", usecols=["UNITID", "ENRTOT"])
d = hd.merge(ef, on="UNITID", how="left")
d = d[d.STABBR.isin(STATES) & (d.DEGGRANT == 1) & (d.CLOSEDAT.astype(str).str.strip() == "-2")
      & (d.SECTOR > 0) & (d.ENRTOT.fillna(0) >= MIN_ENR)].copy()
d["CITY"] = d.CITY.str.strip().str.title()

city = d.groupby(["STABBR", "CITY"]).agg(enr=("ENRTOT", "sum")).reset_index()
city["city_rank"] = city.groupby("STABBR")["enr"].rank(ascending=False, method="first").astype(int)
city = city[city.city_rank <= CITIES_PER_STATE]
s = d.merge(city[["STABBR", "CITY", "city_rank"]], on=["STABBR", "CITY"])
s["rank_in_city"] = s.groupby(["STABBR", "CITY"])["ENRTOT"].rank(ascending=False, method="first").astype(int)
s = s[s.rank_in_city <= PER_CITY].sort_values(["STABBR", "city_rank", "rank_in_city"])

rows = []
for r in s.itertuples():
    rows.append({
        "unitid": int(r.UNITID), "institution": r.INSTNM.strip(), "alias": (str(r.IALIAS).strip() or None) if str(r.IALIAS).strip() not in ("", "nan", " ") else None,
        "state": r.STABBR, "city": r.CITY, "city_rank_in_state": int(r.city_rank), "rank_in_city": int(r.rank_in_city),
        "address": str(r.ADDR).strip(), "zip": str(r.ZIP).strip(), "main_phone": phone(r.GENTELE),
        "website": url(r.WEBADDR), "admissions_url": url(r.ADMINURL), "financial_aid_url": url(r.FAIDURL),
        "disability_services_url": url(r.DISAURL), "veterans_url": url(r.VETURL),
        "sector": SECTOR.get(int(r.SECTOR)), "enrollment_total_2023": int(r.ENRTOT) if pd.notna(r.ENRTOT) else None,
        "hbcu": int(r.HBCU) == 1, "tribal": int(r.TRIBAL) == 1,
        "source": "IPEDS 2023-24 Institutional Characteristics (HD2023) and 12-month enrollment (DRVEF2023), NCES",
    })
pd.DataFrame(rows).to_csv(OUT / "institutions.csv", index=False)
json.dump(rows, open(OUT / "institutions.json", "w"), indent=1)
df = pd.DataFrame(rows)
print("institutions", len(df), "cities", df.groupby(["state", "city"]).ngroups, "states", df.state.nunique())
print("with phone", df.main_phone.notna().sum(), "with fin aid url", df.financial_aid_url.notna().sum(),
      "with disability url", df.disability_services_url.notna().sum())
