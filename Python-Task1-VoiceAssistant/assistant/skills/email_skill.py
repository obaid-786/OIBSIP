"""Brevo HTTPS API (works on free hosting) or Gmail SMTP (works on your own computer)."""

import base64
import logging
import os
import re
import smtplib
from email.message import EmailMessage

import requests

from ..config import CONFIG
from ..intent_parser import spoken_to_email

log = logging.getLogger("assistant")
ADDRESS = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")


FOUND = re.compile(r"[a-z0-9._%+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+", re.I)


def resolve_recipient(spoken):
    """Accept a contact name, a spoken address, or an address inside a longer phrase."""
    spoken = (spoken or "").strip()
    contacts = {k.lower(): v for k, v in CONFIG.get("contacts", {}).items()}
    candidates = [contacts.get(spoken.lower().strip(" .,?!"))]
    found = FOUND.search(spoken)
    if found:  # a typed or clearly recognised address wins over word-by-word conversion
        candidates.append(found.group(0))
    else:
        candidates.append(spoken_to_email(spoken).strip(".,?!;:'\""))
    for candidate in candidates:
        if candidate and ADDRESS.match(candidate.lower()):
            return candidate.lower()
    return None


def allowed(address):
    listed = [
        a.strip().lower() for a in os.getenv("EMAIL_ALLOWED_RECIPIENTS", "").split(",") if a.strip()
    ]
    return not listed or address in listed


def send_email(to, subject, body):
    """Return (ok, spoken_message). Secrets are never logged."""
    sender = os.getenv("EMAIL_USER")
    brevo, password = os.getenv("BREVO_API_KEY"), (os.getenv("EMAIL_PASS") or "").replace(" ", "")
    if not sender or not (brevo or password):
        return False, "Email isn't set up yet."
    try:
        if brevo:
            r = requests.post(
                "https://api.brevo.com/v3/smtp/email",
                timeout=15,
                headers={"api-key": brevo},
                json={
                    "sender": {"email": sender},
                    "to": [{"email": to}],
                    "subject": subject,
                    "textContent": body,
                },
            )
            r.raise_for_status()
        else:
            message = EmailMessage()
            message["From"], message["To"], message["Subject"] = sender, to, subject
            message.set_content(body)
            with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as smtp:
                smtp.starttls()
                smtp.login(sender, password)
                smtp.send_message(message)
    except smtplib.SMTPAuthenticationError:
        log.error("Email login rejected")
        return False, "Gmail rejected the login. Check your app password."
    except (requests.RequestException, smtplib.SMTPException, OSError, ValueError) as exc:
        log.error("Email send failed (%s)", type(exc).__name__)
        return False, "I couldn't send the email."
    return True, "Your email has been sent."


def send_via_gmail(access_token, to, subject, body):
    """Send as the signed-in Google user through the Gmail API. The token is never logged."""
    message = EmailMessage()
    message["To"], message["Subject"] = to, subject
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    try:
        r = requests.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            headers={"Authorization": f"Bearer {access_token}"},
            json={"raw": raw},
            timeout=15,
        )
    except requests.RequestException as exc:
        log.error("Gmail API request failed (%s)", type(exc).__name__)
        return False, "I couldn't reach Gmail. Please try again."
    if r.status_code == 401:
        return False, "Your Google sign-in expired. Please sign in again."
    if r.status_code == 403:
        return (
            False,
            "Google didn't allow sending. Sign in again and tick the permission to send email.",
        )
    if r.status_code == 429:
        return False, "Gmail says you are sending too fast. Try again later."
    if r.status_code >= 400:
        log.error("Gmail API returned %s", r.status_code)
        return False, "Gmail couldn't send the email."
    return True, "Your email has been sent from your Gmail account."