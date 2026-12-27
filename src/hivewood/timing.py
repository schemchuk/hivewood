"""Timing step (ADR 001 decision 4, task T09): real wav durations + pauses -> one timeline.

Everything is counted in whole frames at 30 fps from a running cursor, so nothing drifts.
A line starts where the previous one ended, plus a short breath, plus its own `pause`
(silence before the line, prompts/script.md). Speech is never cut: a line lasts as long as
its wav, rounded up to a frame. The episode's length range comes from `growth.yaml` (T26;
62-90 s today, spec F10).

`hivewood timing <episode>` reads `work/<id>/voices/voices.json` (written by `hivewood
voices`) and writes `out/<id>/timeline.json` for the render step (T10).
"""

from __future__ import annotations

import json
import logging
import math
import shutil
import wave
from array import array
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from hivewood.voices import WORK_DIR, CastError, clip_key, episode_voices

log = logging.getLogger("hivewood.timing")

FORMAT = 1  # timeline JSON version, read by the Remotion project (T10)
FPS = 30
GAP = 0.25  # breath between two lines, seconds, before the next line's own `pause`
MOUTH_OPEN = 0.18  # frame loudness (share of the clip's loud level) that opens the mouth
MOUTH_WIDE = 0.85  # ... and that opens it wide
OUT_DIR = Path("out")
# T90: a reel a little over or under the range is voiced again faster or slower, every word kept.
SHOT_ROOM = 4.0  # seconds the director's silent shots may add (2.4 on the first long reel)
TEMPO = (0.92, 1.1)  # as far as the voices still sound themselves
SECONDS_PER_CHAR = 0.082  # the reels' voiced seconds per character, breaths included (2026-12-25)


class TimingError(Exception):
    """Raised with every problem found, one message per row."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("\n".join(problems))


class LengthError(TimingError):
    """The voiced episode is outside its length range."""


@dataclass(frozen=True)
class ClipInfo:
    who: str
    file: str  # relative to the voices folder
    key: str
    duration: float
    stand_in: bool = False


def frames(seconds: float) -> int:
    """Seconds -> frames, rounded up so audio is never cut (tolerant to float noise)."""
    return max(0, math.ceil(round(seconds * FPS, 6)))


def load_clips(voices_dir: Path) -> dict[int, ClipInfo]:
    path = voices_dir / "voices.json"
    if not path.exists():
        raise TimingError([f"{path}: not found, run `hivewood voices` first"])
    rows = json.loads(path.read_text(encoding="utf-8"))
    return {
        r["line"]: ClipInfo(
            r["who"], r["file"], r["key"], float(r["duration"]), bool(r.get("stand_in"))
        )
        for r in rows
    }


def check_clips(
    episode: dict[str, Any],
    clips: dict[int, ClipInfo],
    voices_dir: Path,
    keys: dict[int, str] | None = None,
) -> None:
    """Every line needs its wav; with `keys` (line -> current clip key), a fresh one."""
    problems = []
    for i, line in enumerate(episode["lines"]):
        where = f"lines[{i}] {line['who']}"
        clip = clips.get(i)
        if clip is None or clip.who != line["who"]:
            problems.append(f"{where}: no voice clip, run `hivewood voices` first")
        elif not (voices_dir / clip.file).exists():
            problems.append(f"{where}: {clip.file} is missing, run `hivewood voices` first")
        elif keys is not None and keys.get(i) != clip.key:
            problems.append(f"{where}: text or voice changed, run `hivewood voices` first")
    if len(clips) > len(episode["lines"]):
        problems.append("voices.json has more clips than lines, run `hivewood voices` first")
    if problems:
        raise TimingError(problems)


def mouth_levels(wav: Path, length: int) -> str:
    """One digit per frame for lip flaps: 0 closed, 1 open, 2 wide, from the wav's loudness.

    The loud level is the 90th percentile of the frame RMS, so one shout does not shut the
    mouth for the rest of the line. Frames past the end of the wav stay closed.
    """
    with wave.open(str(wav), "rb") as w:
        if w.getsampwidth() != 2:
            raise TimingError([f"{wav}: expected 16-bit PCM"])
        channels, rate = w.getnchannels(), w.getframerate()
        samples = array("h", w.readframes(w.getnframes()))
    if channels > 1:
        samples = samples[::channels]
    step = rate / FPS
    rms = []
    for k in range(length):
        chunk = samples[int(k * step) : int((k + 1) * step)]
        rms.append(math.sqrt(sum(x * x for x in chunk) / len(chunk)) if chunk else 0.0)
    loud = sorted(rms)[int(0.9 * (len(rms) - 1))] if rms else 0.0
    if loud <= 0:
        return "0" * length
    return "".join(
        "2" if r >= MOUTH_WIDE * loud else "1" if r >= MOUTH_OPEN * loud else "0" for r in rms
    )


def build_timeline(
    episode: dict[str, Any],
    clips: dict[int, ClipInfo],
    audio_prefix: str,
    voices_dir: Path | None = None,
) -> dict[str, Any]:
    """Lay out every line on the frame grid; return the JSON-ready timeline.

    `audio_prefix` is put before each clip file (the render finds the wav there). With
    `voices_dir`, every line also gets `mouth` (see `mouth_levels`).
    """
    cursor, lines = 0, []
    for i, line in enumerate(episode["lines"]):
        clip = clips[i]
        if i:
            cursor += frames(GAP)
        start = cursor + frames(line.get("pause") or 0)
        end = start + frames(clip.duration)
        entry: dict[str, Any] = {
            "index": i,
            "who": line["who"],
            "text": line["ua"].strip(),
            "audio": f"{audio_prefix}/{clip.file}",
            "start": start,
            "end": end,
            "action": line.get("action"),
            "shot": line.get("shot"),
            "onscreen": line.get("onscreen"),
            "sfx": [{"name": line["sfx"], "start": start}] if line.get("sfx") else [],
        }
        if voices_dir is not None:
            entry["mouth"] = mouth_levels(voices_dir / clip.file, end - start)
        lines.append(entry)
        cursor = end
    return {
        "format": FORMAT,
        "episode": episode["id"],
        "title": episode["title"],
        "scene": episode["scene"],
        "fps": FPS,
        "duration": cursor,
        "seconds": round(cursor / FPS, 2),
        "stand_in": sorted({clips[i].who for i in clips if clips[i].stand_in}),
        "lines": lines,
    }


def check_length(timeline: dict[str, Any], low: float, high: float) -> None:
    """The episode lasts `low`-`high` seconds (growth.yaml `length`)."""
    seconds = timeline["duration"] / FPS
    if seconds > high:
        raise LengthError([f"episode lasts {seconds:.1f} s, longer than {high:g} s"])
    if seconds < low:
        raise LengthError([f"episode lasts {seconds:.1f} s, shorter than {low:g} s"])


def length_range(episode: dict[str, Any], levers: Any) -> tuple[float, float]:
    """Seconds the voiced lines may take: the finished video's range without the call to like
    at its end (`outro`); a short version's (T100) and the Sunday episode's are their own."""
    from hivewood import outro, short, sunday

    if short.is_short(episode):
        return short.VOICED
    low, high = sunday.LENGTH if sunday.is_long(episode) else (levers.min_s, levers.max_s)
    return low, high - outro.SECONDS


def estimate(lines: list[dict[str, Any]]) -> float:
    """Seconds a script will take to say, counted before any voice is made."""
    chars = sum(len(str(line.get("ua") or "").strip()) for line in lines)
    return chars * SECONDS_PER_CHAR + sum(float(line.get("pause") or 0) for line in lines)


def fit_tempo(
    timeline: dict[str, Any],
    low: float,
    high: float,
    now: float = 1.0,
    shot_room: float = SHOT_ROOM,
) -> float | None:
    """The tempo at which the reel fits `low`..`high` with `shot_room` for the director's
    silent shots; None when it fits as it is. LengthError when no tempo in `TEMPO` is enough: then
    the script is for him to judge, it is never cut here (his word 2026-12-25)."""
    fps, seconds = timeline["fps"], timeline["duration"] / timeline["fps"]
    top = high - shot_room
    if low <= seconds <= top:
        return None
    spoken = sum(line["end"] - line["start"] for line in timeline["lines"]) / fps
    aim = top - 0.5 if seconds > top else low + 0.5  # clips round up to whole frames
    room = aim - (seconds - spoken)  # the breaths and pauses keep their length
    tempo = round(now * spoken / room, 3) if room > 0 else 0.0
    if not TEMPO[0] <= tempo <= TEMPO[1]:
        raise LengthError(
            [f"episode lasts {seconds:.1f} s, need {low:g}-{high:g} s: too far for the tempo"]
        )
    return tempo


def fit(episode_path: Path, root: Path, voice: Callable[[Path, Path], object]) -> bool:
    """Voice the episode and lay it out; when it is a little too long or too short, once more at
    the `tempo` that fits, written into `episode.yaml`. True when the file was changed."""
    from hivewood import growth, short, sunday
    from hivewood.episode import episode_file

    file = episode_file(episode_path)
    voice(episode_path, root)
    try:
        _, timeline = run(episode_path, root)
    except LengthError:
        episode = yaml.safe_load(file.read_text(encoding="utf-8"))
        path = root / OUT_DIR / episode["id"] / "timeline.json"
        timeline = json.loads(path.read_text(encoding="utf-8"))
        if sunday.is_long(episode):
            raise  # its moments keep the reels' own clips
    else:
        episode = yaml.safe_load(file.read_text(encoding="utf-8"))
        if sunday.is_long(episode):
            return False
    low, high = length_range(episode, growth.load(root))
    room = short.SHOT_ROOM if short.is_short(episode) else SHOT_ROOM
    tempo = fit_tempo(timeline, low, high, float(episode.get("tempo") or 1.0), room)
    if tempo is None:
        return False
    log.info("%s: voiced again at tempo %s", episode["id"], tempo)
    episode["tempo"] = tempo
    file.write_text(yaml.safe_dump(episode, allow_unicode=True, sort_keys=False), "utf-8")
    voice(episode_path, root)
    run(episode_path, root)
    return True


def add_sfx_audio(timeline: dict[str, Any], root: Path, rel_dir: Path) -> None:
    """Give each effect the timeline names (T10b) its `audio`: the sound ElevenLabs made
    (T75, the old synthesized ones are gone), copied to `rel_dir`. One not made yet is
    dropped: the reel goes without it."""
    from hivewood import eleven

    names = {event["name"] for line in timeline["lines"] for event in line["sfx"]}
    files: dict[str, Path] = {}
    for name in names:
        sound = eleven.resolve(root, name)
        wav = eleven.made(root, sound.id) if sound is not None else None
        if wav is not None:
            (root / rel_dir).mkdir(parents=True, exist_ok=True)
            shutil.copyfile(wav, root / rel_dir / wav.name)
            files[name] = rel_dir / wav.name
    for line in timeline["lines"]:
        line["sfx"] = [ev for ev in line["sfx"] if ev["name"] in files]
        for event in line["sfx"]:
            event["audio"] = files[event["name"]].as_posix()


def run(episode_path: Path, root: Path) -> tuple[Path, dict[str, Any]]:
    """`hivewood timing`: check the clips are current, lay out, check length, write JSON.

    The timeline is written even when the length check fails, so the length can be seen.
    """
    from hivewood import growth
    from hivewood.episode import episode_file, validate_path

    errors = validate_path(episode_path, root)
    if errors:
        raise TimingError(["episode is not valid: " + "; ".join(errors)])
    try:
        levers = growth.load(root)
    except growth.GrowthError as e:
        raise TimingError(e.problems) from e
    episode = yaml.safe_load(episode_file(episode_path).read_text(encoding="utf-8"))
    rel_voices = WORK_DIR / episode["id"] / "voices"
    voices_dir = root / rel_voices
    clips = load_clips(voices_dir)
    try:
        voices = episode_voices(root, episode)
    except CastError as e:
        raise TimingError([str(e)]) from e
    keys = {
        i: clip_key(line["ua"].strip(), voices[line["who"]], root)
        for i, line in enumerate(episode["lines"])
        if line["who"] in voices
    }
    check_clips(episode, clips, voices_dir, keys)
    timeline = build_timeline(episode, clips, rel_voices.as_posix(), voices_dir)
    out_dir = root / OUT_DIR / episode["id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    add_sfx_audio(timeline, root, WORK_DIR / episode["id"] / "sfx")
    path = out_dir / "timeline.json"
    path.write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    check_length(timeline, *length_range(episode, levers))
    return path, timeline
