# OIBSIP: Oasis Infobyte Internship Projects
 
Projects built during my internship with Oasis Infobyte: a real-time chat
application, a voice assistant and a weather app.
 
## Projects
 
| Project | What it does | Main tech | Links |
|---|---|---|---|
| Real-Time Chat Application | Chat rooms with accounts, instant messaging and message history | Flask, Flask-SocketIO, React (Vite), PostgreSQL | [Code](./CHAT_FOLDER) · [Live demo](https://oibsip-pearl.vercel.app/) |
| Nova Voice Assistant | Voice commands for weather, reminders, email, search and questions | Python, Flask, SpeechRecognition, pyttsx3, NLTK | [Code](./VOICE_FOLDER) |
| Weather App | Current weather and forecasts, as a command-line tool and a desktop app | Python, requests, tkinter, Pillow | [Code](./WEATHER_FOLDER) |
 
---
 
## 1. Real-Time Chat Application
 
- Registration and login with hashed passwords and session cookies
- Create or join chat rooms
- Real-time messaging over Socket.IO, with the last 500 messages loaded per room
- Join and leave notices, online users and emoji conversion
 
**Run locally** (two terminals):
 
```bash
# Terminal 1: backend
cd CHAT_FOLDER/backend
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python run.py
 
# Terminal 2: frontend
cd CHAT_FOLDER/frontend
npm install
npm run dev                    # http://localhost:5173
```
 
The live backend is on Render's free tier, so the first request can take up to a minute.
Some browsers block cross-site cookies; use a normal Chrome or Edge window.
 
[Full documentation](./CHAT_FOLDER/README.md)
 
## 2. Nova Voice Assistant
 
- Works in the browser and as a desktop program
- Time, date, weather, timed reminders, calculator and general questions
- Email with spoken confirmation
- Web and YouTube search, custom commands and a hands-free wake word
 
**Run locally:**
 
```bash
cd VOICE_FOLDER
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # macOS/Linux: cp .env.example .env
python app.py                  # open http://localhost:5000 in Chrome or Edge
```
 
[Full documentation and privacy details](./VOICE_FOLDER/README.md)
 
## 3. Weather App
 
- Search by city name or ZIP code
- Temperature, humidity, conditions and wind speed
- Desktop window with icons, 6-hour and 5-day forecasts, and a °C / °F toggle
- Location detection from your IP address
 
**Run locally** (needs a free [OpenWeatherMap](https://openweathermap.org) API key):
 
```bash
cd WEATHER_FOLDER
pip install -r requirements.txt
# put your key in api_key.txt in this folder (never commit it)
python gui.py                  # or: python cli.py
```
 
[Full documentation](./WEATHER_FOLDER/README.md)
 
---
 
## Getting started
 
```bash
git clone https://github.com/obaid-786/OIBSIP.git
cd OIBSIP
```
 
You need Python (3.9 or newer for the weather app), plus Node.js for the chat frontend.
Each project has its own dependencies, so set them up separately.
 
## Author
 
[obaid-786](https://github.com/obaid-786)
 
