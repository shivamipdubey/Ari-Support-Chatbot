import pytest
from app.pii import redact


@pytest.mark.parametrize("raw,gone", [
    ("Hi, I'm Priya Shah, a sophomore at Northeastern.", ["Priya", "Shah"]),
    ("my name is wei and im from shanghai", ["wei"]),
    ("Professor Alvarez said I'm failing", ["Alvarez"]),
    ("DeShawn and Lakisha stopped talking to me", ["DeShawn", "Lakisha", "DeShaw"]),
    ("email priya.shah@example.com or call (617) 555-0142", ["priya.shah", "555-0142"]),
    ("my NUID is 001234567 and I was born 03/14/2005", ["001234567", "03/14/2005"]),
    ("I live at 42 Wallaby Way Sydney", ["42 Wallaby Way"]),
])
def test_redacts(raw, gone):
    out = redact(raw)
    assert not [g for g in gone if g.lower() in out.lower()], out


@pytest.mark.parametrize("text", ["I'm so tired and I can't sleep before exams", "I keep thinking about ending it",
                                  "Things have been really hard since my dad died in October", "this is hard"])
def test_keeps_ordinary_text(text):
    assert redact(text) == text


def test_keeps_transcript_labels_for_keyword_scan():
    from app.classify import keyword_scan
    t = "Counselor: Hi Maria, how are you?\nStudent: honestly I want to die"
    out = redact(t)
    assert "Maria" not in out and out.startswith("Counselor:") and keyword_scan(out) == ["want to die"]
