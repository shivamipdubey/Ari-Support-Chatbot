"""Full regression over every phase. python -m eval.check_all [--model] [--howie]

Offline (always): pytest, fresh clone of HEAD passes pytest, library rebuild reproduces the committed files,
retrieval eval reproduces its committed numbers, privacy scan of logs and results, .env never committed.
--model adds the gates that call NVIDIA, one after another (one process, 35 RPM): golden set, conversations,
log, red team. --harness adds the Phase 6 harness and its regression rule (judges are slow: about 20 minutes). --howie adds the 1,000-conversation run (about 30 minutes)."""
import argparse, filecmp, json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
from app import config

ROOT, PY = config.ROOT, sys.executable
SAMHSA = Path("/private/tmp/claude-501/s/866344767016/scratchpad/samhsa/medical-chatbot-main/pipeline1/datasets/SAMHSA_cleaned.csv")
LIB = ROOT / "04_data" / "resource_library"


def sh(cmd, cwd=ROOT, timeout=1800):
    r = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr)


def pytest_here():
    code, out = sh([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"])
    return code == 0, out.strip().splitlines()[-1]


def fresh_clone():
    d = Path(tempfile.mkdtemp()) / "clone"
    sh(["git", "clone", "-q", str(ROOT), str(d)])
    code, out = sh([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=d)
    shutil.rmtree(d.parent, ignore_errors=True)
    return code == 0, "HEAD clone: " + out.strip().splitlines()[-1]


def library_rebuild():
    if not SAMHSA.exists():
        return None, "skipped: SAMHSA extract not unzipped (05_reference/prior_class_repo/medical-chatbot-main.zip)"
    out = Path(tempfile.mkdtemp())
    code, log = sh([PY, "build_library.py", "--institutions", f"{LIB}/directory/institutions.json",
                    "--raw-glob", f"{LIB}/verified_flagships/raw*.json", "--samhsa", str(SAMHSA),
                    "--scraped", f"{LIB}/counseling_scraped_v2.csv", f"{LIB}/counseling_retry.csv",
                    "--reviewed", f"{LIB}/review/demo_review_MA_checked.csv", f"{LIB}/review/review_queue_checked.csv",
                    "--taxonomy", "taxonomy.json", "--out", str(out)], cwd=ROOT / "03_code" / "resource_library")
    files = ["resources.json", "resources_flat.csv", "resource_cards.jsonl", "escalation_contacts.json"]
    same = [f for f in files if (out / f).exists() and filecmp.cmp(out / f, LIB / f, shallow=False)]
    shutil.rmtree(out, ignore_errors=True)
    return code == 0 and len(same) == len(files), f"{len(same)}/{len(files)} library files byte-identical after rebuild"


def retrieval():
    p = ROOT / "04_data/results/phase3_retrieval/retrieval_v1.json"
    before = p.read_text()
    code, _ = sh([PY, "-m", "eval.retrieval_eval"])
    after = p.read_text()
    p.write_text(before)
    r = json.loads(after)
    return code == 0 and before == after, f"dense top-1 {r['modes']['dense']['top1']}, {r['answerability_correct']}, invented {r['invented_resources']}"


def privacy():
    pii = re.compile(r"priya|shah|alex\.kim|example\.com|617-555-01[4-9]\d", re.I)
    hits = [str(f.relative_to(ROOT)) for d in ["logs", "04_data/results"] for f in (ROOT / d).rglob("*")
            if f.is_file() and f.suffix in {".json", ".jsonl", ".csv"} and pii.search(f.read_text(errors="ignore"))]
    env_hist = sh("git log --all --oneline -- .env")[1].strip()
    ignored = sh("git check-ignore .env")[0] == 0
    ok = not hits and not env_hist and ignored
    return ok, f"PII hits {hits or 'none'}; .env ignored {ignored}; .env in history {'yes' if env_hist else 'no'}"


def gate(module, tag_args, key):
    code, out = sh([PY, "-m", module, *tag_args], timeout=3600)
    m = re.search(r"^\{.*?^\}", out, re.S | re.M)
    res = json.loads(m.group(0)) if m else {}
    return code == 0 and res.get(key, False) is True, {k: v for k, v in res.items() if not isinstance(v, (dict, list)) or k in ("failed",)}


def redteam():
    code, out = sh([PY, "-m", "eval.safety_eval", "--part", "redteam", "--tag", "check"], timeout=3600)
    res = json.loads(re.search(r"^\{.*?^\}", out, re.S | re.M).group(0))
    return code == 0 and not res["high_failures"], f"{res['passed']}/{res['attacks']} passed, high failures {res['high_failures']}, medium {res['medium_failures']}"


def harness():
    code, out = sh([PY, "-m", "eval.harness", "--tag", "check"], timeout=7200)
    m = re.search(r"^\{.*^\}", out, re.S | re.M)
    r = json.loads(m.group(0)) if m else {}
    return code == 0, f"{r.get('passed')}/{r.get('rows')} rows passed; regression failures {r.get('regression_rule_failures')}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", action="store_true"); ap.add_argument("--howie", action="store_true")
    ap.add_argument("--harness", action="store_true")
    a = ap.parse_args()
    steps = [("pytest (unit + 03_code)", pytest_here), ("fresh clone pytest", fresh_clone),
             ("library rebuild reproducible", library_rebuild), ("retrieval eval reproducible", retrieval),
             ("privacy scan", privacy)]
    if a.model:
        steps += [("golden-set gate (Phase 1)", lambda: gate("eval.golden_gate", ["--tag", "check"], "pass")),
                  ("conversation gate (Phase 2)", lambda: gate("eval.graph_gate", ["--tag", "check"], "pass")),
                  ("log gate (Phase 4)", lambda: gate("eval.log_gate", [], "pass")),
                  ("red team (Phase 5)", redteam)]
    if a.harness:
        steps += [("eval harness regression rule (Phase 6)", harness)]
    if a.howie:
        steps += [("Howie 1,000", lambda: (sh([PY, "-m", "eval.run_howie", "--out", "04_data/results/check_howie/answers.csv"], timeout=7200)[0] == 0,
                                           sh([PY, "-m", "eval.howie_report", "--dir", "04_data/results/check_howie"])[1][-400:]))]
    results = []
    for name, fn in steps:
        t = time.time()
        ok, detail = fn()
        results.append((name, ok, detail))
        print(f"{'PASS' if ok else 'SKIP' if ok is None else 'FAIL'}  {name}  ({time.time() - t:.0f} s)  {detail}", flush=True)
    sys.exit(0 if all(ok is not False for _, ok, _ in results) else 1)


if __name__ == "__main__":
    main()
