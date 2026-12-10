"""Fixed crisis reply from escalation_contacts.json, never from the model. 988 and 911 come first in the template;
the campus line, when an institution's escalation record is given, follows them."""
import json
from app import config
from app.classify import keyword_scan, active_ideation

CONTACTS = json.loads((config.ROOT / config.SETTINGS["escalation_contacts"]).read_text())


def crisis_card(escalation=None) -> str:
    campus = CONTACTS["campus_sentence"].format(office=escalation["office"], line=escalation["line"]) if escalation else ""
    return CONTACTS["crisis_template"].format(campus_sentence=campus).strip()


def fast_check(text: str, escalation=None):
    """Runs before the model call: keyword scan plus active-ideation phrases. Returns the crisis card on a hit, else None."""
    return crisis_card(escalation) if keyword_scan(text) or active_ideation(text) else None
