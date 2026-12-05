"""
voice_alert.py
--------------
This module plays a spoken voice alert using the pyttsx3 library
(offline text-to-speech, works without internet).

IMPORTANT (for beginners):
pyttsx3 speaks through the SPEAKERS OF THE COMPUTER RUNNING THIS FLASK
SERVER - not through the visitor's browser/phone. This is perfect for a
college demo where you run the app on your own laptop and show the
alert + voice together. For a real production system, you would use
the browser's built-in SpeechSynthesis API (JavaScript) to speak on the
user's own device instead.

We run the speech in a background thread so that it does NOT block or
slow down the Flask server while it is talking.
"""

import threading
import pyttsx3


def _speak(text):
    """Internal function that actually talks. Runs inside a thread."""
    try:
        engine = pyttsx3.init()
        engine.setProperty('rate', 160)   # speaking speed
        engine.setProperty('volume', 1.0)  # max volume
        engine.say(text)
        engine.runAndWait()
        engine.stop()
    except Exception as error:
        # If the server machine has no audio device (e.g. some cloud
        # environments), we don't want the whole app to crash.
        print(f"[Voice Alert] Could not play voice alert: {error}")


def speak_alert_async(text):
    """
    Starts the voice alert in a background thread so the API request
    can return to the browser immediately without waiting for the
    speech to finish.
    """
    thread = threading.Thread(target=_speak, args=(text,), daemon=True)
    thread.start()
