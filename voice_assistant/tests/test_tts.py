"""Smoke test :verify pyttx3 can speak aloud
Run: python test_tts.py
Expected: your machine says "Hello, I am your voice assistant."
"""
import pyttsx3
def main() -> None:
    engine = pyttsx3.init() # Initialize the TTS engine. This binds to the OS voice driver.
    voices = engine.getProperty("voices") # Optional: tune the voice. List available voices first.
    if voices:
        engine.setProperty("voices", voices[0].id)

    engine.setProperty("rate",170)#rate words per min ,170 sounds calmer
    # Queue the utterance, then block until it finishes playing.
    engine.say("Hello, I am your voice assistant.")
    engine.runAndWait()  # IMPORTANT: nothing is spoken until this is called

if __name__ == "__main__":
    main()