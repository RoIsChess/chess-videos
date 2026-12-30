"""Soft piano: J.S. Bach, Prelude in C major, BWV 846 (bars 1-11), synthesised here from the notes."""
import numpy as np

RATE = 44100
MIDI = {"D3": 50, "G3": 55, "A3": 57, "B3": 59, "C4": 60, "D4": 62, "E4": 64, "F#4": 66, "G4": 67,
        "A4": 69, "B4": 71, "C5": 72, "D5": 74, "E5": 76, "F5": 77, "G5": 79, "A5": 81}
BARS = ["C4 E4 G4 C5 E5", "C4 D4 A4 D5 F5", "B3 D4 G4 D5 F5", "C4 E4 G4 C5 E5", "C4 E4 A4 E5 A5",
        "C4 D4 F#4 A4 D5", "B3 D4 G4 D5 G5", "B3 C4 E4 G4 C5", "A3 C4 E4 G4 C5", "D3 A3 D4 F#4 C5",
        "G3 B3 D4 G4 B4"]
STEP = 60 / 72 / 4  # one sixteenth note


def note(name, seconds):
    f = 440 * 2 ** ((MIDI[name] - 69) / 12)
    t = np.arange(int(RATE * seconds)) / RATE
    out = sum(a * np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * t) * np.exp(-t * (1.6 + 1.1 * k))
              for k, a in ((1, 1.0), (2, 0.42), (3, 0.18), (4, 0.08), (5, 0.04)))
    release = np.minimum(1, (seconds - t) / 0.08)
    return out * np.minimum(1, t / 0.006) * release


def prelude(seconds):
    mix = np.zeros(int(RATE * (seconds + 3)))
    at, bar = 0.0, 0
    while at < seconds:
        names = BARS[bar % len(BARS)].split()
        for _half in range(2):
            for i, idx in enumerate((0, 1, 2, 3, 4, 2, 3, 4)):
                held = STEP * (8 - i) if i < 2 else STEP * 3
                clip = note(names[idx], held + 0.25) * (0.9 if i < 2 else 0.7)
                start = int((at + i * STEP) * RATE)
                end = min(mix.size, start + clip.size)
                mix[start:end] += clip[: end - start]
            at += 8 * STEP
        bar += 1
    wet = mix.copy()  # small room echo
    for delay, gain in ((0.047, 0.22), (0.083, 0.17), (0.131, 0.12), (0.211, 0.08)):
        d = int(delay * RATE)
        wet[d:] += gain * mix[:-d]
    wet = wet[: int(RATE * seconds)]
    return wet / np.abs(wet).max()
