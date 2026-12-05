"""
CP0 smoke test #1: verify the microphone captures speech and
speech_recognition can transcribe it (uses Google Web Speech API, needs internet).
Run: python test_audio.py
Expected: prints what you said after you speak.
"""

import speech_recognition as sr  # mic capture + transcription

def main() -> None:
    # Recognizer is the object that performs transcription.
    recognizer = sr.Recognizer()

    # Microphone() grabs the default input device.
    # If you have multiple mics, pass device_index=N (list them with sr.Microphone.list_microphone_names()).
    with sr.Microphone() as source:
        print("Calibrating for ambient noise... stay quiet for 1 second.")
        # Sample background noise so the recognizer knows what "silence" is.
        # Without this, loud rooms cause false triggers; quiet rooms cause missed speech.
        recognizer.adjust_for_ambient_noise(source, duration=1.0)
        print(f"Energy threshold set to {recognizer.energy_threshold:.0f}")

        print("Say something now...")
        # listen() blocks until speech is detected or timeout (seconds) elapses.
        audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)

    print("Transcribing...")
    try:
        # Recognize via Google Web Speech API (free, no key, requires internet).
        text = recognizer.recognize_google(audio)
        print(f"You said: {text!r}")
    except sr.UnknownValueError:
        # Audio was captured but couldn't be parsed as speech (mumble, noise).
        print("Could not understand the audio. Try speaking clearly.")
    except sr.RequestError as exc:
        # Network problem or Google API unreachable.
        print(f"Speech service error: {exc}. Check your internet connection.")

if __name__ == "__main__":
    main()