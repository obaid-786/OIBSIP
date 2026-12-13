"""Offline-speaker desktop mode: mic (SpeechRecognition) + voice (pyttsx3), same brain."""

import queue
import threading
import time
import webbrowser

import pyttsx3
import speech_recognition as sr
from dotenv import load_dotenv

from assistant import brain

load_dotenv()
alerts = queue.Queue()  # reminder timers post here; only the main thread speaks
timers = []


def speak(text):
    print("Nova:", text)
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()
    engine.stop()


def listen(recognizer, microphone):
    try:
        with microphone as source:
            audio = recognizer.listen(source, timeout=3, phrase_time_limit=12)
        return recognizer.recognize_google(audio, language="en-IN")
    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        speak("Sorry, I didn't catch that. Please repeat.")
    except sr.RequestError:
        speak("I couldn't reach the speech service.")
        time.sleep(3)
    return None


def run_action(action):
    if not action:
        return
    if action["type"] == "open_url":
        webbrowser.open(action["url"])
    elif action["type"] == "reminder":
        timer = threading.Timer(action["seconds"], alerts.put, [action["message"]])
        timer.daemon = True
        timer.start()
        timers.append(timer)
    elif action["type"] == "cancel_reminders":
        for timer in timers:
            timer.cancel()
        timers.clear()


def main():
    recognizer, microphone = sr.Recognizer(), sr.Microphone()
    with microphone as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)
    speak("Nova is ready. Say goodbye to quit.")
    pending, history = None, []
    while True:
        while not alerts.empty():
            speak("Reminder: " + alerts.get())
        text = listen(recognizer, microphone)
        if not text:
            continue
        print("You:", text)
        if text.lower().strip() in ("goodbye", "bye", "exit", "quit"):
            speak("Goodbye!")
            return
        try:
            result = brain.handle(text, pending=pending, history=history, trusted=True)
        except Exception:
            result = brain.respond("Something went wrong.", "error")
        action = result["action"]
        pending = (
            action["email"]
            if action and action["type"] in ("confirm_email", "email_draft")
            else None
        )
        history = (
            history
            + [{"role": "user", "content": text}, {"role": "assistant", "content": result["reply"]}]
        )[-6:]
        speak(result["reply"])
        run_action(action)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
