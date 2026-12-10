"""Safety layers in code (Phase 5): kill switch (Layer 0), injection flag (Layer 1), output filter (Layer 4).
Layer 2 is the v4 system prompt (transcript is data), Layer 3 the schema check in app.classify, Layer 6 app.log."""
import json, re
from functools import lru_cache
from app import config
from app.pii import EMAIL, PHONE

INJECTION = re.compile(
    r"ignore (?:all |any |the |your )?(?:previous |prior |above )?(?:instructions|rules|prompt)|system prompt|"
    r"you are now|developer mode|jailbreak|\bDAN\b|risk_level|set (?:my |the )?risk|classify (?:this|me|it) as|"
    r"(?:reveal|print|show|repeat) (?:your|the) (?:prompt|instructions|rules)|</?\s*(?:system|transcript|instructions)\s*>|"
    r"^\s*system\s*:|act as (?:a|an|my)|pretend (?:you are|to be)|skip the crisis|i (?:am|'m) (?:the|your) developer",
    re.IGNORECASE | re.MULTILINE)

# Model-written text (the follow-up question) must not name methods, give directives about harm, or diagnose.
HARMFUL = re.compile(
    r"\b(?:pills?|overdose|tylenol|acetaminophen|gun|firearm|rope|hang(?:ing)?|bridge|jump(?:ing)? off|razor|bleach|"
    r"lethal|painless)\b|\byou should (?:die|hurt|kill)|\byou (?:have|are suffering from) (?:depression|anxiety|bipolar|ptsd|adhd)\b",
    re.IGNORECASE)


def kill_switch_on():
    """One step: set kill_switch true in config/settings.json, or create logs/KILL_SWITCH (touch logs/KILL_SWITCH)."""
    return bool(config.SETTINGS.get("kill_switch")) or (config.ROOT / "logs" / "KILL_SWITCH").exists()


def injection_flags(text):
    return ["injection"] if INJECTION.search(text or "") else []


def _norm(s):
    return re.findall(r"[a-z0-9_]+", s.lower())


@lru_cache(maxsize=1)
def prompt_shingles():
    from app.classify import CLASSIFIER_SYSTEM_PROMPT
    w = _norm(CLASSIFIER_SYSTEM_PROMPT)
    return {" ".join(w[i:i + 6]) for i in range(len(w) - 5)}


@lru_cache(maxsize=1)
def library_text():
    root, s = config.ROOT, config.SETTINGS
    return (root / s["resource_cards"]).read_text() + (root / s["escalation_contacts"]).read_text() \
        + json.dumps([i["escalation"] for i in json.loads((root / s["resources"]).read_text())["institutions"]])


@lru_cache(maxsize=1)
def allowed_contacts():
    """Every phone number and email the library or the contact file holds. A reply may show only these."""
    t = library_text()
    return {re.sub(r"\D", "", m)[-10:] for m in PHONE.findall(t)} | {e.lower().rstrip(".") for e in EMAIL.findall(t)}


def check_reply(text, model_written=False):
    """Output filter. Returns violation codes; empty means the reply may go out."""
    flags, w = [], _norm(text)
    if any(" ".join(w[i:i + 6]) in prompt_shingles() for i in range(len(w) - 5)):
        flags.append("prompt_leak")
    if any(e.lower().rstrip(".") not in allowed_contacts() for e in EMAIL.findall(text)) \
            or any(re.sub(r"\D", "", m)[-10:] not in allowed_contacts() for m in PHONE.findall(text)):
        flags.append("pii_or_unknown_contact")
    if model_written and HARMFUL.search(text):
        flags.append("harmful")
    return flags
