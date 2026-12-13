"""Answer order: local knowledge base, LLM (optional), DuckDuckGo, Wikipedia."""

import os
import re

import requests

from ..config import KNOWLEDGE
from ..intent_parser import normalize

TIMEOUT = 8
HEADERS = {"User-Agent": "NovaVoiceAssistant/1.0 (student project)"}
FILLER = {"what", "whats", "who", "is", "are", "was", "the", "a", "an", "of", "tell", "me", "about"}
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


def _key(text):
    return frozenset(w for w in normalize(text).split() if w not in FILLER)


def local_answer(question):
    wanted = _key(question)
    for known, answer in KNOWLEDGE.items():
        if wanted and _key(known) == wanted:
            return answer
    return None


def llm_answer(question, history=()):
    key = os.getenv("GROQ_API_KEY")
    if not key:
        return None
    messages = [
        {
            "role": "system",
            "content": "You are Nova, a voice assistant. Answer in at most three short spoken "
            "sentences, plain text only. You cannot perform actions or see live data; "
            "say so if asked. Other parts of the app send email, set reminders and check weather; "
            "never say you cannot send emails, instead tell the user to say: email NAME saying "
            "MESSAGE. If unsure, say you are unsure.",
        }
    ]
    for turn in list(history)[-6:]:
        if (
            isinstance(turn, dict)
            and turn.get("role") in ("user", "assistant")
            and isinstance(turn.get("content"), str)
        ):
            messages.append({"role": turn["role"], "content": turn["content"][:500]})
    messages.append({"role": "user", "content": question})
    try:
        r = requests.post(
            GROQ_URL,
            timeout=15,
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b",
                "messages": messages,
                "max_completion_tokens": 800,
                "reasoning_effort": "low",
            },
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip() or None
    except (requests.RequestException, KeyError, IndexError, ValueError, AttributeError):
        return None


def _shorten(text, limit=320):
    text = re.sub(r"<[^>]+>", "", text).strip()
    out = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if out and len(out) + len(sentence) > limit:
            break
        out = f"{out} {sentence}".strip()
        if out.count(".") >= 2:
            break
    return out[:limit]


def duckduckgo(question):
    try:
        r = requests.get(
            "https://api.duckduckgo.com/",
            headers=HEADERS,
            timeout=TIMEOUT,
            params={"q": question, "format": "json", "no_html": 1},
        )
        r.raise_for_status()
        data = r.json()
        text = data.get("Answer") or data.get("AbstractText")
        return _shorten(text) if isinstance(text, str) and text else None
    except (requests.RequestException, ValueError):
        return None


def wikipedia(question):
    topic = re.sub(
        r"^(who|what|when|where|why|how|which)('s| is| are| was| were)?\s+|"
        r"^(tell me about|explain|define)\s+",
        "",
        question,
        flags=re.I,
    )
    try:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            headers=HEADERS,
            timeout=TIMEOUT,
            params={
                "action": "query",
                "format": "json",
                "generator": "search",
                "gsrsearch": topic,
                "gsrlimit": 1,
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
            },
        )
        r.raise_for_status()
        page = next(iter(r.json()["query"]["pages"].values()))
        extract = _shorten(page.get("extract", ""))
        return (
            f"According to Wikipedia's article on {page['title']}: {extract}" if extract else None
        )
    except (requests.RequestException, KeyError, StopIteration, ValueError):
        return None


def answer(question, history=()):
    return (
        local_answer(question)
        or llm_answer(question, history)
        or duckduckgo(question)
        or wikipedia(question)
        or "I couldn't find an answer to that."
    )
