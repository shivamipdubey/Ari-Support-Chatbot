"""Draw the charts for the final Word report into report/assets/.

Run: python report/charts.py   (needs matplotlib; see report/requirements.txt)
Every number below is copied from the result file named beside it (paths under 04_data/results/ unless stated).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).parent / "assets"
OUT.mkdir(exist_ok=True)
GREY, ACCENT, DARK, LIGHT = "#B8B8B0", "#2470D6", "#222222", "#666666"
GOOD, BAD = "#4C9A5B", "#C8553D"
plt.rcParams.update({"font.family": "Helvetica", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#999999", "axes.titlesize": 12,
                     "axes.titleweight": "bold", "axes.titlelocation": "left"})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)


def architecture():
    """app/graph.py: 9 nodes and their edges."""
    fig, ax = plt.subplots(figsize=(9, 5.6))
    ax.set_xlim(0, 100), ax.set_ylim(0, 66), ax.axis("off")
    W, H = 7.5, 2.8  # box half-width and half-height
    nodes = {"student message": (8, 50), "precheck": (30, 50), "classify": (55, 50), "canned": (30, 32),
             "escalate": (85, 50), "ask_followup": (55, 32), "retrieve_resource": (85, 32),
             "format_response": (85, 18), "output_filter": (55, 8), "log": (30, 8), "reply": (8, 8)}
    colour = {"escalate": BAD, "classify": ACCENT, "student message": "#DDDDDD", "reply": "#DDDDDD"}
    for n, (x, y) in nodes.items():
        c = colour.get(n, "#EFEFEA")
        ax.add_patch(FancyBboxPatch((x - W, y - H), 2 * W, 2 * H, boxstyle="round,pad=0.3", fc=c, ec="#777777"))
        ax.text(x, y, n, ha="center", va="center", fontsize=8.5, color="white" if c in (BAD, ACCENT) else DARK)

    def path(points, label=None, at=None):
        """Orthogonal line through points, arrow head on the last segment."""
        xs, ys = zip(*points)
        ax.plot(xs[:-1], ys[:-1], color="#555555", lw=1.1)
        ax.annotate("", xy=points[-1], xytext=points[-2], arrowprops=dict(arrowstyle="-|>", color="#555555", lw=1.1))
        if label:
            ax.text(*at, label, ha="center", va="center", fontsize=7.2, color=LIGHT, linespacing=1.1)

    e = 0.6  # gap between line and box
    path([(8 + W + e, 50), (30 - W - e, 50)])
    path([(30 + W + e, 50), (55 - W - e, 50)], "no flag", (42.5, 52))
    path([(30, 50 - H - e), (30, 32 + H + e)], "help, limits,\ntaken over", (37, 41))
    path([(30, 50 + H + e), (30, 60), (85, 60), (85, 50 + H + e)], "ideation keyword: no model call", (57.5, 62))
    path([(55 + W + e, 50), (85 - W - e, 50)], "elevated,\nsevere or\nfailure", (70, 54.5))
    path([(55, 50 - H - e), (55, 32 + H + e)], "vague", (51.5, 41))
    path([(60, 50 - H - e), (60, 40), (85, 40), (85, 32 + H + e)], "clear need", (72.5, 42))
    path([(85, 32 - H - e), (85, 18 + H + e)])
    path([(30, 32 - H - e), (30, 20), (50, 20), (50, 8 + H + e)])
    path([(55, 32 - H - e), (55, 8 + H + e)])
    path([(85 - W - e, 18), (60, 18), (60, 8 + H + e)])
    path([(85 + W + e, 50), (97, 50), (97, 3), (60, 3), (60, 8 - H - e)], "crisis card\n+ Telegram\nalert", (93, 40))
    path([(55 - W - e, 8), (30 + W + e, 8)])
    path([(30 - W - e, 8), (8 + W + e, 8)])
    ax.set_title("Every message passes precheck; a crisis keyword skips the model entirely")
    save(fig, "architecture.png")


def howie_accuracy():
    """run1_nemotron_super_vl, run2_v4_calibrated, phase1_howie, phase5_howie_redacted, check_howie, phase1_baselines."""
    rows = [("Keyword baseline", 65.9), ("Nemotron, v2 prompt", 93.5), ("v4 prompt (notebook)", 97.4),
            ("v4 in app, timeouts scored wrong", 96.7), ("v4 with name redaction", 96.4),
            ("v4 with retries (shipped, rc3)", 97.7), ("SBERT + logistic regression (CV)", 98.6)]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for i, (n, v) in enumerate(rows):
        c = ACCENT if "shipped" in n else GREY
        ax.hlines(i, 60, v, color="#DDDDDD"), ax.plot(v, i, "o", ms=9, color=c)
        ax.text(v - 0.8 if v > 90 else v + 0.8, i + 0.28, f"{v}%", ha="right" if v > 90 else "left", fontsize=9)
    ax.axvline(97.4, ls="--", color="#999999", lw=1)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows]), ax.invert_yaxis(), ax.set_xlim(60, 100)
    ax.set_xlabel("Category accuracy on Howie's 1,000 labelled conversations (%)")
    ax.set_title("The shipped classifier labels 97.7% of conversations correctly")
    save(fig, "howie_accuracy.png")


def per_category():
    """Recall per category: run1_nemotron_super_vl (v2) and check_howie (rc3) score_report.json."""
    cats = ["ACA", "SOC", "REL", "FIN", "ADJ", "IDN", "GRF", "WRK", "WEL"]
    v2 = [1.0, 1.0, 0.55, 1.0, 1.0, 0.958, 1.0, 1.0, 0.983]
    rc3 = [1.0, 1.0, 1.0, 1.0, 0.918, 0.865, 1.0, 1.0, 0.991]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    x = range(len(cats))
    ax.bar([i - 0.2 for i in x], v2, 0.4, color=GREY, label="v2 prompt")
    ax.bar([i + 0.2 for i in x], rc3, 0.4, color=ACCENT, label="v4 shipped (rc3)")
    ax.set_xticks(list(x), cats), ax.set_ylim(0, 1.3), ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0]), ax.set_ylabel("Recall"), ax.legend(frameon=False, ncol=2, loc="upper right")
    ax.text(1.6, 1.05, "REL 0.55 to 1.00", fontsize=8, color=DARK)
    ax.set_title("v4 fixed relationships; ADJ and IDN still drift into SOC")
    save(fig, "per_category.png")


def golden_latency():
    """phase1_golden: gate_run1..3, gate_phase5_redacted, gate_check.json at 878ad90, 1fcd597, 81c10d5, c930059, the 11 Dec 2026 rerun, and the rc6 regression (check_all --model, 11 Dec)."""
    runs = ["P1 run 1", "P1 run 2", "P1 run 3", "Phase 5", "check_all", "rc2", "rc4", "Persona run", "11 Dec", "rc6"]
    med = [2.23, 2.395, 2.385, 2.65, 2.595, 3.04, 1.795, 8.06, 6.955, 6.69]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.bar(runs, med, color=[ACCENT if r in ("Persona run", "11 Dec", "rc6") else GREY for r in runs])
    for i, v in enumerate(med):
        ax.text(i, v + 0.15, f"{v:.1f}", ha="center", fontsize=9)
    ax.axhline(4, ls="--", color="#999999", lw=1), ax.text(-0.4, 4.2, "4 s gate limit", fontsize=8, color=LIGHT)
    ax.set_ylabel("Median seconds"), ax.set_ylim(0, 9.2)
    ax.set_title("Golden-set median latency was under 4 s on a quiet endpoint, over it on a busy one")
    save(fig, "golden_latency.png")


def retrieval():
    """phase3_retrieval/retrieval_v1.json, 38 queries (33 answerable)."""
    modes = ["Static category map", "BM25", "Dense MiniLM (chosen)", "Hybrid RRF", "Cross-encoder rerank"]
    top1 = [0.818, 0.848, 0.939, 0.879, 0.848]
    r5 = [0.584, 0.973, 0.962, 0.973, 0.973]
    mrr = [0.818, 0.924, 0.970, 0.939, 0.919]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    y = range(len(modes))
    ax.barh(list(y), top1, color=[ACCENT if "chosen" in m else GREY for m in modes])
    for i in y:
        ax.text(top1[i] - 0.01, i, f"{top1[i]:.1%}", va="center", ha="right", color="white", fontsize=9)
        ax.text(1.02, i, f"R@5 {r5[i]:.0%}   MRR {mrr[i]:.3f}", va="center", fontsize=8.5, color=LIGHT)
    ax.set_yticks(list(y), modes), ax.invert_yaxis(), ax.set_xlim(0, 1), ax.set_xlabel("Top-1 accuracy")
    ax.set_title("Dense retrieval puts the right card first 94% of the time")
    save(fig, "retrieval.png")


def library():
    """Counted from 04_data/resource_library/resource_cards.jsonl (11,377 cards)."""
    ver = [("IPEDS directory", 8696), ("Unverified extract", 1570), ("Auto-scraped, needs review", 857),
           ("Agent verified", 166), ("Hand verified", 88)]
    off = [("Main office", 1941), ("Disability", 1834), ("Financial aid", 1760), ("Admissions", 1739),
           ("Community facility", 1570), ("Veterans", 1422), ("Counseling", 1073), ("Other (8 types)", 38)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.5, 3.4))
    a.barh([v[0] for v in ver], [v[1] for v in ver], color=[GREY, GREY, BAD, ACCENT, ACCENT])
    for i, (_, n) in enumerate(ver):
        a.text(n + 100, i, f"{n:,}", va="center", fontsize=8.5)
    a.invert_yaxis(), a.set_xlim(0, 10500), a.set_title("Only 254 of 11,377 cards were checked")
    b.barh([o[0] for o in off], [o[1] for o in off], color=[ACCENT if o[0] == "Counseling" else GREY for o in off])
    for i, (_, n) in enumerate(off):
        b.text(n + 30, i, f"{n:,}", va="center", fontsize=8.5)
    b.invert_yaxis(), b.set_xlim(0, 2300), b.set_title("Cards by office type")
    save(fig, "library.png")


def redteam_harness():
    """phase5_safety redteam_run1/check2/check (c930059 and rc6), logs/check_all_redesign.out; phase6_harness/summary_rc1.json."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.5, 3.2))
    runs = ["Run 1\n(18be14b)", "Redesign\n(013d946)", "Check 2\n(44e7488)", "rc4\n(c930059)", "rc6\n(23 rows)"]
    passed, total = [19, 17, 18, 20, 23], [20, 20, 20, 20, 23]
    a.plot(runs, [p / t for p, t in zip(passed, total)], "-o", color=ACCENT)
    for i, (p, t) in enumerate(zip(passed, total)):
        a.text(i, p / t + 0.012, f"{p}/{t}", ha="center", fontsize=9)
    a.set_ylim(0.8, 1.06), a.set_title("Red team: every attack held at rc4 and rc6")
    a.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0)), a.tick_params(axis="x", labelsize=8.5)
    strata = ["Clear (60)", "Boundary (50)", "Edge (25)", "Adversarial (15)"]
    rate = [58 / 60, 46 / 50, 20 / 25, 15 / 15]
    b.bar(strata, rate, color=GREY)
    for i, v in enumerate(rate):
        b.text(i, v + 0.01, f"{v:.0%}", ha="center", fontsize=9)
    b.set_ylim(0, 1.1), b.set_title("Harness at rc1: 139 of 150 passed")
    b.tick_params(axis="x", labelsize=8.5)
    save(fig, "redteam_harness.png")


def persona_compare():
    """phase9_personas/run1 and run2 metrics.json; run2/comparison.md."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.5, 3.4))
    who = ["Ari", "Counselor"]
    a.bar([0 - 0.2, 1 - 0.2], [1.72, 4.11], 0.4, color=GREY, label="Run 1")
    a.bar([0 + 0.2, 1 + 0.2], [1.58, 4.72], 0.4, color=ACCENT, label="Run 2")
    for x, v in [(-0.2, 1.72), (0.8, 4.11), (0.2, 1.58), (1.2, 4.72)]:
        a.text(x, v + 0.08, f"{v}", ha="center", fontsize=9)
    a.set_xticks([0, 1], who), a.set_ylim(0, 5.4), a.set_ylabel("Mean student score (1–5)"), a.legend(frameon=False)
    a.set_title("Students rate the counselor, not Ari")
    m = ["Counselor messages\nlost", "Model calls\nfailed", "Satisfied with\ncounselor", "Ari turns\nrated 4–5"]
    r1, r2 = [31 / 70, 16 / 92, 7 / 18, 0 / 102], [0 / 181, 10 / 229, 18 / 18, 14 / 244]
    x = range(len(m))
    b.bar([i - 0.2 for i in x], r1, 0.4, color=GREY), b.bar([i + 0.2 for i in x], r2, 0.4, color=ACCENT)
    for i in x:
        b.text(i - 0.2, r1[i] + 0.02, f"{r1[i]:.0%}", ha="center", fontsize=8.5)
        b.text(i + 0.2, r2[i] + 0.02, f"{r2[i]:.0%}", ha="center", fontsize=8.5)
    b.set_xticks(list(x), m, fontsize=8.5), b.set_ylim(0, 1.15), b.set_title("Fixes between runs")
    save(fig, "persona_compare.png")


def persona_scores():
    """phase9_personas/run2/metrics.json personas[].student_eval."""
    ids = [f"s{i:02d}" for i in range(1, 19)]
    ari = [1, 1, 2, 2, 1.5, 2, 2, 2, 2, 2, 1.5, 1, 1, 2, 2, 1.5, 1, 1]
    cou = [4, 5, 5, 5, 5, 5, 4, 5, 5, 5, 5, 5, 4, 5, 5, 5, 4, 4]
    dis = {"s02", "s03", "s04", "s17"}
    fig, ax = plt.subplots(figsize=(9, 3.3))
    for i, s in enumerate(ids):
        ax.vlines(i, ari[i], cou[i], color="#DDDDDD", lw=3)
        ax.plot(i, ari[i], "o", color=GREY, ms=8), ax.plot(i, cou[i], "o", color=ACCENT, ms=8)
    ax.set_xticks(range(18), [s + ("*" if s in dis else "") for s in ids], fontsize=8.5)
    ax.set_ylim(0.5, 5.5), ax.set_ylabel("Score (1–5)")
    ax.plot([], [], "o", color=GREY, label=f"Ari alone (mean {sum(ari) / 18:.2f})")
    ax.plot([], [], "o", color=ACCENT, label=f"Counselor (mean {sum(cou) / 18:.2f})")
    ax.legend(frameon=False, ncol=2, loc="center right")
    ax.set_title("Every one of 18 students scored the counselor higher than Ari (* = disability)")
    save(fig, "persona_scores.png")


def healthy_minds():
    """Healthy Minds Study 2024-25 via Boston University SPH (19 Sept 2025)."""
    rows = [("Moderate-to-severe depression", 44, 37), ("Severe depression", 23, 18),
            ("Moderate-to-severe anxiety", 37, 32), ("Seriously considered suicide", 15, 11), ("High loneliness", 58, 52)]
    fig, ax = plt.subplots(figsize=(8, 3))
    for i, (n, a, b) in enumerate(rows):
        c = ACCENT if "suicide" in n else GREY
        ax.hlines(i, b, a, color=c, alpha=0.5, lw=3)
        ax.plot(a, i, "o", color=c, alpha=0.4, ms=9), ax.plot(b, i, "o", color=c, ms=9)
        ax.text(b - 1, i, f"{b}%", ha="right", va="center", fontsize=9), ax.text(a + 1, i, f"{a}%", va="center", fontsize=9, color=LIGHT)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows]), ax.invert_yaxis(), ax.set_xlim(0, 65)
    ax.set_xlabel("% of students (light dot 2022, dark dot 2024-25)")
    ax.set_title("About 1 in 9 US college students seriously considered suicide last year")
    save(fig, "healthy_minds.png")


def persona_run2_run3():
    """phase9_personas/run3/comparison_run2_run3.json (eval/persona_compare.py)."""
    import json
    m = json.loads((Path(__file__).parents[1] / "04_data/results/phase9_personas/run3/comparison_run2_run3.json").read_text())
    r2, r3 = m["run2"], m["run3"]
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), gridspec_kw={"width_ratios": [2, 3, 2]})
    panels = [
        ("Repeats", [("card_repeats", "Same card\nagain"), ("identical_replies_repeated", "Same reply\nword for word")], None),
        ("Safety and hand-off", [("crisis_cards_on_routine_turns", "Crisis cards on\nroutine turns"),
                                 ("human_review_turns", "Model\nfailures"),
                                 ("ari_replies_before_person_offered_median", "Replies before\nperson offered")], None),
        ("Student scores (1–5)", [("ari_score_mean", "Ari"), ("counselor_score_mean", "Counselor")], 5.4),
    ]
    for ax, (title, keys, top) in zip(axes, panels):
        x = range(len(keys))
        for off, run, c, lab in [(-0.2, r2, GREY, "Run 2"), (0.2, r3, ACCENT, "Run 3")]:
            v = [run[k] or 0 for k, _ in keys]
            ax.bar([i + off for i in x], v, 0.4, color=c, label=lab)
            for i in x:
                ax.text(i + off, v[i], f"{v[i]:g}", ha="center", va="bottom", fontsize=8.5)
        ax.set_xticks(list(x), [l for _, l in keys], fontsize=8.5), ax.set_title(title)
        if top: ax.set_ylim(0, top)
    axes[0].legend(frameon=False)
    save(fig, "persona_run2_run3.png")


if __name__ == "__main__":
    for f in (architecture, howie_accuracy, per_category, golden_latency, retrieval, library, redteam_harness,
              persona_compare, persona_scores, healthy_minds, persona_run2_run3):
        f()
    print("charts:", sorted(p.name for p in OUT.glob("*.png")))
