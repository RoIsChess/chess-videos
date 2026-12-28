"""Kokoro voiceover. Model files live outside the repo, in VOICE_DIR."""
import functools
import os

from kokoro_onnx import Kokoro

VOICE_DIR = os.environ.get("VOICE_DIR", "/home/claude/voice-model")
VOICE, LANG, RATE = "am_michael", "en-us", 24000  # male voices only


@functools.lru_cache(maxsize=1)
def _model():
    return Kokoro(f"{VOICE_DIR}/kokoro-v1.0.onnx", f"{VOICE_DIR}/voices-v1.0.bin")


@functools.lru_cache(maxsize=None)
def speak(text):
    audio, rate = _model().create(text, voice=VOICE, speed=1.03, lang=LANG)
    assert rate == RATE, rate
    return audio
