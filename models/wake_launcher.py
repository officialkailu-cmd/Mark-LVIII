# wake_launcher.py
import subprocess
import sys
import time
from pathlib import Path
import speech_recognition as sr

PROJECT_DIR = Path(__file__).resolve().parent
MAIN_SCRIPT = PROJECT_DIR / "main.py"
TRIGGER_PHRASES = ("dei jarvis", "day jarvis", "hey jarvis", "jarvis")


def is_main_running() -> bool:
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq python.exe", "/FO", "CSV"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        # main.py இயங்குகிறதா என்பதை எளிய சரிபார்ப்பு (தேவைக்கேற்ப pid/window check சேர்க்கலாம்)
        return False
    except Exception:
        return False


def launch_jarvis():
    print("Launching JARVIS...")
    subprocess.Popen(
        [sys.executable, str(MAIN_SCRIPT)],
        cwd=str(PROJECT_DIR),
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )


def listen_loop():
    recognizer = sr.Recognizer()
    mic = sr.Microphone()

    with mic as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)

    print("Listening for 'Dei Jarvis'...")
    while True:
        try:
            with mic as source:
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=4)
            text = recognizer.recognize_google(audio).lower().strip()
            print(f"Heard: {text}")
            if any(phrase in text for phrase in TRIGGER_PHRASES):
                launch_jarvis()
                time.sleep(5)  # மீண்டும் உடனே பலமுறை திறப்பதைத் தவிர்க்க
        except sr.WaitTimeoutError:
            continue
        except sr.UnknownValueError:
            continue
        except Exception as e:
            print(f"Listener error: {e}")
            time.sleep(2)


if __name__ == "__main__":
    listen_loop()