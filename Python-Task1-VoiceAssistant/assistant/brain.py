"""Turn a sentence into {reply, intent, action}. No microphone or speaker code here."""

import hashlib
import hmac
import logging
import os
import time
from urllib.parse import quote_plus

from .config import CONFIG
from .intent_parser import normalize, parse
from .skills import calculator, email_skill, qa, time_date, weather

log = logging.getLogger("assistant")
HELP = (
    "I can tell the time and date, check weather, set reminders, send email, search the web, "
    "play YouTube, do maths and answer questions."
)
YES = {"yes", "yes send it", "send it", "send", "yeah", "yep", "confirm", "ok send it"}
NO = {"no", "cancel", "dont send", "do not send", "no dont send it", "stop"}
_google_attempts = {}
_attempts = []  # timestamps of email attempts, for rate limiting


def respond(reply, intent, action=None):
    return {"reply": reply, "intent": intent, "action": action}


def human_duration(seconds):
    parts = []
    for size, name in ((3600, "hour"), (60, "minute"), (1, "second")):
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count} {name}{'s' if count > 1 else ''}")
    return " and ".join(parts)


def _google_rate_limited(token):
    """At most 10 emails per hour per signed-in session."""
    key = hashlib.sha256(token.encode()).hexdigest()[:16]
    now = time.time()
    if len(_google_attempts) > 1000:
        _google_attempts.clear()
    recent = [t for t in _google_attempts.get(key, []) if now - t < 3600]
    limited = len(recent) >= 10
    if not limited:
        recent.append(now)
    _google_attempts[key] = recent
    return limited


def _confirm_email(pending, passcode, trusted, google_token=""):
    """Send a confirmed email. 'trusted' is True only for the local desktop app."""
    to = str(pending.get("to", ""))
    body = str(pending.get("body", ""))[:2000]
    subject = str(pending.get("subject", ""))[:150].replace("\n", " ").replace("\r", " ")
    subject = subject or "Message from Nova"
    if not email_skill.ADDRESS.match(to) or not body:
        return respond("That email is incomplete, so I didn't send it.", "send_email")
    if google_token and not trusted:
        # A signed-in user sends from their own Gmail, so the owner's limits don't apply.
        if _google_rate_limited(google_token):
            return respond("The hourly email limit is reached. Try again later.", "send_email")
        _, message = email_skill.send_via_gmail(google_token, to, subject, body)
        return respond(message, "send_email")
    if not email_skill.allowed(to):
        return respond("That recipient isn't on the allowed list.", "send_email")
    if not trusted:
        expected = os.getenv("APP_PASSCODE", "")
        if not expected:
            hint = " Use Sign in with Google below." if os.getenv("GOOGLE_CLIENT_ID") else ""
            return respond(
                "Email is disabled on this website until you sign in." + hint, "send_email"
            )
        now = time.time()
        _attempts[:] = [t for t in _attempts if now - t < 3600]
        if len(_attempts) >= 10:
            return respond("The hourly email limit is reached. Try again later.", "send_email")
        _attempts.append(now)
        if not hmac.compare_digest(str(passcode or "").encode(), expected.encode()):
            return respond(
                "Please sign in with Google, or enter the passcode in Settings, then ask again.",
                "send_email",
            )
    _, message = email_skill.send_email(to, subject, body)
    return respond(message, "send_email")


def _answer(text):
    """Classify a reply to 'Should I send it?' as 'yes', 'no' or None."""
    said = normalize(text)
    words = said.split()
    if not words:
        return None
    if (
        words[0] in ("no", "nope", "nah", "cancel", "stop", "dont", "never", "negative")
        or said.startswith(("do not", "never mind", "dont send", "wait"))
        or "cancel" in words
    ):
        return "no"
    if words[0] in (
        "yes",
        "yeah",
        "yep",
        "yup",
        "sure",
        "ok",
        "okay",
        "confirm",
        "send",
        "affirmative",
    ) or said.startswith(("go ahead", "do it", "please send")):
        return "yes"
    return None


def _email_step(draft):
    """Ask for whatever is still missing, or read the finished draft back for confirmation."""
    draft = {
        "to": draft.get("to", ""),
        "subject": draft.get("subject", ""),
        "body": draft.get("body", ""),
    }
    if not draft["to"]:
        draft["stage"] = "need_to"
        return respond(
            "Who should I email? Say a contact name or the address.",
            "send_email",
            {"type": "email_draft", "email": draft},
        )
    if not draft["body"]:
        draft["stage"] = "need_body"
        return respond(
            f"What should the email to {draft['to']} say?",
            "send_email",
            {"type": "email_draft", "email": draft},
        )
    return respond(
        f"Send an email to {draft['to']} saying: {draft['body']}. Should I send it?",
        "send_email",
        {"type": "confirm_email", "email": draft},
    )


def _custom(text):
    said = normalize(text)
    for command in CONFIG.get("commands", []):
        if isinstance(command, dict) and said and normalize(str(command.get("phrase", ""))) == said:
            return command
    return None


def handle(
    text,
    timezone="Asia/Kolkata",
    pending=None,
    passcode="",
    history=(),
    trusted=False,
    google_token="",
    _depth=0,
):
    text = (text or "").strip()[:500]
    if pending and pending.get("stage") in ("need_to", "need_body"):
        if parse(text)[0] == "send_email":
            pending = None  # a complete new email command replaces the unfinished draft
    if pending and pending.get("stage") in ("need_to", "need_body"):
        said = normalize(text)
        if said in NO or said in ("never mind", "nevermind"):
            return respond("Okay, I cancelled the email.", "send_email")
        draft = {k: pending.get(k, "") for k in ("to", "subject", "body")}
        if pending["stage"] == "need_to":
            to = email_skill.resolve_recipient(text)
            if not to:
                return respond(
                    "I didn't catch a valid address. Try a contact name, or say cancel.",
                    "send_email",
                    {"type": "email_draft", "email": pending},
                )
            draft["to"] = to
        else:
            draft["body"] = text
        return _email_step(draft)
    if pending:
        answer = _answer(text)
        if answer == "yes":
            return _confirm_email(pending, passcode, trusted, google_token)
        if answer == "no":
            return respond("Okay, I cancelled the email.", "send_email")
        if len(text.split()) <= 3 and not parse(text)[0] in ("greet",):
            # Probably a mumbled answer: keep the draft and ask again.
            return respond(
                "Please say yes to send the email, or no to cancel.",
                "send_email",
                {"type": "confirm_email", "email": pending},
            )
        # A longer, unrelated sentence drops the draft and is treated as a new request.

    command = _custom(text)
    if command and _depth == 0:
        action, target = command.get("action"), str(command.get("target", ""))
        if action == "speak":
            return respond(target, "custom")
        if action == "open_url" and target.startswith(("https://", "http://")):
            return respond(
                f"Opening {command['phrase'].replace('open ', '')}.",
                "custom",
                {"type": "open_url", "url": target},
            )
        if action == "run_skill":
            return handle(
                target, timezone, None, passcode, history, trusted, google_token, _depth + 1
            )
        return respond("That custom command is not configured correctly.", "custom")

    intent, slots = parse(text)

    if intent == "greet":
        hour = time_date.now(timezone).hour
        part = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
        return respond(f"Good {part}! How can I help?", intent)
    if intent == "smalltalk":
        replies = {
            "how_are_you": "I'm doing great, thanks for asking! How can I help?",
            "thanks": "You're welcome!",
            "bye": "Goodbye! Talk to you soon.",
            "name": "I'm Nova, your voice assistant.",
        }
        return respond(replies[slots["kind"]], intent)
    if intent == "help":
        return respond(HELP, intent)
    if intent == "get_time":
        return respond(time_date.time_reply(timezone), intent)
    if intent == "get_date":
        return respond(time_date.date_reply(timezone), intent)
    if intent == "calculate":
        return respond(calculator.calculate(slots["expression"]), intent)
    if intent == "get_weather":
        city = slots["city"] or CONFIG.get("home_city", "Mumbai")
        return respond(weather.get_weather(city), intent)
    if intent in ("web_search", "youtube"):
        base = (
            "https://www.youtube.com/results?search_query="
            if intent == "youtube"
            else "https://www.google.com/search?q="
        )
        where = "YouTube" if intent == "youtube" else "the web"
        return respond(
            f"Searching {where} for {slots['query']}.",
            intent,
            {"type": "open_url", "url": base + quote_plus(slots["query"])},
        )
    if intent == "set_reminder":
        seconds = slots["seconds"]
        if not 0 < seconds <= 86400:
            return respond(
                "Tell me a time up to 24 hours, like: remind me in 10 minutes to " "stretch.",
                intent,
            )
        message = slots["message"] or "your timer is up"
        about = f" to {slots['message']}" if slots["message"] else ""
        return respond(
            f"Okay, I'll remind you in {human_duration(seconds)}{about}.",
            intent,
            {"type": "reminder", "seconds": seconds, "message": message},
        )
    if intent == "cancel_reminders":
        return respond("All reminders are cancelled.", intent, {"type": "cancel_reminders"})
    if intent == "send_email":
        to = email_skill.resolve_recipient(slots["to"]) or ""
        return _email_step({"to": to, "subject": slots["subject"], "body": slots["body"]})
    if intent == "ask_question":
        return respond(qa.answer(slots["question"], history), intent)

    lone_address = email_skill.resolve_recipient(text)
    if lone_address:
        return _email_step({"to": lone_address})

    return respond(qa.llm_answer(text, history) or "I'm not sure how to help with that.", "unknown")