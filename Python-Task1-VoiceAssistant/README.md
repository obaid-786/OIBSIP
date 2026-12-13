# Nova: voice assistant (web + desktop)

## Features
| Requirement | Code |
|---|---|
| Greeting, time, date | `assistant/brain.py`, `assistant/skills/time_date.py` |
| Web search, YouTube | `assistant/brain.py` |
| Speech input and spoken replies | `public/app.js`, `desktop.py` |
| Speech error handling | `public/app.js`, `desktop.py` |
| 1. Intent and slot parsing | `assistant/intent_parser.py` (regex rules) + `assistant/nlu_nltk.py` (NLTK tokenizer and stemmer fallback) |
| 2. Email with spoken confirmation | `assistant/skills/email_skill.py`, `brain.py` |
| 3. Timed reminders | `public/app.js`, `desktop.py` |
| 4. Live weather | `assistant/skills/weather.py` |
| 5. General questions | `assistant/skills/qa.py` |
| 6. Custom commands | `config.json`, `brain.py` |
| 7. Privacy documentation | this file |
| Extras: calculator, hands-free wake word, mobile web UI | |

## Architecture
```
Browser: mic -> speech-to-text -> POST /api/ask      Desktop: mic -> SpeechRecognition
                                      |                               |
                                      +----> brain.handle() <---------+
                                             parse -> skill -> {reply, action}
Browser speaks the reply and runs the action      pyttsx3 speaks the reply
```
The server has no microphone or speaker, so the browser does both.

## Run locally
```
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # macOS/Linux: cp
python app.py                    # open http://localhost:5000 in Chrome or Edge
```
Desktop mode: `pip install -r requirements-desktop.txt`, then `python desktop.py`.
PyAudio: Windows and macOS usually just need pip (macOS: `brew install portaudio` first).
Linux: `sudo apt install portaudio19-dev espeak-ng`.

## Deploy free on Render
1. Push this folder to a GitHub repository (`.env` is ignored; never commit it).
   ```
   git init && git add . && git commit -m "Nova voice assistant"
   git branch -M main && git remote add origin <your repo URL> && git push -u origin main
   ```
2. On render.com choose **New > Blueprint** and select the repository. `render.yaml` does the rest.
3. Enter any environment variables you want (all optional), then deploy.
4. Open the `https://...onrender.com` link. Allow microphone access.

Free tier: the service sleeps after about 15 idle minutes, so the first request is slow.

## Deploy free on Vercel (alternative to Render)
Vercel runs the Flask app as a serverless function (entrypoint `app.py`, variable `app`) and serves
`public/` from its CDN. It does not sleep like Render's free plan.
1. Vercel > **Add New > Project** > import the repository (a second project, separate from any other app).
2. Set **Root Directory** to `Python-Task1-VoiceAssistant`. Leave the framework as detected (Flask).
3. Add the environment variables from the Keys table. Add your Vercel URL to the Google OAuth
   client's **Authorised JavaScript origins**.
4. Deploy, then open `/health`.

Notes: each request may run on a fresh instance, so the in-memory rate limits are best-effort. The
Hobby plan is for non-commercial use. If the logs say `config.json` is missing, the app still
starts with defaults. Gmail-API and Brevo email both use HTTPS, so they work on Vercel too.

## Keys (all optional)
| Variable | Without it | Where to get it |
|---|---|---|
| `GROQ_API_KEY` | Questions use DuckDuckGo/Wikipedia only | console.groq.com |
| `WEATHER_API_KEY` | Weather uses Open-Meteo (no key, non-commercial use) | openweathermap.org |
| `GOOGLE_CLIENT_ID` | No Google sign-in button | Google Cloud Console (see below) |
| `BREVO_API_KEY` | No email from Render | brevo.com (free: 300 emails/day) |
| `EMAIL_USER` | No email | your sender address |
| `EMAIL_PASS` | No local Gmail email | Google account app password |

### Email from the website: Sign in with Google (recommended)
Each visitor signs in with Google and sends from **their own Gmail**. No app password or
passcode, and the server stores nothing.

One-time setup in Google Cloud Console (free):
1. Create a project, then **APIs & Services > Library > Gmail API > Enable**.
2. **OAuth consent screen**: choose External, fill in the app name and your email, add the scope
   `.../auth/gmail.send`, and under **Test users** add every Gmail address that will try it.
3. **Credentials > Create credentials > OAuth client ID > Web application**. Under
   **Authorised JavaScript origins** add your Render URL (for example
   `https://nova.onrender.com`, no trailing slash) and `http://localhost:5000`.
4. Copy the Client ID into `GOOGLE_CLIENT_ID` (Render > Environment, or `.env`).

While the consent screen is in *Testing* mode, only listed test users can sign in and Google shows an
"unverified app" warning. Letting anyone in requires Google's app verification for the sensitive
`gmail.send` scope. The access token lasts about an hour and lives only in the page's memory.

### Email: owner passcode and desktop
Render's free tier blocks SMTP ports 25, 465 and 587, so Gmail SMTP cannot work there.
- **On Render:** set `BREVO_API_KEY`, `EMAIL_USER` (verified as a sender in Brevo),
  `APP_PASSCODE` and `EMAIL_ALLOWED_RECIPIENTS`. Type the passcode under Settings on the page.
  Mail sent from a Gmail address through Brevo may land in spam. If Brevo rejects the key,
  check its authorised IP settings.
- **On your computer:** set `EMAIL_USER` and `EMAIL_PASS`, leave `BREVO_API_KEY` empty, and use
  `desktop.py`. The local web page also needs `APP_PASSCODE`.

Use a long random passcode, and keep the allowed-recipient list set on a public site.

## Voice commands to try
- "Hello" / "What time is it" / "What's the date"
- "What's the weather in Pune"
- "Remind me in 30 seconds to stretch" / "Cancel all reminders"
- "Email test at example dot com saying I'll be late", then "yes" or "no"
- "Search for Python tutorials" / "Play lofi music"
- "What is 20 percent of 500" / "Who wrote Hamlet"
- "Tell me a joke" / "Open GitHub"

## Custom commands
Edit `config.json`, then restart (or push, which redeploys). Actions: `speak`, `open_url`,
`run_skill` (target is another sentence, e.g. "what's the weather in Delhi").
`home_city` and `contacts` live in the same file. A public repository exposes those contacts.

## Privacy
| Data | Goes to |
|---|---|
| Microphone audio (web) | The browser's speech service (e.g. Google in Chrome) |
| Microphone audio (desktop) | Google Web Speech API, including background speech it picks up |
| Command text, time zone | This app's server (hosted by Render when deployed) |
| City name | OpenWeatherMap or Open-Meteo |
| Questions, last few turns | Groq (if configured); DuckDuckGo, Wikipedia |
| Searches | Google or YouTube, when the link opens |
| Recipient, subject, body | Gmail API (signed-in users, sent with their one-hour token), Brevo or Gmail SMTP (owner/desktop) |
| Google sign-in | Google. The token stays in browser memory, is sent to this server only when you confirm an email, and is never stored or logged. |

The app does not save audio or transcripts. Its logs record error types, not what you said; the
hosting provider keeps its own request logs. Reminders are stored in your browser (web) or in
memory (desktop). Secrets come from environment variables. Hands-free mode keeps the mic active,
and speech without the wake word is still processed by the browser's speech service.

## Known limitations
- English only; internet required.
- Speech recognition works best in Chrome or Edge; Firefox users can type.
- Hands-free mode works only while the page is open and may be unreliable on phones.
- Web reminders ring only while the page is open. Desktop reminders may be several seconds late.
- Pop-up blockers may stop search tabs; use the "Open link" in the reply.
- Rule-based parsing: unusual phrasings can be missed (an AI key helps answer those, but it
  does not perform actions).

## Tests
`pip install pytest && python -m pytest`
