"""Rule-based intent + slot extraction. Pure Python, so it starts fast on free hosting."""

import re

from . import nlu_nltk

WORDS = {
    "a": 1,
    "an": 1,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "fifteen": 15,
    "twenty": 20,
    "thirty": 30,
    "forty five": 45,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
}
UNITS = {"second": 1, "sec": 1, "minute": 60, "min": 60, "hour": 3600, "hr": 3600}
NUM = r"(?:\d+(?:\.\d+)?|" + "|".join(sorted(WORDS, key=len, reverse=True)) + r")"
DURATION = re.compile(rf"\b({NUM})\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?)\b", re.I)


def clean(text):
    text = re.sub(r"\s+", " ", (text or "").replace("’", "'")).strip()
    return text.rstrip(" ?!.,")


def normalize(text):
    return re.sub(r"[^a-z0-9 ]", "", clean(text).lower().replace("-", " ")).strip()


def parse_duration(text):
    """Return (seconds, text_without_the_duration)."""
    text = re.sub(r"\bhalf an hour\b", "30 minutes", text, flags=re.I)
    text = re.sub(r"\b(an|one) hour and a half\b", "90 minutes", text, flags=re.I)
    total = 0.0
    for number, unit in DURATION.findall(text):
        number = number.lower()
        value = WORDS[number] if number in WORDS else float(number)
        total += value * UNITS[unit.lower().rstrip("s")]
    rest = DURATION.sub("", text)
    rest = re.sub(
        r"\b(in|after|for)\b\s*(and\b\s*)?(?=$|to\b|that\b)", "", rest.strip(), flags=re.I
    )
    return int(total), re.sub(r"\s+", " ", rest).strip()


def spoken_to_email(text):
    """'john dot doe at gmail dot com' -> 'john.doe@gmail.com'."""
    t = f" {text.lower().strip()} "
    for word, symbol in (
        (" at the rate ", "@"),
        (" at ", "@"),
        (" dot ", "."),
        (" underscore ", "_"),
        (" dash ", "-"),
    ):
        t = t.replace(word, symbol)
    return t.replace(" ", "").rstrip(".")


def _email_slots(text):
    parts = re.split(
        r"\b(?:saying|that says|with (?:the )?message|message|body)\b", text, maxsplit=1, flags=re.I
    )
    head = parts[0]
    body = parts[1].strip(" :,") if len(parts) > 1 else ""
    subject = ""
    match = re.search(r"\b(?:with (?:the )?)?subject\b(.*)$", head, re.I)
    if match:
        subject, head = match.group(1).strip(), head[: match.start()]
    match = re.search(r"\bto\b(.*)$", head, re.I) or re.search(r"\be-?mail\b(.*)$", head, re.I)
    to = match.group(1).strip() if match else ""
    return {"to": to, "subject": subject, "body": body}


def math_expression(low):
    """Return an arithmetic expression for phrases like 'add 5 and 10', else None."""
    n = r"(-?\d+(?:\.\d+)?)"
    for pattern, template in (
        (rf"add {n} (?:and|to|with|\+|plus) {n}", "{0} + {1}"),
        (rf"(?:the )?sum of {n} and {n}", "{0} + {1}"),
        (rf"subtract {n} from {n}", "{1} - {0}"),
        (rf"subtract {n} (?:and|-|minus) {n}", "{0} - {1}"),
        (rf"multiply {n} (?:by|and|with|x|\*|times) {n}", "{0} * {1}"),
        (rf"divide {n} (?:by|/) {n}", "{0} / {1}"),
    ):
        match = re.fullmatch(rf"(?:what(?:'s| is) )?{pattern}", low)
        if match:
            return template.format(*match.groups())
    # Anything else: strip the lead-in, then require only numbers and operators.
    expr = re.sub(r"^(?:calculate|compute|solve|add|what(?:'s| is)|how much is)\s+", "", low)
    operator = r"(?:\+|-|\*|/|x|×|÷|\^|plus|minus|times|multiplied by|divided by|percent of|% of)"
    number = r"\(*\s*-?\d+(?:\.\d+)?\s*\)*"
    if re.fullmatch(rf"{number}(?:\s*{operator}\s*{number})+", expr):
        return expr
    return None


def parse(transcript):
    """Return (intent, slots)."""
    text = clean(transcript)
    low = text.lower()
    low = re.sub(r"^(?:(?:hey|ok|okay) )?nova[, ]*", "", low)
    text = text[len(text) - len(low) :] if low else ""
    low = re.sub(r"^(?:please |can you |could you |would you )+", "", low)
    text = text[len(text) - len(low) :] if low else ""

    if not low:
        return "greet", {}
    if re.search(
        r"\bhow (are|r) (you|u|ya)\b|\bhow('s| is) it going\b|\bwhat'?s up\b|\bhow do you do\b", low
    ):
        return "smalltalk", {"kind": "how_are_you"}
    if re.fullmatch(r"(thanks|thank you|thank u|thx|cheers)( a lot| so much| nova)?", low):
        return "smalltalk", {"kind": "thanks"}
    if re.fullmatch(r"(bye|goodbye|good night|see you|see ya)( nova)?", low):
        return "smalltalk", {"kind": "bye"}
    if re.fullmatch(r"(who are you|what is your name|what's your name|your name)", low):
        return "smalltalk", {"kind": "name"}
    if re.fullmatch(
        r"(hi|hello|hey|namaste|good (morning|afternoon|evening))( there| nova| everyone| friend)?",
        low,
    ):
        return "greet", {}
    if re.fullmatch(r"(help|what can you do|what are your (features|skills))", low):
        return "help", {}
    if re.search(r"\b(cancel|clear|delete|stop)\b.*\b(reminders?|timers?|alarms?)\b", low):
        return "cancel_reminders", {}
    # Email and reminders go first: their message text may mention weather, time, etc.
    if re.match(r"(send|write|compose|draft)\b.*\be-?mail\b|e-?mail\b", low):
        return "send_email", _email_slots(text)
    if re.match(r"(remind me\b|(set|start|create)\b.*\b(timer|reminder|alarm)\b)", low):
        seconds, rest = parse_duration(text)
        message = re.sub(
            r"^(remind me|(set|start|create)\s+(an?\s+)?.*?\b(timer|reminder|alarm))\b",
            "",
            rest,
            flags=re.I,
        )
        message = re.sub(r"^\s*(to|that|for|about)\b", "", message, flags=re.I).strip(" ,")
        return "set_reminder", {"seconds": seconds, "message": message}
    if re.search(
        r"\b(weather|forecast|temperature|how (hot|cold) is it|is it raining)\b", low
    ) and not re.match(r"(search|google|youtube|play)\b", low):
        match = re.search(r"\b(?:in|at|for|of)\s+([^\d]+)$", text, re.I)
        city = match.group(1) if match else ""
        city = re.sub(r"\b(today|tonight|right now|now|currently|please)\b", "", city, flags=re.I)
        return "get_weather", {"city": city.strip(" ,")}
    if re.fullmatch(
        r"(what('s| is)? ?(the )?(current )?time( is it)?( now| right now)?|"
        r"(tell me )?the time|time now|what time is it( now)?)",
        low,
    ):
        return "get_time", {}
    if re.fullmatch(
        r"(what('s| is) (the |today's )?(date|day)( today| is it( today)?)?|"
        r"what (day|date) is (it|today)( today)?|(tell me )?(the |today's )date)",
        low,
    ):
        return "get_date", {}
    match = re.match(r"(?:play|search youtube for|youtube)\s+(.+?)(?: on youtube)?$", low)
    if match:
        return "youtube", {"query": text[match.start(1) : match.end(1)]}
    match = re.match(
        r"(?:search(?: the web| google| online)?(?: for)?|google|look up)\s+(.+)$", low
    )
    if match:
        return "web_search", {"query": text[match.start(1) :]}
    expression = math_expression(low)
    if expression:
        return "calculate", {"expression": expression}
    if re.match(r"(do|does|did|is|are|can|which|should|will|would)\b", low):
        guess = nlu_nltk.classify(text)
        if guess:
            return guess
    if re.match(
        r"(who|what|when|where|why|how|which|is|are|can|does|do|did|tell me about|"
        r"explain|define)\b",
        low,
    ):
        return "ask_question", {"question": text}
    guess = nlu_nltk.classify(text)  # NLTK fallback for phrasings the rules miss
    return guess if guess else ("unknown", {"text": text})
