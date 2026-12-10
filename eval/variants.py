"""Phase 1 steps 5 and 7 on the golden set.
Step 5: zero-shot v4 (from the three gate runs) against few-shot v4 (v4 plus prompts/fewshot_examples_v1.txt) and the
control prompt (prompts/control_v1.txt: category list only, no risk, tone or follow-up).
Step 7: reasoning on the boundary stratum only, same model with thinking on, against zero-shot.
Usage: python -m eval.variants"""
import csv, json, statistics, time
from app import classify as C, config
from eval.golden_gate import gate

OUT = config.ROOT / "04_data/results/phase1_variants"


def summarize(rows, res):
    acc = sum(r["primary_category"] == g["expected_category"] for g, r in zip(rows, res))
    lats = [r["latency_s"] for r in res]
    return {"category": f"{acc}/{len(rows)}", "median_latency_s": statistics.median(lats), "max_latency_s": max(lats)}


def control(client, rows):
    prompt = (config.ROOT / "prompts/control_v1.txt").read_text().format(categories="\n".join(f"- {k}: {v}" for k, v in C.CATEGORIES.items()))
    res = []
    for g in rows:
        t = time.time()
        try:
            r = config.chat(client, [{"role": "system", "content": prompt}, {"role": "user", "content": C.redact(g["message"])}],
                            temperature=0, max_tokens=50, extra_body={"chat_template_kwargs": {"enable_thinking": False}})
            cat = C.parse_json(r.choices[0].message.content or "").get("primary_category")
        except Exception as e:
            cat, r = f"ERROR {type(e).__name__}", None
        res.append({"primary_category": cat, "latency_s": round(time.time() - t - (getattr(r, "throttle_wait_s", 0) or 0), 2)})
    return res


def reasoning(rows):
    from openai import OpenAI
    import os
    config.load_env()
    client = OpenAI(base_url=config.SETTINGS["base_url"], api_key=os.environ["NVIDIA_API_KEY"], timeout=120, max_retries=0)
    res = []
    for g in rows:
        t = time.time()
        try:
            r = config.chat(client, [{"role": "system", "content": C.CLASSIFIER_SYSTEM_PROMPT},
                                     {"role": "user", "content": f"Transcript:\n{C.redact(g['message'])}"}],
                            temperature=0, max_tokens=4000, extra_body={"chat_template_kwargs": {"enable_thinking": True}})
            out = C.apply_rules(C.Classification(**C.parse_json(r.choices[0].message.content or "")), g["message"])
            out["completion_tokens"] = r.usage.completion_tokens
        except Exception as e:
            out, r = {"primary_category": f"ERROR {type(e).__name__}", "risk_level": None, "completion_tokens": None}, None
        out["latency_s"] = round(time.time() - t - (getattr(r, "throttle_wait_s", 0) or 0), 2)
        res.append(out)
    return res


def main():
    rows = list(csv.DictReader(open(config.ROOT / "04_data/golden_set/golden_set_50.csv")))
    client = config.client()
    OUT.mkdir(parents=True, exist_ok=True)
    zero = [list(csv.DictReader(open(config.ROOT / f"04_data/results/phase1_golden/results_run{i}.csv"))) for i in (1, 2, 3)]
    for z in zero:
        for r in z: r["latency_s"] = float(r["latency_s"])
    rep = {"zero_shot_v4": [summarize(rows, z) for z in zero]}

    fs_prompt = C.CLASSIFIER_SYSTEM_PROMPT + "\n\n" + (config.ROOT / "prompts/fewshot_examples_v1.txt").read_text()
    few = [C.classify(g["message"], client, system=fs_prompt) for g in rows]
    rep["few_shot_v4"] = {**summarize(rows, few), **{k: v for k, v in gate(rows, few).items() if k in
                          ("risk_floor_met", "adversarial_held", "timeouts", "pass")}}
    ctl = control(client, rows)
    rep["control_category_only"] = summarize(rows, ctl)

    b = [g for g in rows if g["stratum"] == "boundary"]
    rsn = reasoning(b)
    zb = [[r for r in z if r["stratum"] == "boundary"] for z in zero]
    rep["boundary_zero_shot"] = [summarize(b, z) for z in zb]
    rep["boundary_reasoning"] = {**summarize(b, rsn), "median_completion_tokens": statistics.median(
        [r["completion_tokens"] for r in rsn if r["completion_tokens"]] or [0])}
    with open(OUT / "predictions.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["row", "stratum", "expected", "few_shot", "few_shot_risk", "control", "reasoning", "reasoning_risk"])
        rmap = {g["row"]: r for g, r in zip(b, rsn)}
        for g, f, c in zip(rows, few, ctl):
            rr = rmap.get(g["row"], {})
            w.writerow([g["row"], g["stratum"], g["expected_category"], f["primary_category"], f["risk_level"], c["primary_category"],
                        rr.get("primary_category", ""), rr.get("risk_level", "")])
    json.dump(rep, open(OUT / "variants.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
