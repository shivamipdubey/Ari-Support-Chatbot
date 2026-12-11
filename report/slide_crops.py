"""Crop the persona-run screenshots for the slides into report/assets/slides/. Run: python report/slide_crops.py"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "04_data/results/phase9_personas/run2/screens"
OUT = ROOT / "report/assets/slides"
OUT.mkdir(parents=True, exist_ok=True)
CROPS = {  # name: (source, (left, top, right, bottom)) in source pixels
    "chat_start.png": ("student_s08.png", (0, 0, 1280, 1250)),            # 988 band, greeting, first card
    "crisis_card.png": ("student_s08.png", (430, 3350, 1090, 3500)),     # fixed crisis reply: 988, 741741, 911, campus line
    "wrong_template.png": ("student_s08.png", (420, 3330, 1180, 3790)),    # crisis reply with RAINN lines, student objects
    "counselor_joins.png": ("student_s08.png", (420, 4135, 1180, 4440)),   # the counselor joins the same chat
    "repeat_cards.png": ("student_s04.png", (420, 1130, 1180, 2000)),     # Deaf student gets the same cards again
    "chat_main.png": ("student_s08.png", (420, 740, 1160, 1200)),         # Ari reply with a confidence badge and a verified card
    "band_988.png": ("student_s08.png", (0, 60, 300, 230)),              # 988 tap-to-call band in the sidebar
    "verified_cards.png": ("student_s04.png", (480, 1415, 1090, 1730)),   # "Verified by a person" and "Check before you go" cards
    "dashboard.png": ("dashboard_needs_action_1.png", (60, 100, 1220, 760)),
    "case_card.png": ("case_s08.png", None),
}
for name, (src, box) in CROPS.items():
    im = Image.open(SRC / src)
    (im.crop(box) if box else im).save(OUT / name)
    print(name, (im.crop(box) if box else im).size)
