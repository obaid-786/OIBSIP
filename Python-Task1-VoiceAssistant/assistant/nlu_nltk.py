"""NLTK fallback: tokenize -> stem -> score against each intent's vocabulary.

Runs only when the regex rules in intent_parser.py find nothing, so unusual phrasings such as
"do you happen to know the hour" still reach the right skill. Needs no NLTK data downloads.
"""

import re

from nltk.stem import PorterStemmer
from nltk.tokenize import TreebankWordTokenizer

_stem = PorterStemmer().stem
_tokenize = TreebankWordTokenizer().tokenize

VOCAB = {
    "get_time": ["time", "hour", "clock", "o'clock"],
    "get_date": ["date", "day", "today", "month", "year", "calendar"],
    "get_weather": [
        "weather",
        "climate",
        "rain",
        "sunny",
        "hot",
        "cold",
        "humid",
        "forecast",
        "temperature",
        "umbrella",
        "cloudy",
        "windy",
    ],
    "greet": ["hello", "hi", "hey", "greetings", "namaste"],
    "help": ["help", "abilities", "capable", "features", "skills"],
    "cancel_reminders": ["cancel", "stop", "clear", "forget"],
}
STEMS = {intent: {_stem(w) for w in words} for intent, words in VOCAB.items()}
# Words that must also appear for an intent (stops "stop" alone cancelling reminders).
NEEDS = {"cancel_reminders": {_stem(w) for w in ("reminder", "timer", "alarm")}}


def tokens(text):
    return [_stem(t.lower()) for t in _tokenize(text) if re.search(r"\w", t)]


def classify(text):
    """Return (intent, slots) or None when nothing scores clearly."""
    words = set(tokens(text))
    best, best_score = None, 0
    for intent, stems in STEMS.items():
        score = len(words & stems)
        if intent in NEEDS and not words & NEEDS[intent]:
            score = 0
        if score > best_score:
            best, best_score = intent, score
    if not best:
        return None
    if best == "get_weather":
        match = re.search(
            r"\b(?:in|at|for|of)\s+([A-Za-z][A-Za-z .'-]+?)\s*(?:today|tonight|now|\?|$)",
            text.strip(),
            re.I,
        )
        return best, {"city": match.group(1).strip() if match else ""}
    return best, {}
