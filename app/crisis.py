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
