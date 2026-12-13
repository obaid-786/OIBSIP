"""Test email on its own, step by step.   Usage:  python check_email.py [recipient]

Uses the same smtplib login as the assistant and prints exactly which step fails.
It never prints your password.
"""

import os
import smtplib
import sys
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()
user = os.getenv("EMAIL_USER", "").strip()
password = os.getenv("EMAIL_PASS", "").replace(" ", "")
recipient = sys.argv[1] if len(sys.argv) > 1 else user


def fail(step, exc, hint):
    print(f"  FAILED at {step}: {type(exc).__name__}: {exc}")
    print(f"  Hint: {hint}")
    sys.exit(1)


print("1. Reading .env")
print(f"   EMAIL_USER set: {bool(user)}")
print(f"   EMAIL_PASS set: {bool(password)} (length {len(password)}; a Gmail app password is 16)")
if not user or not password:
    sys.exit("  Put EMAIL_USER and EMAIL_PASS in the .env file next to this script, then retry.")
if os.getenv("BREVO_API_KEY"):
    print("   WARNING: BREVO_API_KEY is set, so the assistant will use Brevo, not Gmail.")
    print("   Clear BREVO_API_KEY in .env if you want the smtplib/Gmail path.")
if len(password) != 16:
    print(
        "   WARNING: this is not 16 characters. Use a Gmail APP password, not your login password."
    )

print("2. Connecting to smtp.gmail.com:587")
try:
    smtp = smtplib.SMTP("smtp.gmail.com", 587, timeout=15)
except OSError as exc:
    fail(
        "connect",
        exc,
        "No internet, or a firewall/school network is blocking port 587. " "Try a phone hotspot.",
    )
try:
    print("3. Starting TLS")
    smtp.starttls()
    print("4. Logging in")
    smtp.login(user, password)
except smtplib.SMTPAuthenticationError as exc:
    fail(
        "login",
        exc,
        "Wrong app password. Turn on 2-Step Verification, create an App password "
        "at myaccount.google.com/apppasswords, and paste the 16 letters.",
    )
except (smtplib.SMTPException, OSError) as exc:
    fail("TLS/login", exc, "Network problem; retry or use another network.")

print(f"5. Sending a test email to {recipient}")
message = EmailMessage()
message["From"], message["To"], message["Subject"] = user, recipient, "Nova test email"
message.set_content("If you can read this, Nova's email setup works end to end.")
try:
    smtp.send_message(message)
except smtplib.SMTPException as exc:
    fail("send", exc, "Check the recipient address.")
finally:
    try:
        smtp.quit()
    except smtplib.SMTPException:
        pass
print("SUCCESS: email sent. Check the inbox (and Spam) of", recipient)