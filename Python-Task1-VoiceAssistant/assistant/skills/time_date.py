from datetime import datetime
from zoneinfo import ZoneInfo


def now(timezone):
    try:
        return datetime.now(ZoneInfo(timezone))
    except Exception:  # unknown or missing zone: use the machine's clock
        return datetime.now()


def time_reply(timezone):
    return "It's " + now(timezone).strftime("%I:%M %p").lstrip("0") + "."


def date_reply(timezone):
    today = now(timezone)
    return f"Today is {today:%A}, {today.day} {today:%B %Y}."
