import pytest

from assistant.intent_parser import parse, parse_duration, spoken_to_email

CASES = {
    "greet": ["hello", "hi", "hey there", "Good morning", "namaste", "hey nova"],
    "get_time": [
        "what time is it",
        "What's the time?",
        "tell me the time",
        "time now",
        "what is the current time",
        "Nova, what time is it now",
    ],
    "get_date": [
        "what's the date",
        "what is today's date",
        "what day is it",
        "tell me the date",
        "what date is today",
        "what is the day today",
    ],
    "get_weather": [
        "weather in Mumbai",
        "what's the weather",
        "how is the weather in New Delhi",
        "temperature in Pune right now",
        "give me the forecast for Chennai",
        "is it raining in Kochi",
    ],
    "set_reminder": [
        "remind me in 10 minutes to stretch",
        "set a timer for 5 minutes",
        "remind me to call mom in half an hour",
        "set a 30 second timer",
        "start a timer for one hour",
        "please remind me after 2 hours",
    ],
    "cancel_reminders": ["cancel all reminders", "stop the timer", "clear my reminders"],
    "send_email": [
        "send an email to a@b.com saying hi",
        "email a at b dot com saying hello",
        "write an email to test saying weather is nice",
        "compose email to a@b.com",
    ],
    "web_search": [
        "search for python tutorials",
        "google cricket score",
        "look up black holes",
        "search the web for weather apps",
    ],
    "youtube": ["play lofi music", "search youtube for cooking", "youtube python course"],
    "calculate": ["what is 25 times 4", "calculate 10 + 5", "what's 20 percent of 500"],
    "ask_question": [
        "who wrote Hamlet",
        "what is the capital of Japan",
        "tell me about Mars",
        "why is the sky blue",
        "explain gravity",
    ],
    "unknown": ["banana banana", "purple elephant"],
}


@pytest.mark.parametrize("intent,phrase", [(i, p) for i, phrases in CASES.items() for p in phrases])
def test_intent(intent, phrase):
    assert parse(phrase)[0] == intent


def test_slots():
    assert parse("weather in Mumbai today")[1] == {"city": "Mumbai"}
    assert parse("remind me in 10 minutes to take a break")[1] == {
        "seconds": 600,
        "message": "take a break",
    }
    assert parse("remind me to call mom in half an hour")[1] == {
        "seconds": 1800,
        "message": "call mom",
    }
    assert parse("set a 30 second timer")[1] == {"seconds": 30, "message": ""}
    slots = parse("Send an email to test at example dot com saying I'll be late")[1]
    assert spoken_to_email(slots["to"]) == "test@example.com"
    assert slots["body"] == "I'll be late"


def test_durations():
    assert parse_duration("in 1 hour and 30 minutes")[0] == 5400
    assert parse_duration("an hour")[0] == 3600


@pytest.mark.parametrize(
    "phrase,intent",
    [
        ("do you happen to know the hour", "get_time"),
        ("is it going to be sunny in Jaipur", "get_weather"),
        ("should I carry an umbrella", "get_weather"),
        ("which day of the month is it", "get_date"),
        ("i would like to forget my timer", "cancel_reminders"),
        ("purple elephant", "unknown"),
    ],
)
def test_nltk_fallback(phrase, intent):
    assert parse(phrase)[0] == intent


@pytest.mark.parametrize(
    "phrase",
    [
        "Write an email to ds3389144@gmail.com saying how are you in text",
        "write an email to PSA 93144 at the rate gmail.com saying hi, how are you in Texas",
        "send an email to test saying thank you",
        "email test saying please cancel my reminders",
    ],
)
def test_email_body_not_hijacked(phrase):
    assert parse(phrase)[0] == "send_email"
