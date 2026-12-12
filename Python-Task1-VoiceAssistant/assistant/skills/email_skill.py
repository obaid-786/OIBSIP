"""Brevo HTTPS API (works on free hosting) or Gmail SMTP (works on your own computer)."""

import os
import re
import smtplib
from email.message import EmailMessage

import requests

from ..config import CONFIG
from ..intent_parser import spoken_to_email

ADDRESS = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")


def resolve_recipient(spoken):
    """Accept a contact name from config.json or a spoken/typed address."""
    contacts = {k.lower(): v for k, v in CONFIG.get("contacts", {}).items()}
    address = contacts.get(spoken.lower().strip()) or spoken_to_email(spoken)
    return address.lower() if ADDRESS.match(address.lower()) else None


def allowed(address):
    listed = [
        a.strip().lower() for a in os.getenv("EMAIL_ALLOWED_RECIPIENTS", "").split(",") if a.strip()
    ]
    return not listed or address in listed


def send_email(to, subject, body):
    """Return (ok, spoken_message). Secrets are never logged."""
    sender = os.getenv("EMAIL_USER")
    brevo, password = os.getenv("BREVO_API_KEY"), os.getenv("EMAIL_PASS")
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
        return False, "Gmail rejected the login. Check your app password."
    except (requests.RequestException, smtplib.SMTPException, OSError, ValueError):
        return False, "I couldn't send the email."
    return True, "Your email has been sent."
