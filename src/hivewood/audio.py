"""ffmpeg post-processing of a raw TTS clip (ADR 004): trim, fx, loudness, 48 kHz mono."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

SAMPLE_RATE = 48000
LOUDNESS = "loudnorm=I=-16:TP=-1.5:LRA=11"
# Cut silence at both ends so timing (T09) follows the speech, not the engine's padding.
_TRIM = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05"
TRIM = f"{_TRIM},areverse,{_TRIM},areverse"


def fx_filters(pitch: float = 0.0, tempo: float = 1.0, hoarse: float = 0.0) -> list[str]:
    """ffmpeg filters for a hero's fx: pitch in semitones, tempo ratio, hoarse 0..1."""
    out = []
    if pitch or tempo != 1.0:
        out.append(f"rubberband=pitch={2 ** (pitch / 12):.4f}:tempo={tempo:.4f}")
    if hoarse:
        # Added upper harmonics give a raspy, smoker's edge; amount grows with `hoarse`.
        out.append(f"aexciter=amount={1 + 15 * hoarse:.2f}:drive={2 + 6 * hoarse:.2f}:freq=2500")
    return out


def finish(src: Path, dst: Path, fx: list[str]) -> None:
    """Trim silence, apply fx filters, normalise loudness, write 48 kHz mono 16-bit wav."""
    chain = ",".join([TRIM, *fx, LOUDNESS])
    rate = str(SAMPLE_RATE)
    _ffmpeg("-i", str(src), "-af", chain, "-ar", rate, "-ac", "1", "-c:a", "pcm_s16le", str(dst))


def duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(out.stdout.strip())


def _ffmpeg(*args: str) -> None:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg not found")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)
