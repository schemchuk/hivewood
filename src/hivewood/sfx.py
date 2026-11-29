"""Sound effects library (task T10b): synthesized, no downloaded samples, no licences, the same
bytes on every run (prior art: the beekeeper factory's `sfx.py`).

`sounds/sounds.yaml` lists the names the writers may use (with a Ukrainian gloss for the
prompt); every name there has a function here, checked by a test. `write_sfx` writes the
effects an episode uses to `work/<id>/sfx/<name>.wav`; the timeline points at them.
Animals (dog, rooster, cow) do not synthesize well: they wait for recorded CC0 samples.
"""

from __future__ import annotations

import math
import random
import wave
from array import array
from collections.abc import Callable
from pathlib import Path

RATE = 48000
PEAK = 0.35  # effects sit under the voices
TAU = 2 * math.pi


def _n(seconds: float) -> int:
    return int(seconds * RATE)


def _lowpass(samples: list[float], k: float) -> list[float]:
    """One-pole low-pass; k near 0 is darker, near 1 brighter."""
    out, y = [], 0.0
    for s in samples:
        y += k * (s - y)
        out.append(y)
    return out


def alarm() -> list[float]:
    """An old wind-up alarm clock: a hammer rattling on two bells, two bursts."""
    out: list[float] = []
    for _ in range(2):
        burst = _n(0.7)
        for n in range(burst):
            t = n / RATE
            hit = (t * 24) % 1.0  # 24 hammer strikes a second
            ring = math.exp(-hit * 6)
            tone = math.sin(TAU * 2100 * t) + 0.6 * math.sin(TAU * 2650 * t)
            out.append(tone * ring * min(1.0, n / 200))
        out.extend([0.0] * _n(0.18))
    return out


def bell() -> list[float]:
    """One strike of a small bell (cow bell, shop door), ringing out."""
    partials = [(1.0, 1.0), (2.0, 0.5), (2.76, 0.35), (5.4, 0.15)]
    return [
        sum(
            a * math.sin(TAU * 880 * f * n / RATE) * math.exp(-n / RATE * 3 * f)
            for f, a in partials
        )
        for n in range(_n(1.2))
    ]


def thud() -> list[float]:
    """Something heavy falls: a low thump with a short knock on top."""
    rng = random.Random(3)
    out = []
    phase = 0.0
    for n in range(_n(0.35)):
        t = n / RATE
        phase += TAU * (40 + 50 * math.exp(-t * 25)) / RATE
        knock = rng.uniform(-1, 1) * math.exp(-t * 120) * 0.5
        out.append(math.sin(phase) * math.exp(-t * 11) + knock)
    return out


def splash() -> list[float]:
    """Into the water: a dark noise burst and three rising bubbles."""
    rng = random.Random(5)
    total = _n(0.8)
    noise = [rng.uniform(-1, 1) for _ in range(total)]
    body = _lowpass(noise, 0.12)
    out = [s * 3 * min(1.0, n / _n(0.01)) * math.exp(-n / RATE * 5) for n, s in enumerate(body)]
    for start, f0 in ((0.15, 350), (0.32, 480), (0.45, 420)):
        phase = 0.0
        for n in range(_n(0.06)):
            t = n / RATE
            phase += TAU * f0 * (1 + 8 * t) / RATE
            out[_n(start) + n] += 0.5 * math.sin(phase) * math.sin(math.pi * t / 0.06)
    return out


def boing() -> list[float]:
    """A comic spring: a low wobbling tone that settles."""
    out, phase = [], 0.0
    for n in range(_n(0.7)):
        t = n / RATE
        freq = 160 * (1 + 0.35 * math.sin(TAU * 11 * t) * math.exp(-t * 4)) * (1 + 0.3 * t)
        phase += TAU * freq / RATE
        out.append(math.sin(phase) * math.exp(-t * 4) * min(1.0, n / 300))
    return out


def whistle() -> list[float]:
    """A slide whistle going up: surprise, a bright idea."""
    out, phase = [], 0.0
    total = _n(0.55)
    for n in range(total):
        t = n / RATE
        freq = 600 * 3 ** (n / total) * (1 + 0.01 * math.sin(TAU * 6 * t))
        phase += TAU * freq / RATE
        env = min(1.0, n / _n(0.03), (total - n) / _n(0.05))
        out.append(math.sin(phase) * env)
    return out


def creak() -> list[float]:
    """A gate or door creaking: a slow then faster train of wooden clicks."""
    out = [0.0] * _n(0.9)
    pos = 0.0
    while pos < 0.85:
        start = _n(pos)
        for n in range(_n(0.006)):
            if start + n < len(out):
                t = n / RATE
                out[start + n] += math.sin(TAU * 900 * t) * math.exp(-t * 900)
        rate = 35 + 60 * math.sin(math.pi * pos / 0.85)  # clicks per second
        pos += 1 / rate
    return _lowpass(out, 0.5)


def crash() -> list[float]:
    """Something breaks: a crash of noise and a few glassy tinkles."""
    rng = random.Random(11)
    total = _n(1.0)
    out = [rng.uniform(-1, 1) * math.exp(-n / RATE * 7) for n in range(total)]
    for _ in range(7):
        start = _n(rng.uniform(0.05, 0.6))
        freq = rng.uniform(2500, 4500)
        for n in range(_n(0.15)):
            if start + n < total:
                t = n / RATE
                out[start + n] += 0.4 * math.sin(TAU * freq * t) * math.exp(-t * 30)
    return out


def pop() -> list[float]:
    """A cork, a quick idea: a short falling blip."""
    out, phase = [], 0.0
    for n in range(_n(0.09)):
        t = n / RATE
        phase += TAU * (500 * math.exp(-t * 25) + 120) / RATE
        out.append(math.sin(phase) * math.exp(-t * 40))
    return out


LIBRARY: dict[str, Callable[[], list[float]]] = {
    "alarm": alarm,
    "bell": bell,
    "thud": thud,
    "splash": splash,
    "boing": boing,
    "whistle": whistle,
    "creak": creak,
    "crash": crash,
    "pop": pop,
}


def to_pcm(samples: list[float]) -> array:
    peak = max((abs(s) for s in samples), default=0.0) or 1.0
    return array("h", (int(32767 * PEAK * s / peak) for s in samples))


def write_sfx(names: set[str], folder: Path) -> dict[str, Path]:
    """Write each named effect into `folder` (skipped when present); return name -> path.

    Unknown names raise KeyError with the list of known ones.
    """
    unknown = sorted(names - LIBRARY.keys())
    if unknown:
        raise KeyError(f"unknown sfx {', '.join(unknown)}; known: {', '.join(sorted(LIBRARY))}")
    folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name in sorted(names):
        path = folder / f"{name}.wav"
        if not path.is_file():
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes(to_pcm(LIBRARY[name]()).tobytes())
        paths[name] = path
    return paths
