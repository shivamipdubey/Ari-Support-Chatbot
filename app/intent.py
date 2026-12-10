"""Understands 'I want a person' and 'what can you do' by meaning, not exact words.
Uses the sentence model already loaded for retrieval (all-MiniLM-L6-v2): no model API call, a few ms per message.
Crisis language never depends on this: the keyword override and the classifier's risk level handle that."""
import re
from functools import lru_cache
import numpy as np
from app import retrieve

EXAMPLES = {
    "handoff": [
        "talk to a person", "can I talk to a real human", "is there an actual person here", "I want to speak to a counselor",
        "connect me with someone real", "I'd rather talk to a human", "can a counselor message me", "get me a real person please",
        "I don't want to talk to a bot", "are you a real person or a bot", "can someone from the counseling center contact me",
        "I need to talk to an actual counselor", "put me through to staff", "can I chat with a therapist",
        "I need a human being to talk to", "please let me speak with someone",
    ],
    "help": [
        "help", "what can you do", "how does this work", "what is this", "what are you", "how do I use this",
        "what kind of things can you help with", "what should I type", "who are you", "what is this chatbot for",
        "I don't know what to say", "instructions please",
    ],
}
# Messages that sound close but are not requests for a person or for instructions (used to set the threshold).
NEAR_MISSES = [
    "my roommate keeps talking to people at 2am", "I talked to my professor about the exam", "my mom wants me to see a therapist",
    "I can't afford groceries", "help me with my financial aid", "I need help paying rent", "how do I drop a class",
    "I feel like nobody listens to me", "my friend is a counselor at camp", "what time does the library close",
]
THRESHOLD = 0.50
# A person request is worded as a request. This separates "can I speak to staff" (0.57) from statements that
# only mention a counselor, such as "I talked to a counselor last year" (0.72).
REQUEST = re.compile(r"\b(can|could|may|would|i'?d like|i want|i need|i'?d rather|let me|get me|connect me|put me|"
                     r"is there|are you|please|someone)\b", re.IGNORECASE)
SHORT = 14   # words: longer messages are mainly about something else, so they are answered and the person offer is added


@lru_cache(maxsize=1)
def _bank():
    m = retrieve.embedder()
    return {k: m.encode(v, normalize_embeddings=True) for k, v in EXAMPLES.items()}


def score(text: str) -> dict:
    v = retrieve.embedder().encode([text], normalize_embeddings=True)[0]
    return {k: float(np.max(b @ v)) for k, b in _bank().items()}


def detect(text: str) -> str | None:
    """'handoff', 'help' or None."""
    if not text or not text.strip():
        return None
    s = score(text)
    label, best = max(s.items(), key=lambda kv: kv[1])
    if best < THRESHOLD or (label == "handoff" and not REQUEST.search(text)):
        return None
    return label


def is_short(text: str) -> bool:
    return len(text.split()) <= SHORT
