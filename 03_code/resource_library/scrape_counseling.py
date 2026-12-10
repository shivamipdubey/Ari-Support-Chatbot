"""Find the counseling center page, phone, and after-hours line for every institution.

Run this on a machine with open internet (your laptop, or Claude Code locally). The cloud
session that built this library could reach only a few sites, so it verified 50 flagships
by hand and left the other 1,891 institutions for this script.

  pip install requests beautifulsoup4
  python scrape_counseling.py --institutions ../directory/institutions.json --out counseling_scraped.csv

Behavior:
- Reads robots.txt and skips any site that disallows the page.
- One request per second per site, 10 second timeout, at most 6 pages per site.
- Starts at the homepage, follows links whose text or URL mentions counseling, CAPS,
  mental health, wellness, wellbeing, or health center, then tries common paths.
- Extracts US phone numbers and keeps the context words around each one, then labels
  the number as main, after_hours (24/7, after hours, crisis, on-call, urgent), or other.
- Resumes from the output file, so a stopped run continues where it left off.
- Every row is marked needs_review. A person must open page_url and confirm before
  build_library.py promotes the row to hand_verified.
"""
import argparse, csv, json, re, time
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib import robotparser

KEYWORDS = ["counsel", "caps", "mental-health", "mental health", "wellness", "wellbeing", "well-being", "health center",
            "health-services", "psychological"]
COMMON_PATHS = ["/counseling", "/counseling-center", "/caps", "/health/counseling", "/student-life/counseling",
                "/studentaffairs/counseling", "/wellness", "/health-wellness"]
PHONE = re.compile(r"(?:\+?1[\s.-]?)?\(?([2-9]\d{2})\)?[\s.-]?(\d{3})[\s.-]?(\d{4})")
AFTER = re.compile(r"24/7|24-hour|24 hour|after[- ]hours|crisis|on[- ]call|urgent|emergency|press \d", re.I)
UA = "Group2-StudentSupport-ResearchBot/0.1 (Northeastern AAI6660 class project)"


def get(session, url, rp_cache, delay):
    host = urlparse(url).netloc
    rp = rp_cache.get(host)
    if rp is None:
        rp = robotparser.RobotFileParser()
        try:
            rp.set_url(f"{urlparse(url).scheme}://{host}/robots.txt"); rp.read()
        except Exception:
            rp = None
        rp_cache[host] = rp or False
    if rp and not rp.can_fetch(UA, url):
        return None, "robots_disallow"
    time.sleep(delay)
    try:
        r = session.get(url, timeout=10, headers={"User-Agent": UA}, allow_redirects=True)
        if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
            return None, f"http_{r.status_code}"
        return r, None
    except Exception as e:
        return None, type(e).__name__


def extract(html, base_url):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    text = " ".join(soup.get_text(" ").split())
    title = (soup.title.string or "").strip() if soup.title else ""
    phones = []
    for m in PHONE.finditer(text):
        num = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        ctx = text[max(0, m.start() - 90): m.end() + 60]
        start = max(text.rfind(". ", 0, m.start()), m.start() - 120)
        end = text.find(". ", m.end())
        sentence = text[max(0, start): end if end != -1 else m.end() + 60]
        kind = "after_hours" if AFTER.search(sentence) else ("main" if re.search(r"counsel|caps|appointment|front desk|call us", ctx, re.I) else "other")
        phones.append({"number": num, "kind": kind, "context": ctx})
    links = []
    for a_tag in soup.find_all("a", href=True):
        label = (a_tag.get_text(" ") + " " + a_tag["href"]).lower()
        if any(k in label for k in KEYWORDS):
            u = urljoin(base_url, a_tag["href"]).split("#")[0]
            if urlparse(u).scheme in ("http", "https"):
                links.append(u)
    return {"title": title, "phones": phones, "links": list(dict.fromkeys(links)), "is_counseling": bool(re.search(r"counsel|caps|psycholog|mental health", title + " " + text[:600], re.I))}


def score(page):
    return (2 if page["is_counseling"] else 0) + sum(1 for p in page["phones"] if p["kind"] != "other")


def scan(session, inst, delay, max_pages=6):
    home = inst.get("website")
    if not home:
        return {"status": "no_website"}
    rp_cache, seen, queue, best = {}, set(), [home] + [urljoin(home, p) for p in COMMON_PATHS], None
    site = urlparse(home).netloc.replace("www.", "")
    while queue and len(seen) < max_pages:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        r, err = get(session, url, rp_cache, delay)
        if err:
            continue
        page = extract(r.text, r.url)
        page["url"] = r.url
        if page["is_counseling"] and (best is None or score(page) > score(best)):
            best = page
        for l in page["links"]:
            if site in urlparse(l).netloc and l not in seen:
                queue.insert(0, l)
    if not best:
        return {"status": "not_found", "pages_tried": len(seen)}
    main = next((p for p in best["phones"] if p["kind"] == "main"), None) or next((p for p in best["phones"] if p["kind"] != "after_hours"), None)
    after = next((p for p in best["phones"] if p["kind"] == "after_hours"), None)
    return {"status": "found", "page_url": best["url"], "office_name": best["title"][:120],
            "phone": main["number"] if main else "", "phone_context": main["context"] if main else "",
            "after_hours": after["number"] if after else "", "after_hours_context": after["context"] if after else "",
            "pages_tried": len(seen)}


def main():
    import requests
    ap = argparse.ArgumentParser()
    ap.add_argument("--institutions", required=True)
    ap.add_argument("--out", default="counseling_scraped.csv")
    ap.add_argument("--delay", type=float, default=1.0)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    inst = json.load(open(a.institutions))
    done = set()
    out = Path(a.out)
    fields = ["unitid", "institution", "state", "city", "status", "page_url", "office_name", "phone", "phone_context",
              "after_hours", "after_hours_context", "pages_tried", "scraped_on", "needs_review"]
    if out.exists():
        done = {int(r["unitid"]) for r in csv.DictReader(open(out))}
    fh = open(out, "a", newline=""); w = csv.DictWriter(fh, fieldnames=fields)
    if not done:
        w.writeheader()
    s = requests.Session()
    todo = [i for i in inst if i["unitid"] not in done][: a.limit or None]
    for n, i in enumerate(todo, 1):
        res = scan(s, i, a.delay)
        w.writerow({"unitid": i["unitid"], "institution": i["institution"], "state": i["state"], "city": i["city"],
                    "scraped_on": date.today().isoformat(), "needs_review": True, **{k: res.get(k, "") for k in fields if k in res}})
        fh.flush()
        if n % 25 == 0:
            print(f"{n}/{len(todo)} done")
    fh.close()


if __name__ == "__main__":
    main()
