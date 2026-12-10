"""Phase 9 screenshots in a visible Chrome: the counselor dashboard (each tab and each persona's case card) and each
persona's whole chat as the student sees it. The student view needs a second app started with ARI_REPLAY=1:

  ARI_REPLAY=1 streamlit run ui/app.py --server.port 8502   (test only; stop it afterwards)
  python -m eval.persona_screens
"""
import os, re

from playwright.sync_api import sync_playwright

from eval.browser_check import counselor_login, idle
from eval.persona_cli import BY_PID, OUT, graph, sid, state

SHOTS = OUT / "screens"


def tall(pg, path):
    """Grow the window to the whole conversation, then take one picture (Streamlit scrolls inside its main pane)."""
    h = pg.evaluate("() => document.querySelector('[data-testid=stMainBlockContainer]').scrollHeight")
    pg.set_viewport_size({"width": 1280, "height": min(max(900, h + 260), 16000)}); pg.wait_for_timeout(700)
    pg.screenshot(path=str(path))
    pg.set_viewport_size({"width": 1280, "height": 900})


def main(dash="http://localhost:8501", replay="http://localhost:8502"):
    SHOTS.mkdir(parents=True, exist_ok=True)
    g = graph()
    cases = {pid: state(g, pid).get("case_id") for pid in BY_PID}
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=False)
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        cpg = counselor_login(ctx, dash, os.environ["COUNSELOR_PASSWORD"])
        for t in cpg.get_by_role("tab").all():
            name = re.sub(r"\W+", "_", t.inner_text().strip()).strip("_").lower()
            t.click(); cpg.wait_for_timeout(600)
            tall(cpg, SHOTS / f"dashboard_{name}.png")
            for pid, cid in cases.items():
                c = cpg.locator('[role=tabpanel]:visible [class*="st-key-case_"]', has_text=cid or "none")
                if cid and c.count():
                    c.first.scroll_into_view_if_needed(); c.first.screenshot(path=str(SHOTS / f"case_{pid}.png"))
        for pid in BY_PID:
            pg = ctx.new_page(); pg.goto(f"{replay}/?sid={sid(pid)}")
            pg.locator('[data-testid="stChatMessage"]').first.wait_for(timeout=30000); idle(pg)
            tall(pg, SHOTS / f"student_{pid}.png"); pg.close()
        b.close()
    print(f"saved {len(list(SHOTS.glob('*.png')))} screenshots to {SHOTS}")


if __name__ == "__main__":
    main()
