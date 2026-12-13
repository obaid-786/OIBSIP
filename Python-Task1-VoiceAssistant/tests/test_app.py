from unittest.mock import MagicMock, patch

import pytest
import requests

from app import _hits, app
from assistant import brain
from assistant.skills import calculator, email_skill, qa, weather

DRAFT = {"to": "a@b.com", "subject": "", "body": "hi"}


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in (
        "WEATHER_API_KEY",
        "GROQ_API_KEY",
        "APP_PASSCODE",
        "BREVO_API_KEY",
        "EMAIL_USER",
        "EMAIL_PASS",
        "EMAIL_ALLOWED_RECIPIENTS",
    ):
        monkeypatch.delenv(name, raising=False)
    brain._attempts.clear()
    _hits.clear()


def fake(status=200, data=None):
    response = MagicMock(status_code=status)
    response.json.return_value = data
    return response


def test_pages_and_api():
    client = app.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/app.js").status_code == 200
    assert client.get("/health").json == {"status": "ok"}
    assert client.post("/api/ask", json={"text": "hello"}).json["intent"] == "greet"
    assert client.post("/api/ask", data="junk").status_code == 400


def test_weather_both_providers(monkeypatch):
    geo = fake(data={"results": [{"name": "Pune", "latitude": 1, "longitude": 2}]})
    now = fake(
        data={
            "current": {
                "temperature_2m": 27.4,
                "relative_humidity_2m": 60,
                "wind_speed_10m": 9,
                "weather_code": 2,
            }
        }
    )
    with patch.object(weather.requests, "get", side_effect=[geo, now]):
        assert "27°C in Pune" in weather.get_weather("Pune")
    monkeypatch.setenv("WEATHER_API_KEY", "x")
    with patch.object(weather.requests, "get", return_value=fake(404)):
        assert "couldn't find" in weather.get_weather("Nowhere")
    with patch.object(weather.requests, "get", side_effect=requests.Timeout):
        assert "couldn't reach" in weather.get_weather("Pune")


def test_qa():
    assert "Tokyo" in qa.answer("What is the capital of Japan?")
    assert qa.local_answer("what is the capital of spain") is None
    with patch.object(qa.requests, "get", side_effect=requests.ConnectionError):
        assert qa.answer("who is zzz") == "I couldn't find an answer to that."


def test_calculator_is_safe():
    assert calculator.calculate("25 times 4") == "The answer is 100."
    assert calculator.calculate("20 percent of 500") == "The answer is 100."
    for bad in ("__import__('os')", "9^9^9", "1/0"):
        assert "answer is" not in calculator.calculate(bad)


def test_reminder_and_custom():
    result = brain.handle("remind me in 30 seconds to stretch")
    assert result["action"] == {"type": "reminder", "seconds": 30, "message": "stretch"}
    assert brain.handle("Open YouTube.")["action"]["url"] == "https://youtube.com"


def test_email_needs_confirmation_and_passcode(monkeypatch):
    with patch.object(email_skill, "send_email", return_value=(True, "sent")) as send:
        result = brain.handle("email a at b dot com saying hi")
        assert result["action"]["email"] == DRAFT
        send.assert_not_called()
        assert "disabled" in brain.handle("yes", pending=DRAFT)["reply"]
        monkeypatch.setenv("APP_PASSCODE", "secret")
        assert "passcode" in brain.handle("yes", pending=DRAFT, passcode="no")["reply"]
        assert "cancelled" in brain.handle("no", pending=DRAFT)["reply"]
        send.assert_not_called()
        assert brain.handle("yes", pending=DRAFT, passcode="secret")["reply"] == "sent"
        monkeypatch.setenv("EMAIL_ALLOWED_RECIPIENTS", "only@me.com")
        assert "allowed" in brain.handle("yes", pending=DRAFT, passcode="secret")["reply"]
        send.assert_called_once()


def test_brevo_used_when_configured(monkeypatch):
    monkeypatch.setenv("EMAIL_USER", "me@x.com")
    monkeypatch.setenv("BREVO_API_KEY", "k")
    with patch.object(email_skill.requests, "post", return_value=fake()) as post:
        assert email_skill.send_email("a@b.com", "s", "b")[0]
    assert "api.brevo.com" in post.call_args.args[0]


@pytest.mark.parametrize(
    "phrase,result",
    [
        ("add 5 + 10", 15),
        ("Add 5 and 10.", 15),
        ("add 5 to 10", 15),
        ("5 + 10", 15),
        ("what is 5 plus 10", 15),
        ("sum of 5 and 10", 15),
        ("subtract 3 from 10", 7),
        ("multiply 4 by 5", 20),
        ("divide 10 by 2", 5),
        ("what is 20 percent of 500", 100),
    ],
)
def test_spoken_maths(phrase, result):
    assert brain.handle(phrase)["reply"].rstrip(".") == f"The answer is {result}"


def test_add_without_numbers_is_not_maths():
    assert brain.parse("add milk to my list")[0] != "calculate"


@pytest.mark.parametrize(
    "phrase,word",
    [
        ("hello how r u", "great"),
        ("how are you", "great"),
        ("Hey Nova, what's up", "great"),
        ("thank you", "welcome"),
        ("bye", "Goodbye"),
        ("what is your name", "Nova"),
    ],
)
def test_small_talk(phrase, word):
    assert word in brain.handle(phrase)["reply"]


def test_email_asks_for_missing_details_step_by_step():
    first = brain.handle("write an email")
    assert first["action"]["type"] == "email_draft"
    second = brain.handle("Uber 60 at the rate Gmail dot com", pending=first["action"]["email"])
    assert second["action"]["email"]["to"] == "uber60@gmail.com"
    third = brain.handle("hello there", pending=second["action"]["email"])
    assert third["action"]["type"] == "confirm_email"
    assert third["action"]["email"]["body"] == "hello there"


def test_lone_address_starts_email_and_cancel_works():
    result = brain.handle("Uber 60 at the rate Gmail dot com.")
    assert result["action"]["email"]["to"] == "uber60@gmail.com"
    assert "cancelled" in brain.handle("cancel", pending=result["action"]["email"])["reply"]
    bad = brain.handle("blah", pending={"stage": "need_to", "to": "", "subject": "", "body": ""})
    assert bad["action"]["type"] == "email_draft"


@pytest.mark.parametrize(
    "phrase",
    [
        "yes send it right now",
        "Yes, please send it.",
        "yeah go ahead",
        "sure",
        "okay send",
        "send it now",
        "go ahead",
    ],
)
def test_natural_yes(phrase, monkeypatch):
    monkeypatch.setenv("APP_PASSCODE", "secret")
    with patch.object(email_skill, "send_email", return_value=(True, "sent")):
        assert brain.handle(phrase, pending=DRAFT, passcode="secret")["reply"] == "sent"


@pytest.mark.parametrize(
    "phrase", ["no", "no don't send it", "cancel it", "never mind", "don't send"]
)
def test_natural_no(phrase):
    assert "cancelled" in brain.handle(phrase, pending=DRAFT)["reply"]


def test_unclear_answer_keeps_draft():
    result = brain.handle("hmm maybe", pending=DRAFT)
    assert result["action"]["type"] == "confirm_email"


def test_gmail_smtp_path_logs_in_and_sends(monkeypatch):
    monkeypatch.setenv("EMAIL_USER", "me@gmail.com")
    monkeypatch.setenv("EMAIL_PASS", "abcd efgh ijkl mnop")
    with patch.object(email_skill.smtplib, "SMTP") as smtp_class:
        smtp = smtp_class.return_value.__enter__.return_value
        ok, message = email_skill.send_email("you@x.com", "Hi", "how are you")
    assert ok and "sent" in message
    smtp_class.assert_called_once_with("smtp.gmail.com", 587, timeout=15)
    smtp.starttls.assert_called_once()
    smtp.login.assert_called_once_with("me@gmail.com", "abcdefghijklmnop")
    sent = smtp.send_message.call_args.args[0]
    assert sent["To"] == "you@x.com" and "how are you" in sent.get_content()


def _decode_raw(call):
    import base64

    raw = call.kwargs["json"]["raw"]
    return base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).decode()


def test_google_signed_in_user_sends_from_own_gmail(monkeypatch):
    monkeypatch.setenv("EMAIL_ALLOWED_RECIPIENTS", "someone@else.com")  # owner rule must not apply
    with patch.object(email_skill.requests, "post", return_value=fake(200)) as post:
        result = brain.handle("yes send it", pending=DRAFT, google_token="tok123")
    assert "sent from your Gmail" in result["reply"]
    call = post.call_args
    assert "gmail.googleapis.com" in call.args[0]
    assert call.kwargs["headers"]["Authorization"] == "Bearer tok123"
    mail = _decode_raw(call)
    assert "To: a@b.com" in mail and "hi" in mail


@pytest.mark.parametrize(
    "status,word",
    [(401, "expired"), (403, "permission"), (429, "too fast"), (500, "couldn't send")],
)
def test_google_error_messages(status, word):
    with patch.object(email_skill.requests, "post", return_value=fake(status)):
        assert word in brain.handle("yes", pending=DRAFT, google_token="t")["reply"]


def test_google_network_error_and_no_token_leak(caplog):
    with patch.object(email_skill.requests, "post", side_effect=requests.ConnectionError):
        reply = brain.handle("yes", pending=DRAFT, google_token="supersecrettoken")["reply"]
    assert "couldn't reach Gmail" in reply
    assert "supersecrettoken" not in caplog.text


def test_google_rate_limit():
    brain._google_attempts.clear()
    with patch.object(email_skill.requests, "post", return_value=fake(200)):
        replies = [
            brain.handle("yes", pending=DRAFT, google_token="same")["reply"] for _ in range(11)
        ]
    assert "hourly email limit" in replies[-1] and "sent" in replies[0]


def test_desktop_ignores_google_token_and_site_without_login_is_disabled():
    assert "disabled" in brain.handle("yes", pending=DRAFT)["reply"]
    with patch.object(email_skill, "send_email", return_value=(True, "smtp sent")):
        assert (
            brain.handle("yes", pending=DRAFT, trusted=True, google_token="x")["reply"]
            == "smtp sent"
        )


def test_api_passes_token_and_exposes_only_client_id(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "abc.apps.googleusercontent.com")
    client = app.test_client()
    assert client.get("/api/config").json == {"google_client_id": "abc.apps.googleusercontent.com"}
    with patch.object(email_skill.requests, "post", return_value=fake(200)) as post:
        out = client.post(
            "/api/ask", json={"text": "yes", "pending": DRAFT, "google_token": "tok"}
        ).json
    assert "sent from your Gmail" in out["reply"]
    assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer tok"


def test_full_command_while_asked_for_recipient_starts_over():
    first = brain.handle("write an email")
    assert first["action"]["email"]["stage"] == "need_to"
    out = brain.handle(
        "Email ds8933144@gmail.com saying What is your bearing today?",
        pending=first["action"]["email"],
    )
    assert out["action"]["type"] == "confirm_email"
    assert out["action"]["email"]["to"] == "ds8933144@gmail.com"
    assert out["action"]["email"]["body"] == "What is your bearing today"


def test_full_command_while_asked_for_message_starts_over():
    ask = brain.handle("email ds8933144@gmail.com")
    assert ask["action"]["email"]["stage"] == "need_body"
    out = brain.handle("email a@b.com saying hello", pending=ask["action"]["email"])
    assert out["action"]["email"]["to"] == "a@b.com" and out["action"]["type"] == "confirm_email"


@pytest.mark.parametrize(
    "said",
    [
        "ds8933144@gmail.com",
        "Ds8933144@gmail.com.",
        "ds8933144@gmail.com?",
        "to ds8933144@gmail.com",
        "it is Ds8933144@Gmail.com please",
        "ds8933144 at the rate gmail dot com",
        "ds8933144 at gmail dot com.",
    ],
)
def test_recipient_is_found_in_many_forms(said):
    assert email_skill.resolve_recipient(said) == "ds8933144@gmail.com"


def test_bad_recipients_are_rejected():
    for said in ("hello there", "ds8933144", "@gmail.com", ""):
        assert email_skill.resolve_recipient(said) is None