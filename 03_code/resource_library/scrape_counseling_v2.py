"""Counseling scraper v2: finds each institution's counseling page and reads it with an LLM.

Why v2: the v1 test found 7 of 20 and 3 of those 7 were wrong pages (an admissions
counselor, a mental-health degree program, a blog post). v1 only followed homepage
links. Big university sites hide counseling several clicks deep, block plain
scripts, or build pages with JavaScript.

No extra accounts or keys: the only key is NVIDIA_API_KEY, already in .env. Web search keys
(Serper, Tavily, Brave) are optional and off by default.

What v2 does per institution:
1. Candidate pages from four sources, best first:
   a. Web search, only when b to d find no strong page: Serper (SERPER_API_KEY, 2,500 free
      queries at signup, no card), Tavily (TAVILY_API_KEY, 1,000 free a month, no card), or
      Brave (BRAVE_API_KEY, paid since February 2026). Optional.
   b. The site's sitemaps (robots.txt Sitemap lines, /sitemap.xml, /sitemap_index.xml),
      filtered to URLs that mention counseling, CAPS, mental health, or wellness.
   c. Links on the homepage and on the student life or health pages it links to.
   d. Common paths (/counseling, /caps, /counseling-center, ...).
2. Scores each candidate by URL and title words and rejects admissions, degree program,
   blog, news, and course pages.
3. Fetches the top 3 with a browser-like client. If the page is blocked or empty and
   Playwright is installed, renders it in headless Chromium.
4. Sends the page text to Nemotron (NVIDIA_API_KEY) with a strict JSON prompt: is this a
   student counseling service page, office name, main phone, after-hours or crisis line,
   address, hours. Without a key it falls back to the v1 regex rules.
5. Writes one row per institution with status found, no_counseling_page, blocked,
   no_website, or not_found, plus confidence. Every row keeps needs_review=True.

Time: about 2 to 3 hours for all 1,891, set by the 40 requests per minute model limit
(about 2 model calls per college). Run one state first with --state.

Install:  pip install requests beautifulsoup4 openai   (optional: pip install playwright && playwright install chromium)
Run:      python scrape_counseling_v2.py --institutions ../../04_data/resource_library/directory/institutions.json \
              --out counseling_scraped_v2.csv --workers 8 --limit 20
"""
from __future__ import annotations

import argparse, csv, gzip, io, json, os, re, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib import robotparser

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36 Group2-StudentSupport-Research")
POS = re.compile(r"counsel|caps\b|/caps|mental[-_ ]?health|psycholog|wellness|well-being|wellbeing|health[-_ ]?(center|services)", re.I)
STRONG = re.compile(r"counseling[-_ ]?(center|services)|/caps|psychological[-_ ]services|counseling-and|mental[-_ ]health[-_ ]services", re.I)
NEG = re.compile(r"admission|admit|apply|degree|program|major|course|catalog|curriculum|faculty|blog|news|story|event|"
                 r"article|press|magazine|career[-_ ]counsel|academic[-_ ]counsel|financial|alumni|athletic|job|employ|"
                 r"school-counsel|counselor-education|counseling-psychology-(ms|phd|ma)|online-degree|certificate|"
                 r"career-guide|/become/|/difference/|worker|nursing|workforce|training|capstone|booklet|to-host|to-open|"
                 r"research|lab/|clinic-for|counseling-clinic|psychology/?$|behavioral-health/psychology|"
                 r"/faq/|our-work|policy|arctic|futures|/images?/|hosts?-|-fair|-(19|20)\d\d-|commencement|icampus", re.I)
FILE_EXT = re.compile(r"\.(pdf|docx?|pptx?|xlsx?|jpe?g|png|gif|svg|webp|ico|css|js|zip|mp4|mp3)(\?|$)", re.I)
SUBDOMAIN_GUESSES = ["counseling", "caps", "counselingcenter", "counselingservices", "wellness", "health"]
COMMON = ["/counseling", "/counseling-center", "/counseling-services", "/caps", "/health/counseling",
          "/student-life/counseling", "/studentlife/counseling", "/student-affairs/counseling", "/wellness", "/health-wellness"]
PHONE = re.compile(r"(?:\+?1[\s.-]?)?\(?([2-9]\d{2})\)?[\s.-]?(\d{3})[\s.-]?(\d{4})")

LLM_PROMPT = """You read text from one page of a US college website.
Decide if the page belongs to the college's own counseling or mental health service for students
(a counseling center, CAPS, student health with counseling, or a contracted 24/7 student support line).
A degree program, admissions counselor, academic advisor, career counselor, or blog article is NOT a counseling service.
Copy phone numbers exactly as written. Use null when the page does not state a value.
Return ONLY JSON:
{"is_student_counseling_page": true or false,
 "office_name": string or null,
 "main_phone": string or null,
 "after_hours_phone": string or null,
 "after_hours_note": short text on how to reach after-hours or crisis help, or null,
 "address": string or null,
 "hours": string or null,
 "confidence": "high" | "medium" | "low"}"""


class HostLimiter:
    """At most one request per `gap` seconds to each host."""
    def __init__(self, gap=1.0):
        self.gap, self.lock, self.next = gap, threading.Lock(), {}

    def wait(self, host):
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next.get(host, 0))
            self.next[host] = t + self.gap
        if t > now:
            time.sleep(t - now)


class Rate:
    def __init__(self, rpm):
        self.gap, self.lock, self.next = 60.0 / rpm, threading.Lock(), 0.0

    def wait(self):
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next)
            self.next = t + self.gap
        if t > now:
            time.sleep(t - now)


class Fetcher:
    """Fetches pages with a plain HTTP client, a browser, or both.

    browser_mode:
      "auto"   plain client first, browser when a page is blocked, empty, or built by JavaScript (default)
      "always" every web page opens in the browser, like a person clicking through the site
      "off"    plain client only
    headed=True shows real browser windows instead of running in the background.
    channel="chrome" uses your installed Google Chrome instead of Playwright's Chromium.
    Each worker thread gets its own browser, opened once and reused for every page.
    """
    def __init__(self, session=None, use_browser=True, browser_mode="auto", headed=False, channel=None):
        import requests
        self.s = session or requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                               "Accept-Language": "en-US,en;q=0.9"})
        self.hosts = HostLimiter(1.0)
        self.robots, self.rlock = {}, threading.Lock()
        self.mode = "off" if not (use_browser and _playwright_ok()) else browser_mode
        self.headed, self.channel = headed, channel
        self._local = threading.local()
        self._all, self._all_lock = [], threading.Lock()

    def allowed(self, url):
        host = urlparse(url).netloc
        with self.rlock:
            rp = self.robots.get(host)
        if rp is None:
            rp = robotparser.RobotFileParser()
            try:
                self.hosts.wait(host)
                r = self.s.get(f"{urlparse(url).scheme}://{host}/robots.txt", timeout=10)
                rp.parse(r.text.splitlines() if r.status_code == 200 else [])
            except Exception:
                rp.parse([])
            with self.rlock:
                self.robots[host] = rp
        return rp.can_fetch(UA, url)

    def sitemaps_from_robots(self, home):
        host = urlparse(home).netloc
        rp = self.robots.get(host)
        try:
            return list(rp.site_maps() or []) if rp else []
        except Exception:
            return []

    def get(self, url, timeout=12):
        if not self.allowed(url):
            return None, "robots_disallow"
        is_xml = url.endswith((".xml", ".xml.gz"))
        if self.mode == "always" and not is_xml:
            self.hosts.wait(urlparse(url).netloc)
            html = self.render(url)
            if html:
                return html, None
            try:  # browser failed: try the plain client once before giving up
                r = self.s.get(url, timeout=timeout, allow_redirects=True)
                if r.status_code == 200 and "html" in r.headers.get("content-type", ""):
                    return r.text, None
                return None, f"browser_failed_http_{r.status_code}"
            except Exception as e:
                return None, f"browser_failed_{type(e).__name__}"
        self.hosts.wait(urlparse(url).netloc)
        try:
            r = self.s.get(url, timeout=timeout, allow_redirects=True)
        except Exception as e:
            html = self.render(url) if not is_xml else None
            return (html, None) if html else (None, type(e).__name__)
        if r.status_code == 429:  # the site asked us to slow down: wait, slow this host, retry once
            self.hosts.gap = max(self.hosts.gap, 2.0)
            time.sleep(15)
            try:
                r = self.s.get(url, timeout=timeout, allow_redirects=True)
            except Exception as e:
                return None, type(e).__name__
        ctype = r.headers.get("content-type", "")
        thin = r.status_code == 200 and "html" in ctype and (len(r.text) < 800 or _looks_js_only(r.text))
        if not is_xml and (r.status_code in (403, 406, 429, 503) or thin):
            html = self.render(url)
            if html:
                return html, None
            if r.status_code != 200:
                return None, f"blocked_{r.status_code}"
        if r.status_code != 200:
            return None, f"http_{r.status_code}"
        if url.endswith(".gz"):
            try:
                return gzip.decompress(r.content).decode("utf-8", "ignore"), None
            except Exception:
                return None, "bad_gzip"
        if "html" in ctype or "xml" in ctype or ctype == "":
            return r.text, None
        return None, f"type_{ctype[:20]}"

    def _page(self):
        pg = getattr(self._local, "page", None)
        if pg is not None:
            return pg
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        kw = {"headless": not self.headed}
        if self.channel:
            kw["channel"] = self.channel
        browser = pw.chromium.launch(**kw)
        ctx = browser.new_context(user_agent=None if self.channel else UA, viewport={"width": 1280, "height": 900}, locale="en-US")
        pg = ctx.new_page()
        self._local.pw, self._local.browser, self._local.page = pw, browser, pg
        with self._all_lock:
            self._all.append((pw, browser))
        return pg

    def render(self, url):
        if self.mode == "off":
            return None
        try:
            pg = self._page()
            pg.goto(url, timeout=25000, wait_until="domcontentloaded")
            try:
                pg.wait_for_load_state("networkidle", timeout=6000)
            except Exception:
                pass
            # Hidden menus are already in the page HTML. Only open <details> blocks. No clicks,
            # since a click on a menu button can navigate away and lose the page.
            pg.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = true)")
            return pg.content()
        except Exception:
            self._local.page = None  # a crashed tab gets a fresh one next time
            return None

    def close(self):
        with self._all_lock:
            for pw, browser in self._all:
                try:
                    browser.close(); pw.stop()
                except Exception:
                    pass
            self._all.clear()


def _looks_js_only(html):
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S | re.I)
    return len(re.sub(r"<[^>]+>", " ", body).split()) < 60 and ("__NEXT_DATA__" in html or "id=\"root\"" in html or "id=\"app\"" in html or "<noscript" in html)


def _playwright_ok():
    try:
        import playwright  # noqa: F401
        return True
    except Exception:
        return False


def page_text(html):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
    links = [(a.get_text(" ", strip=True), a["href"]) for a in soup.find_all("a", href=True)]
    for t in soup(["script", "style", "noscript", "svg"]):
        t.decompose()
    main = soup.find("main") or soup.body or soup
    text = " ".join(main.get_text(" ").split())
    footer = soup.find("footer")
    if footer:
        text += " FOOTER: " + " ".join(footer.get_text(" ").split())[:800]
    return title, text, links


def score_url(url, title=""):
    s = 0
    u = url.lower()
    if STRONG.search(u) or STRONG.search(title):
        s += 5
    if POS.search(u):
        s += 2
    if POS.search(title):
        s += 2
    if NEG.search(u) or NEG.search(title):
        s -= 6
    s -= u.count("/") * 0.2  # prefer shallow landing pages
    return s


def same_site(url, home):
    a = urlparse(url).netloc.lower().removeprefix("www.")
    b = urlparse(home).netloc.lower().removeprefix("www.")
    root = ".".join(b.split(".")[-2:])
    return a == b or a.endswith("." + root)


def sitemap_candidates(f: Fetcher, home, max_maps=12, max_urls=40000):
    f.allowed(home)  # loads robots.txt
    queue = f.sitemaps_from_robots(home) + [urljoin(home, "/sitemap.xml"), urljoin(home, "/sitemap_index.xml")]
    seen, hits = set(), []
    while queue and len(seen) < max_maps:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        xml, err = f.get(sm)
        if not xml:
            continue
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)[:max_urls]
        for loc in locs:
            if loc.endswith((".xml", ".xml.gz")):
                if POS.search(loc) or "page" in loc or len(seen) < 4:
                    queue.append(loc)
            elif POS.search(loc) and not NEG.search(loc):
                hits.append(loc)
    return hits


def search_candidates(session, domain, key_env=os.environ):
    """Site-restricted web search. Uses the first key found: Serper, Tavily, then Brave.
    Serper: 2,500 free queries at signup, no card. Tavily: 1,000 free credits a month, no card."""
    q = f"site:{domain} counseling center"
    try:
        if key_env.get("SERPER_API_KEY"):
            r = session.post("https://google.serper.dev/search", json={"q": q, "num": 8},
                             headers={"X-API-KEY": key_env["SERPER_API_KEY"], "Content-Type": "application/json"}, timeout=10)
            return [x["link"] for x in r.json().get("organic", [])] if r.status_code == 200 else []
        if key_env.get("TAVILY_API_KEY"):
            r = session.post("https://api.tavily.com/search",
                             json={"query": "counseling center student mental health", "max_results": 8, "include_domains": [domain]},
                             headers={"Authorization": f"Bearer {key_env['TAVILY_API_KEY']}", "Content-Type": "application/json"}, timeout=15)
            return [x["url"] for x in r.json().get("results", [])] if r.status_code == 200 else []
        if key_env.get("BRAVE_API_KEY"):
            r = session.get("https://api.search.brave.com/res/v1/web/search", params={"q": q, "count": 8},
                            headers={"X-Subscription-Token": key_env["BRAVE_API_KEY"], "Accept": "application/json"}, timeout=10)
            return [x["url"] for x in r.json().get("web", {}).get("results", [])] if r.status_code == 200 else []
    except Exception:
        return []
    return []


SEARCH_ON = any(os.environ.get(k) for k in ("SERPER_API_KEY", "TAVILY_API_KEY", "BRAVE_API_KEY"))
SEARCH_USED = [0]


def llm_extract(client, model, rate, text, title, url):
    rate.wait()
    msg = f"URL: {url}\nTITLE: {title}\nPAGE TEXT:\n{text[:6000]}"
    r = client.chat.completions.create(model=model, temperature=0, max_tokens=500, timeout=45,
                                       messages=[{"role": "system", "content": LLM_PROMPT}, {"role": "user", "content": msg}],
                                       extra_body={"chat_template_kwargs": {"enable_thinking": False}})
    t = re.sub(r"<think>.*?</think>", "", r.choices[0].message.content or "", flags=re.S)
    i, j = t.find("{"), t.rfind("}")
    return json.loads(t[i:j + 1])


def regex_extract(text, title):
    is_page = bool(re.search(r"counsel|caps|psycholog|mental health", title + " " + text[:800], re.I)) and not NEG.search(title)
    main = after = None
    for m in PHONE.finditer(text):
        num = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        start = max(text.rfind(". ", 0, m.start()), m.start() - 120)
        end = text.find(". ", m.end())
        sentence = text[max(0, start): end if end != -1 else m.end() + 60]
        if re.search(r"24/7|24-hour|24 hour|after[- ]hours|crisis|on[- ]call|press \d", sentence, re.I):
            after = after or num
        elif re.search(r"counsel|caps|appointment|schedule|front desk|call|phone", sentence, re.I):
            main = main or num
    return {"is_student_counseling_page": is_page, "office_name": title[:120] or None, "main_phone": main,
            "after_hours_phone": after, "after_hours_note": None, "address": None, "hours": None, "confidence": "low"}


LINK_PROMPT = """You help find a US college's student counseling or mental health service on its website.
You get a numbered list of links (text and URL) from one page. Pick the links most likely to lead to the
counseling center, CAPS, student health and wellness, mental health support, or a student support or
student life page that would contain them. Never pick admissions, degree programs, courses, news, blogs, or jobs.
Return ONLY JSON: {"picks": [up to 5 link numbers, best first]}"""

HUB = re.compile(r"student[- ]?(life|affairs|services|success|support|health|resources|development)|health|wellness|well-being|"
                 r"wellbeing|campus[- ]life|current[- ]students|students/?$|support|care|dean[- ]of[- ]students", re.I)
DETAIL = re.compile(r"contact|hours|location|about|emergency|crisis|urgent|after[- ]hours|get[- ]help|make[- ]an[- ]appointment|services", re.I)
MAX_CRAWL = 20        # menu and hub pages fetched per institution while looking for candidates
MAX_PAGES = 34        # hard cap per institution, crawl plus candidates plus contact pages
MAX_EXTRACT = 4       # counseling candidates sent to the model per institution


def llm_pick_links(llm, links, home):
    client, model, rate = llm
    items = [(t[:80], u) for t, u in links if same_site(u, home) and not NEG.search(u + " " + t)][:150]
    if not items:
        return []
    rate.wait()
    body = "\n".join(f"{n}. {t} | {u}" for n, (t, u) in enumerate(items))
    r = client.chat.completions.create(model=model, temperature=0, max_tokens=120, timeout=45,
                                       messages=[{"role": "system", "content": LINK_PROMPT}, {"role": "user", "content": body}],
                                       extra_body={"chat_template_kwargs": {"enable_thinking": False}})
    t = re.sub(r"<think>.*?</think>", "", r.choices[0].message.content or "", flags=re.S)
    try:
        picks = json.loads(t[t.find("{"): t.rfind("}") + 1]).get("picks", [])
    except Exception:
        return []
    return [items[p][1] for p in picks if isinstance(p, int) and 0 <= p < len(items)]


def extract(llm, text, title, url):
    if llm:
        try:
            info = llm_extract(*llm, text, title, url); info["method"] = "llm"; return info
        except Exception as ex:
            info = regex_extract(text, title); info["method"] = f"regex_after_llm_error:{type(ex).__name__}"; return info
    info = regex_extract(text, title); info["method"] = "regex"; return info


def process(inst, f: Fetcher, llm, _unused=None):
    home = inst.get("website")
    base = {"unitid": inst["unitid"], "institution": inst["institution"], "state": inst["state"], "city": inst["city"],
            "scraped_on": date.today().isoformat(), "needs_review": True}
    if not home:
        return {**base, "status": "no_website"}
    if not home.startswith("http"):
        home = "https://" + home
    domain = urlparse(home).netloc.removeprefix("www.")
    fetched, pages, errors = set(), {}, []
    cands = {}

    def fetch(u, crawl=False):
        if u in fetched:
            return pages.get(u)
        if len(fetched) >= MAX_PAGES or (crawl and len(fetched) >= MAX_CRAWL):
            return None
        fetched.add(u)
        h, e = f.get(u)
        if h:
            pages[u] = page_text(h)
        elif e:
            errors.append(e)
        return pages.get(u)

    def add(url, src, title=""):
        url = url.split("#")[0].rstrip("/") or url
        if FILE_EXT.search(url) or re.match(r"https?://(careers?|careercenter|jobs|news|alumni|admissions?)\.", url, re.I):
            return
        if url.startswith("http") and same_site(url, home):
            sc = score_url(url, title) + {"search": 3, "sitemap": 1, "links": 0.5, "llm": 2, "common": 0}[src]
            cands[url] = max(cands.get(url, -99), sc)

    # 1. Homepage, then hub pages (student life, health, wellness) two levels down.
    hp = fetch(home)
    frontier, all_links = [], []
    if hp:
        all_links += [(t, urljoin(home, h)) for t, h in hp[2]]
        for txt, href in hp[2]:
            u = urljoin(home, href); add(u, "links", txt)
            if HUB.search(txt + " " + href) and same_site(u, home) and not NEG.search(u):
                frontier.append(u)
    for depth in range(2):
        nxt = []
        for u in list(dict.fromkeys(frontier))[:6]:
            p = fetch(u, crawl=True)
            if not p:
                continue
            for txt, href in p[2]:
                v = urljoin(u, href); add(v, "links", txt); all_links.append((txt, v))
                if depth == 0 and HUB.search(txt + " " + href) and same_site(v, home) and not NEG.search(v):
                    nxt.append(v)
        frontier = nxt
    # 2. Sitemaps.
    for u in sitemap_candidates(f, home):
        add(u, "sitemap")

    def strong():
        return any(v >= 5 for k, v in cands.items() if k not in guesses)

    # 3. Nemotron picks from every link seen so far when keywords found no strong page,
    #    then the scraper reads those pages and the links on them.
    guesses = set()
    if llm and not strong() and all_links:
        for u in llm_pick_links(llm, list(dict.fromkeys(all_links)), home)[:4]:
            add(u, "llm")
            p = fetch(u, crawl=True)
            if p:
                for txt, href in p[2]:
                    add(urljoin(u, href), "links", txt)
    # 4. Guessed addresses: common paths, and counseling subdomains of the main site and of any
    #    student-life subdomain seen (for example counseling.sl.ua.edu).
    for pth in COMMON:
        g = urljoin(home, pth).rstrip("/"); guesses.add(g); add(g, "common")
    if not strong():
        root = ".".join(urlparse(home).netloc.split(".")[-2:])
        hosts = {root} | {urlparse(u).netloc.removeprefix("www.") for _, u in all_links
                          if urlparse(u).netloc.endswith("." + root) and HUB.search(urlparse(u).netloc.split(".")[0] + " ")}
        hosts |= {h for h in {urlparse(u).netloc.removeprefix("www.") for _, u in all_links} if re.match(r"(sl|studentlife|studentaffairs|sa|students?)\.", h)}
        for h in list(hosts)[:4]:
            for sub in SUBDOMAIN_GUESSES[:3]:
                g = f"https://{sub}.{h}"; guesses.add(g)
                if not cands.get(g):
                    cands[g] = 4.5  # tried after real links, before weak ones
    # 3. Optional web search, only if a key is set and nothing strong turned up.
    if SEARCH_ON and not strong():
        SEARCH_USED[0] += 1
        for u in search_candidates(f.s, domain):
            add(u, "search")

    def diag():
        from collections import Counter
        return {"pages_fetched": len(pages), "error": "; ".join(f"{k} x{v}" for k, v in Counter(errors).most_common(3))}

    ranked = [u for u, sc in sorted(cands.items(), key=lambda x: -x[1]) if sc > 0]
    if not hp and not pages:
        blocked = any(e.startswith(("blocked", "robots", "browser_failed")) for e in errors)
        return {**base, "status": "blocked" if blocked else "unreachable", **diag()}
    if not ranked:
        return {**base, "status": "not_found", **diag()}

    # 4. Read the best candidates with the model. Merge details from the counseling site's contact or crisis page.
    best, tried = None, []
    for u in ranked:
        if len(tried) >= MAX_EXTRACT:
            break
        p = fetch(u)
        if not p:
            continue
        tried.append(u)
        title, text, links = p
        info = extract(llm, text, title, u)
        if not info.get("is_student_counseling_page"):
            continue
        if not (info.get("main_phone") and info.get("after_hours_phone")):
            for txt, href in links:
                v = urljoin(u, href)
                if same_site(v, home) and DETAIL.search(txt + " " + href) and POS.search(v + " " + txt) and v not in fetched:
                    q = fetch(v)
                    if q:
                        more = extract(llm, q[1], q[0], v)
                        if more.get("is_student_counseling_page"):
                            for k in ("main_phone", "after_hours_phone", "after_hours_note", "address", "hours"):
                                info[k] = info.get(k) or more.get(k)
                    if info.get("main_phone") and info.get("after_hours_phone"):
                        break
        if info.get("main_phone") or info.get("after_hours_phone"):
            best = (u, info); break
        best = best or (u, info)
    if not best:
        if not tried:  # candidates existed but none loaded
            return {**base, "status": "candidates_failed_to_load", "candidates_tried": " | ".join(ranked[:4]), **diag()}
        guessed_only = all(u.rstrip("/") in guesses for u in tried)
        return {**base, "status": "not_found" if guessed_only else "no_counseling_page", "candidates_tried": " | ".join(tried), **diag()}
    u, info = best
    return {**base, "status": "found", "page_url": u, "office_name": info.get("office_name"),
            "phone": info.get("main_phone"), "after_hours": info.get("after_hours_phone"),
            "after_hours_note": info.get("after_hours_note"), "address": info.get("address"), "hours": info.get("hours"),
            "confidence": info.get("confidence"), "method": info.get("method"), **diag()}


FIELDS = ["unitid", "institution", "state", "city", "status", "page_url", "office_name", "phone", "after_hours",
          "after_hours_note", "address", "hours", "confidence", "method", "pages_fetched", "candidates_tried", "error", "scraped_on", "needs_review"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--institutions", required=True)
    ap.add_argument("--out", default="counseling_scraped_v2.csv")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--state", default=None, help="only this state, e.g. MA")
    ap.add_argument("--model", default="nvidia/nemotron-3.5-super-vl-120b-a12b")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--browser", choices=["auto", "always", "off"], default="auto",
                    help="auto: browser only for blocked or JavaScript pages. always: every page in the browser")
    ap.add_argument("--headed", action="store_true", help="show real browser windows")
    ap.add_argument("--retry-from", default=None, help="earlier output CSV. Only re-scrapes its rows with --retry-status")
    ap.add_argument("--retry-status", default="not_found,blocked,no_counseling_page,error")
    ap.add_argument("--chrome", action="store_true", help="use your installed Google Chrome")
    a = ap.parse_args()

    inst = json.load(open(a.institutions))
    if a.state:
        inst = [i for i in inst if i["state"] == a.state.upper()]
    if a.retry_from:
        want = set(a.retry_status.split(","))
        redo = {int(r["unitid"]) for r in csv.DictReader(open(a.retry_from)) if r["status"] in want}
        inst = [i for i in inst if i["unitid"] in redo]
        print(f"Retrying {len(inst)} institutions with status in {sorted(want)} from {a.retry_from}")
    out = Path(a.out)
    done = {int(r["unitid"]) for r in csv.DictReader(open(out))} if out.exists() else set()
    todo = [i for i in inst if i["unitid"] not in done][: a.limit or None]

    llm = None
    if os.environ.get("NVIDIA_API_KEY"):
        from openai import OpenAI
        llm = (OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=os.environ["NVIDIA_API_KEY"], max_retries=1),
               a.model, Rate(30))
    print(f"{len(todo)} to scrape | LLM: {'on' if llm else 'off (regex fallback)'} | search: {next((k.split('_')[0].title() for k in ('SERPER_API_KEY','TAVILY_API_KEY','BRAVE_API_KEY') if os.environ.get(k)), 'off')} "
          f"| browser: {('off' if (a.no_browser or not _playwright_ok()) else a.browser) + (' headed' if a.headed else ' headless') + (' Chrome' if a.chrome else '')}")
    mode = "off" if a.no_browser else a.browser
    if mode == "always" and a.workers > 4:
        print(f"Browser mode 'always': lowering workers from {a.workers} to 4 (one browser window each)")
        a.workers = 4
    f = Fetcher(use_browser=mode != "off", browser_mode=mode, headed=a.headed, channel="chrome" if a.chrome else None)
    fh = open(out, "a", newline="")
    w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
    if not done:
        w.writeheader()
    lock = threading.Lock()
    stats = {}
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(process, i, f, llm, None): i for i in todo}
        for n, fut in enumerate(as_completed(futs), 1):
            try:
                row = fut.result()
            except Exception as e:
                i = futs[fut]
                row = {"unitid": i["unitid"], "institution": i["institution"], "state": i["state"], "city": i["city"],
                       "status": "error", "error": type(e).__name__, "scraped_on": date.today().isoformat(), "needs_review": True}
            with lock:
                w.writerow(row); fh.flush()
                stats[row["status"]] = stats.get(row["status"], 0) + 1
                if n % 10 == 0 or n == len(todo):
                    print(f"{n}/{len(todo)} {stats} | search credits used: {SEARCH_USED[0]}")
    fh.close()
    f.close()


if __name__ == "__main__":
    main()
