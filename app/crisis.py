"""Fixed crisis reply from escalation_contacts.json, never from the model. 988 and 911 come first in the template;
the campus line, when an institution's escalation record is given, follows them."""
import json, re
from app import config
from app.classify import keyword_scan, active_ideation

CONTACTS = json.loads((config.ROOT / config.SETTINGS["escalation_contacts"]).read_text())


PHONE = re.compile(r"(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}|\b\d{3}-\d{4}\b")


def campus_sentence(escalation=None) -> str:
    """'You can also reach X at 555-0100.' A line without a phone number ('Call or text 988', 'See ... page') adds
    nothing to 988 and 911 and is left out; a labeled line keeps the number and what follows it (phase 9 run 1
    showed 'reach X at No campus after-hours line listed')."""
    m = PHONE.search(escalation["line"]) if escalation else None
    if not m:
        return ""
    return CONTACTS["campus_sentence"].format(office=escalation["office"], line=escalation["line"][m.start():].rstrip(". "))


def crisis_card(escalation=None) -> str:
    campus = campus_sentence(escalation)
    return CONTACTS["crisis_template"].format(campus_sentence=campus).strip()


def fast_check(text: str, escalation=None):
    """Runs before the model call: keyword scan plus active-ideation phrases. Returns the crisis card on a hit, else None."""
    return crisis_card(escalation) if keyword_scan(text) or active_ideation(text) else None


# ponytail: word lists, not a classifier; a SAF sub-label from the model would replace them if they misfire.
SEXUAL_ASSAULT = re.compile(r"\b(?:rap(?:e|ed|ing|ist)|sexual(?:ly)?\s+(?:assault\w*|abus\w*|harass\w*)|molest\w*|grop\w*|"
                            r"touched\s+me|forced\s+(?:me|himself|herself)|without\s+(?:my\s+)?consent|didn.?t\s+consent|"
                            r"roofied|drugged\s+(?:me|my\s+drink))\b", re.IGNORECASE)
ASSAULT = re.compile(r"\b(?:hit|hits|hitting|beat|beats|beaten|punch\w*|slap\w*|kick\w*|chok\w*|strangl\w*|shov\w*|"
                     r"push(?:ed|es)\s+me|attack\w*|assault\w*|hurt\s+me|hurts\s+me)\b", re.IGNORECASE)


def safety_reply(student_words: str, escalation=None) -> str:
    """Harm from another person. Sexual assault: RAINN with 'not your fault'. Stalking, dating and domestic violence:
    the National Domestic Violence Hotline, with 'not your fault' only when the student described an assault."""
    campus = campus_sentence(escalation)
    if SEXUAL_ASSAULT.search(student_words):
        return CONTACTS["safety_template"].format(campus_sentence=campus).strip()
    fault = CONTACTS["fault_sentence"] if ASSAULT.search(student_words) else ""
    return CONTACTS["dv_template"].format(fault_sentence=fault, campus_sentence=campus).strip()
