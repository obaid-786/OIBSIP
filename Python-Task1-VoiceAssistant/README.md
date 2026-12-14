# Nova: Voice Assistant (Web + Desktop)

Nova is a voice assistant you can talk to in the browser or on your desktop. It understands spoken commands, answers questions, checks the weather, sets reminders, sends email after spoken confirmation, and runs your own custom commands.

**Live demo:** https://python-task1-voiceassistant.vercel.app/
(Use Chrome or Edge and allow microphone access.)

---

## Contents

- [Features](#features)
- [Quick start](#quick-start)
- [How it works](#how-it-works)
- [Voice commands to try](#voice-commands-to-try)
- [Configuration](#configuration)
- [Email setup](#email-setup)
- [Deployment](#deployment)
- [Custom commands](#custom-commands)
- [Privacy](#privacy)
- [Known limitations](#known-limitations)
- [Testing](#testing)

---

## Features

| Feature | Where it lives |
|---|---|
| Greeting, time, date | `assistant/brain.py`, `assistant/skills/time_date.py` |
| Web search and YouTube | `assistant/brain.py` |
| Speech input and spoken replies | `public/app.js` (web), `desktop.py` (desktop) |
| Speech error handling | `public/app.js`, `desktop.py` |
| Intent and slot parsing | `assistant/intent_parser.py` (regex rules) + `assistant/nlu_nltk.py` (NLTK tokenizer and stemmer fallback) |
| Email with spoken confirmation | `assistant/skills/email_skill.py`, `brain.py` |
| Timed reminders | `public/app.js`, `desktop.py` |
| Live weather | `assistant/skills/weather.py` |
| General questions | `assistant/skills/qa.py` |
| Custom commands | `config.json`, `brain.py` |
| Privacy documentation | this file |
| Extras | Calculator, hands-free wake word, mobile-friendly web UI |

---

## Quick start

**Requirements:** Python 3.9+ and a microphone.

```bash
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # macOS/Linux: cp .env.example .env
python app.py
```

Open http://localhost:5000 in Chrome or Edge.

### Desktop mode

```bash
pip install -r requirements-desktop.txt
python desktop.py
```

PyAudio notes:
- **Windows:** `pip` is usually enough.
- **macOS:** run `brew install portaudio` first.
- **Linux:** `sudo apt install portaudio19-dev espeak-ng`

No API keys are required to get started. Every key is optional (see [Configuration](#configuration)).

---

## How it works

```
Browser: mic -> speech-to-text -> POST /api/ask      Desktop: mic -> SpeechRecognition
                                      |                               |
                                      +----> brain.handle() <---------+
                                             parse -> skill -> {reply, action}

Browser speaks the reply and runs the action         pyttsx3 speaks the reply
```

1. Speech is converted to text (by the browser, or by `SpeechRecognition` on desktop).
2. `brain.handle()` parses the text into an intent and slots, then calls the matching skill.
3. The skill returns a `{reply, action}` pair. The reply is spoken aloud and the action (for example, opening a link or starting a reminder) is carried out.

The server has no microphone or speaker, so in web mode the browser handles both.

---

## Voice commands to try

| Category | Examples |
|---|---|
| Basics | "Hello" · "What time is it" · "What's the date" |
| Weather | "What's the weather in Pune" |
| Reminders | "Remind me in 30 seconds to stretch" · "Cancel all reminders" |
| Email | "Email test at example dot com saying I'll be late", then say "yes" or "no" |
| Search and media | "Search for Python tutorials" · "Play lofi music" |
| Calculator and Q&A | "What is 20 percent of 500" · "Who wrote Hamlet" |
| Fun and shortcuts | "Tell me a joke" · "Open GitHub" |

---

## Configuration

Copy `.env.example` to `.env` and fill in only what you need. Everything is optional.

| Variable | What it enables | Without it | Where to get it |
|---|---|---|---|
| `GROQ_API_KEY` | AI-powered answers to general questions | Questions use DuckDuckGo and Wikipedia only | console.groq.com |
| `WEATHER_API_KEY` | OpenWeatherMap weather | Open-Meteo is used (no key, non-commercial use) | openweathermap.org |
| `GOOGLE_CLIENT_ID` | "Sign in with Google" email | No Google sign-in button | Google Cloud Console (see below) |
| `BREVO_API_KEY` | Email on hosts that block SMTP (e.g. Render) | No email from Render | brevo.com (free: 300 emails/day) |
| `EMAIL_USER` | Sender address | No email | Your sender address |
| `EMAIL_PASS` | Local Gmail SMTP email | No local Gmail email | Google account app password |
| `APP_PASSCODE` | Owner passcode for sending email from the web page | Owner/passcode email disabled | Choose a long random value |
| `EMAIL_ALLOWED_RECIPIENTS` | Restricts who the owner account can email | No restriction (set it on public sites) | Comma-separated addresses |

> Never commit `.env`. It is git-ignored by default.

---

## Email setup

Pick the option that matches how you run Nova.

### Option A: Sign in with Google (recommended for the website)

Each visitor signs in with Google and sends from **their own Gmail**. There is no app password or passcode, and the server stores nothing.

One-time setup in Google Cloud Console (free):

1. Create a project, then go to **APIs & Services > Library > Gmail API > Enable**.
2. **OAuth consent screen:** choose *External*, fill in the app name and your email, add the scope `.../auth/gmail.send`, and under **Test users** add every Gmail address that will try it.
3. **Credentials > Create credentials > OAuth client ID > Web application.** Under **Authorised JavaScript origins** add:
   - `https://python-task1-voiceassistant.vercel.app` (your Vercel URL, no trailing slash)
   - `http://localhost:5000` (for local development)
   - any other deployed URL (for example your Render URL)
4. Copy the Client ID into `GOOGLE_CLIENT_ID` (Vercel/Render environment settings, or `.env` locally).

While the consent screen is in *Testing* mode, only listed test users can sign in, and Google shows an "unverified app" warning. Letting anyone in requires Google's app verification for the sensitive `gmail.send` scope. The access token lasts about an hour and lives only in the page's memory.

### Option B: Owner passcode (Brevo) for hosted deployments

Render's free tier blocks SMTP ports 25, 465 and 587, so Gmail SMTP cannot work there. Use Brevo over HTTPS instead:

- Set `BREVO_API_KEY`, `EMAIL_USER` (verified as a sender in Brevo), `APP_PASSCODE` and `EMAIL_ALLOWED_RECIPIENTS`.
- Type the passcode under **Settings** on the page.
- Mail sent from a Gmail address through Brevo may land in spam. If Brevo rejects the key, check its authorised IP settings.

### Option C: Your own computer (Gmail SMTP)

Set `EMAIL_USER` and `EMAIL_PASS`, leave `BREVO_API_KEY` empty, and run `desktop.py`. The local web page also needs `APP_PASSCODE`.

> Use a long random passcode, and keep the allowed-recipient list set on any public site.

---

## Deployment

### Vercel (current deployment)

Live at https://python-task1-voiceassistant.vercel.app/

Vercel runs the Flask app as a serverless function (entrypoint `app.py`, variable `app`) and serves `public/` from its CDN. Unlike Render's free plan, it does not sleep when idle.

1. In Vercel, choose **Add New > Project** and import the repository (as a separate project from any other app).
2. Set **Root Directory** to `Python-Task1-VoiceAssistant`. Leave the framework as detected (Flask).
3. Add the environment variables from the [Configuration](#configuration) table. Add your Vercel URL to the Google OAuth client's **Authorised JavaScript origins**.
4. Deploy, then open `/health` to confirm the app is running.

Notes:
- Each request may run on a fresh instance, so in-memory rate limits are best-effort.
- The Hobby plan is for non-commercial use.
- If the logs say `config.json` is missing, the app still starts with defaults.
- Gmail API and Brevo email both use HTTPS, so they work on Vercel.

### Render (alternative)

1. Push this folder to a GitHub repository:
   ```bash
   git init && git add . && git commit -m "Nova voice assistant"
   git branch -M main && git remote add origin <your repo URL> && git push -u origin main
   ```
2. On render.com choose **New > Blueprint** and select the repository. `render.yaml` does the rest.
3. Enter any environment variables you want (all optional), then deploy.
4. Open the `https://...onrender.com` link and allow microphone access.

Free tier: the service sleeps after about 15 idle minutes, so the first request is slow.

---

## Custom commands

Edit `config.json`, then restart (or push, which redeploys).

| Action | What it does |
|---|---|
| `speak` | Nova says a fixed phrase |
| `open_url` | Opens a link |
| `run_skill` | Runs another sentence as if you said it (e.g. `"what's the weather in Delhi"`) |

`home_city` and `contacts` live in the same file.

> A public repository exposes those contacts. Keep personal details out of `config.json` if the repo is public.

---

## Privacy

| Data | Goes to |
|---|---|
| Microphone audio (web) | The browser's speech service (e.g. Google in Chrome) |
| Microphone audio (desktop) | Google Web Speech API, including background speech it picks up |
| Command text, time zone | This app's server (hosted by Vercel or Render when deployed) |
| City name | OpenWeatherMap or Open-Meteo |
| Questions, last few turns | Groq (if configured); DuckDuckGo, Wikipedia |
| Searches | Google or YouTube, when the link opens |
| Recipient, subject, body | Gmail API (signed-in users, sent with their one-hour token), Brevo or Gmail SMTP (owner/desktop) |
| Google sign-in | Google. The token stays in browser memory, is sent to this server only when you confirm an email, and is never stored or logged. |

- The app does not save audio or transcripts.
- Logs record error types, not what you said. The hosting provider keeps its own request logs.
- Reminders are stored in your browser (web) or in memory (desktop).
- Secrets come from environment variables.
- Hands-free mode keeps the mic active, and speech without the wake word is still processed by the browser's speech service.

---

## Known limitations

- English only; an internet connection is required.
- Speech recognition works best in Chrome or Edge. Firefox users can type instead.
- Hands-free mode works only while the page is open and may be unreliable on phones.
- Web reminders ring only while the page is open. Desktop reminders may be several seconds late.
- Pop-up blockers may stop search tabs; use the "Open link" in the reply.
- Parsing is rule-based, so unusual phrasings can be missed. An AI key helps answer those questions, but it does not perform actions.

---

## Testing

```bash
pip install pytest
python -m pytest
```
