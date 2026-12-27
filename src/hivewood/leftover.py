"""New melodies from the credits left at the end of ElevenLabs' month (T103, his word
2026-12-27: "якщо буде економія кредитів під кінець місяця, то синтезуємо мелодії").

After a long reel's own sounds are made, in the last days of the credits' month (`period_end`
of the producer's quota file, not the calendar's), one new melody a day is asked for when all
of this holds:

- Hivewood's share covers it and the sounds of the reels still to come this month, counted at
  the last week's rate: the sounds are never saved on (his word);
- the plan's terms still allow new music (17 minutes a month for the whole account);
- the catalogue has a mood with fewer melodies than the usual one.

The mood with the fewest melodies goes first. Never raises: a reel never waits for a melody.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import math
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from hivewood import eleven, growth, melodies

log = logging.getLogger("hivewood.leftover")

QUOTA_ENV = "ASSEMBLY_ELEVEN_QUOTA"  # the same file and override as assembly's
QUOTA = Path("~/.local/share/producer/elevenlabs-quota.json")
LAST_DAYS = 3.0
RATE = 12.5  # credits a second of music, measured on eleven beds (2026-12-18..27)
MINUTES = 17.0  # new music a month on the Starter plan (elevenlabs.io/music-terms, Exhibit A)
SKIP = {".git", ".venv", "node_modules", "target", "__pycache__"}


def spent(root: Path) -> Iterator[tuple[dt.datetime, dict[str, Any]]]:
    """Every call under `root` that cost credits: when, and its sidecar."""
    for folder, below, files in os.walk(root):
        below[:] = [name for name in below if name not in SKIP]
        for name in files:
            if not name.endswith(eleven.SIDECAR):
                continue
            try:
                side = json.loads((Path(folder) / name).read_text(encoding="utf-8"))
                if side["credits"] > 0:
                    yield _when(side["date"]), side
            except (OSError, ValueError, KeyError, TypeError):
                continue


def _when(text: str) -> dt.datetime:
    found = dt.datetime.fromisoformat(text)
    return found if found.tzinfo else found.replace(tzinfo=dt.UTC)


def why_not(root: Path, quota: dict[str, Any], now: dt.datetime, seconds: float) -> str:
    """Why no melody of `seconds` is to be made now; empty: it may be."""
    days = (_when(quota["period_end"]) - now).total_seconds() / 86400
    if not 0 < days <= LAST_DAYS:
        return f"{days:.0f} days of the credits' month left"
    roots = {name: Path(p["root"]).expanduser().resolve() for name, p in quota["projects"].items()}
    ours = next((name for name, path in roots.items() if path == root.resolve()), None)
    if ours is None:
        return "this checkout has no share"
    calls = list(spent(root))
    if any(s["kind"] == "music" and when.date() == now.date() for when, s in calls):
        return "one was made today"
    counted = _when(quota["updated"])
    left = min(quota["projects"][ours]["left"], quota["account_left"])
    left -= sum(s["credits"] for when, s in calls if when > counted)
    week = now - dt.timedelta(days=7)
    sounds = sum(s["credits"] for when, s in calls if s["kind"] == "sound" and when > week)
    needed = sounds / 7 * math.ceil(days)
    if left - needed < seconds * RATE:
        return f"{left:.0f} credits left, the sounds to come need about {needed:.0f}"
    start = _when(quota["period_start"])
    music = sum(
        s["parameters"].get("length_ms", 0) / 60000
        for path in roots.values()
        for when, s in (calls if path == root.resolve() else spent(path))
        if s["kind"] == "music" and when >= start
    )
    if music + seconds / 60 > MINUTES:
        return f"{music:.1f} of {MINUTES:g} minutes of new music are used"
    return ""


def next_mood(root: Path) -> tuple[str, str] | None:
    """The mood with the fewest melodies and its brief; None: each has as many as the usual."""
    moods = eleven.load(root).moods
    have = [m.mood for m in melodies.bank(root)]
    mood = min(moods, key=have.count, default=None)
    if mood is None or have.count(mood) >= have.count(next(iter(moods))):
        return None
    return mood, moods[mood]


def top_up(
    engine: Any, root: Path, plan: Path, assets_yaml: Path, now: dt.datetime | None = None
) -> str:
    """Make one more melody from the credits left over; its id, or "" when none was made."""
    now = now or dt.datetime.now(dt.UTC)
    try:
        path = Path(os.environ.get(QUOTA_ENV) or QUOTA).expanduser()
        quota = json.loads(path.read_text(encoding="utf-8"))
        mood = next_mood(root)
        if mood is None:
            return ""
        no = why_not(root, quota, now, growth.load(root).max_s)
        if no:
            log.info("no new melody: %s", no)
            return ""
        made = melodies.make(engine, root, plan, assets_yaml, *mood)
        log.info("new melody from the credits left: %s", made or "refused")
        return made
    except Exception as e:  # never a failure: the melodies there are play on
        log.warning("no new melody (%s: %s)", type(e).__name__, e)
        return ""
