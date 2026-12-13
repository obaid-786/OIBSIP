import logging
import os
import time
from collections import defaultdict

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

from assistant import brain

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("assistant")

app = Flask(__name__, static_folder="public", static_url_path="")
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
_hits = defaultdict(list)


def too_many(ip, limit=30, window=60):
    now = time.time()
    if len(_hits) > 5000:
        _hits.clear()
    _hits[ip] = [t for t in _hits[ip] if now - t < window]
    _hits[ip].append(now)
    return len(_hits[ip]) > limit


@app.get("/")
def index():
    return send_from_directory("public", "index.html")


@app.get("/api/config")
def public_config():
    """Only public values: the Google client ID is safe to expose to the browser."""
    return jsonify(google_client_id=os.getenv("GOOGLE_CLIENT_ID", ""))


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/api/ask")
def ask():
    if too_many(request.remote_addr):
        return jsonify(brain.respond("Too many requests. Please wait a minute.", "error")), 429
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("text"), str):
        return jsonify(brain.respond("I didn't receive any text.", "error")), 400
    pending = data.get("pending")
    history = data.get("history")
    try:
        result = brain.handle(
            data["text"],
            timezone=str(data.get("timezone") or "Asia/Kolkata"),
            pending=pending if isinstance(pending, dict) else None,
            passcode=str(data.get("passcode") or ""),
            google_token=str(data.get("google_token") or "")[:4096],
            history=history if isinstance(history, list) else [],
        )
    except Exception as exc:  # last-resort guard; log the type only, never the transcript
        log.error("Skill failure: %s", type(exc).__name__)
        result = brain.respond("Something went wrong.", "error")
    return jsonify(result)


if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", "5000")))
