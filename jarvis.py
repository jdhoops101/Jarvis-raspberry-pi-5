"""
Jarvis Raspberry Pi 5 — All-in-One Voice Assistant
================================================
A lightweight Python voice assistant for the Raspberry Pi 5.
Listens for the "jarvis" wake word, handles local commands (time, date, web
launch), and supports an optional OpenAI API hook for general questions.

Hardware:
    - Raspberry Pi 5 (64-bit Raspberry Pi OS)
    - USB microphone + speaker (or 3.5mm/Bluetooth audio output)

System & Python Setup:
    sudo apt update && sudo apt install -y portaudio19-dev espeak espeak-data python3-venv python3-pip
    python3 -m venv venv
    source venv/bin/activate
    pip install SpeechRecognition>=3.10.0 pyttsx3>=2.90 PyAudio>=0.2.14 openai>=1.40.0 python-dotenv>=1.0.1

Optional LLM Configuration (never hardcode your key):
    export OPENAI_API_KEY="your_api_key_here"

Run:
    python jarvis.py

Test phrases:
    "Jarvis, what time is it?"
    "Jarvis, shutdown"
"""

import datetime
import os
import webbrowser
import speech_recognition as sr
import pyttsx3

WAKE_WORD = "jarvis"

# Offline text-to-speech (espeak-ng / pyttsx3)
engine = pyttsx3.init()
engine.setProperty("rate", 175)

recognizer = sr.Recognizer()
recognizer.pause_threshold = 0.8


def speak(text: str) -> None:
    print(f"Jarvis: {text}")
    engine.say(text)
    engine.runAndWait()


def listen(timeout: int = 5, phrase_time_limit: int = 8) -> str:
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.4)
        try:
            audio = recognizer.listen(
                source, timeout=timeout, phrase_time_limit=phrase_time_limit
            )
            return recognizer.recognize_google(audio).lower()
        except (sr.WaitTimeoutError, sr.UnknownValueError):
            return ""
        except sr.RequestError as exc:
            print(f"Speech recognition error: {exc}")
            return ""


def ask_llm(prompt: str) -> str:
    """Optional cloud LLM hook. Reads key from environment only."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return "I heard you, but no API key is configured for open-ended questions."

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        resp = client.responses.create(
            model="gpt-4o-mini",
            input=f"Reply concisely in 1-2 spoken sentences. User said: {prompt}",
        )
        return resp.output_text.strip()
    except Exception as exc:
        print(f"LLM error: {exc}")
        return "Sorry, I hit an error reaching the language model."


def handle_command(cmd: str) -> bool:
    """Returns False if the assistant should shut down."""
    if not cmd:
        return True

    if any(word in cmd for word in ("stop", "shutdown", "exit", "goodbye")):
        speak("Shutting down. Goodbye.")
        return False

    if "time" in cmd:
        now = datetime.datetime.now().strftime("%I:%M %p")
        speak(f"It is {now}.")
    elif "date" in cmd:
        today = datetime.datetime.now().strftime("%A, %B %d, %Y")
        speak(f"Today is {today}.")
    elif "open youtube" in cmd:
        speak("Opening YouTube.")
        webbrowser.open("https://www.youtube.com")
    elif "open google" in cmd:
        speak("Opening Google.")
        webbrowser.open("https://www.google.com")
    else:
        speak(ask_llm(cmd))

    return True


def main() -> None:
    speak("Jarvis online and listening.")
    running = True
    while running:
        heard = listen(timeout=5, phrase_time_limit=6)
        if WAKE_WORD in heard:
            command = heard.replace(WAKE_WORD, "", 1).strip()
            if not command:
                speak("Yes?")
                command = listen(timeout=6, phrase_time_limit=10)
            running = handle_command(command)


if __name__ == "__main__":
    main()
