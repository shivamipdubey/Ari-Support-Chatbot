"""PII redaction before any text reaches the model or the stored conversation (Phase 5, Layer 1).

Names: a local NER model (dslim/bert-base-NER through transformers, already a dependency; nothing leaves the laptop)
plus name-introduction phrases in any case. Regex for emails, phones, student ids, full dates, street addresses.
ponytail: NER misses lowercase names outside an introduction ("my roommate jake"); Presidio or a name list is the
upgrade if that matters. Places and organizations are kept: they carry campus context, not identity."""
import re, threading
from functools import lru_cache
from app import config

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")
DATE = re.compile(r"\b\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)?\d{2}\b")
STUDENT_ID = re.compile(r"\b\d{7,10}\b")
ADDRESS = re.compile(r"\b\d{1,5}\s+(?:[A-Za-z]+\s+){1,3}(?:st|street|ave|avenue|rd|road|blvd|boulevard|dr|drive|ln|lane|"
                     r"way|ct|court|pl|place|ter|terrace)\b\.?", re.IGNORECASE)
INTRO = re.compile(r"\b(my name is|my name's|call me)\s+([A-Za-z][A-Za-z'-]+)(\s+[A-Z][A-Za-z'-]+)?",
                   re.IGNORECASE)
TAGS = {"[NAME]", "[EMAIL]", "[PHONE]", "[DATE]", "[ID]", "[ADDRESS]"}


_LOCK = threading.Lock()   # batch runs call redact from several threads


@lru_cache(maxsize=1)
def ner():
    from transformers import pipeline, logging
    logging.set_verbosity_error()
    return pipeline("token-classification", model=config.SETTINGS["ner_model"], aggregation_strategy="simple")


def names(text):
    """Character spans of person names, widened to whole words (the tokenizer can split 'DeShawn').
    Line by line, so long transcripts stay inside the model's 512-token window."""
    spans, off = [], 0
    for line in text.split("\n"):
        spans += [(s + off, t + off) for s, t in _line_names(line)]
        off += len(line) + 1
    return spans


def _line_names(text):
    spans = []
    if not text.strip():
        return spans
    with _LOCK:
        found = ner()(text[:2000])
    for e in found:
        if e["entity_group"] == "PER" and e["score"] >= config.SETTINGS["ner_min_score"]:
            s, t = e["start"], e["end"]
            while s > 0 and text[s - 1].isalnum(): s -= 1
            while t < len(text) and (text[t].isalnum() or text[t] in "'-"): t += 1
            spans.append((s, t))
    return spans


def redact(text, use_ner=True):
    if not text:
        return text
    text = EMAIL.sub("[EMAIL]", text)
    text = PHONE.sub("[PHONE]", text)
    text = DATE.sub("[DATE]", text)
    text = STUDENT_ID.sub("[ID]", text)
    text = ADDRESS.sub("[ADDRESS]", text)
    text = INTRO.sub(lambda m: f"{m.group(1)} [NAME]", text)
    if use_ner and any(ch.isupper() for ch in text):
        for s, t in sorted(names(text), reverse=True):
            if text[s:t] not in TAGS and "NAME" not in text[s:t]:
                text = text[:s] + "[NAME]" + text[t:]
    return re.sub(r"\[NAME\](?:\s+\[NAME\])+", "[NAME]", text)
