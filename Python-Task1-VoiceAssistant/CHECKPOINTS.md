# Revised checkpoint plan

| CP | Phase | Change from original | Status |
|----|-------|----------------------|--------|
| 0 | Environment | none | Done (by you) |
| 1 | Shared brain | Logic split from mic/speaker so web and desktop reuse it | Code written |
| 2 | Beginner skills | Added calculator and YouTube | Code written |
| 3 | Intent parser | Plain regex instead of nltk: no downloads, faster cold start | Code written |
| 4 | Weather | Keyless Open-Meteo fallback | Code written, live call to check |
| 5 | Reminders | Browser timers on web (server may sleep) | Code written |
| 6 | Email | Brevo API on Render (SMTP blocked); passcode, allowlist, rate limit | Needs your keys |
| 7 | Questions | Optional Groq AI answers with short memory | Needs live check |
| 8 | Custom commands | Added contacts; "add a command" by voice left out | Code written |
| 9 | Hardening | Mocked tests, input limits, safe errors | 10-minute voice test is yours |
| 10 | Privacy README | Covers web and desktop data flows | Written |
| 10.5 | **Deploy** (new) | Render Blueprint | Yours |
| 11 | Polish | Demo video, git tags | Yours |

## Your checklist
1. `python app.py`, then try every command in the README by voice.
2. `python desktop.py` with your mic and speakers.
3. Add keys to `.env`, check weather, a question and one email.
4. Commit, push, deploy on Render, repeat the voice test on the live link.
5. Run 10 minutes of free conversation and note any misrouted phrases.
6. Record the demo and tag `v1.0-final`.
