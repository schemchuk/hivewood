"""Places rotate (his button 2026-12-23, spec 3.4, F38, task T84).

023-025 were all in the хата though 28 places are drawn. An episode does not take the place
of either of the two episodes before it. A time of day is the same place: `hata-dawn` and
`hata-golden-evening` are both the хата (and the classic `hut` too). The script and rework
jobs are told the places taken and their answer goes back if it takes one; `hivewood
validate` refuses it too, for episodes dated from the rule on (released reels are not
re-checked). The Sunday episode (`format: long`) retells the week and is not counted.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

import yaml

from hivewood.episode import EPISODE_FILE

BEFORE = 2  # an episode does not take the place of either of the two before it
TIMES = ("-dawn", "-morning", "-golden-evening", "-starry-night")
SAME = {"hut": "hata"}  # the classic id of the хата
SAMPLE = "000-"  # the sample episode is not part of the show
SINCE = dt.date(2026, 12, 24)  # `hivewood validate` checks episodes from this date on
EPISODES = Path("episodes")


def place(scene: str) -> str:
    """The place of a scene id: its time of day left out."""
    for time in TIMES:
        if scene.endswith(time):
            scene = scene.removesuffix(time)
            break
    return SAME.get(scene, scene)


def before(root: Path, ep_id: str, n: int = BEFORE) -> list[tuple[str, str]]:
    """(id, scene) of the `n` episodes before `ep_id` in id order, the sample and the
    Sunday episodes left out."""
    found = []
    for path in sorted((root / EPISODES).glob(f"*/{EPISODE_FILE}")):
        key = path.parent.name
        if key.startswith(SAMPLE) or key >= ep_id:
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if data.get("format") == "long" or not isinstance(data.get("scene"), str):
            continue
        found.append((key, data["scene"]))
    return found[-n:] if n else []


def problems(root: Path, episode: dict[str, Any]) -> list[str]:
    """The episode's scene is not the place of either of the two episodes before it."""
    scene = episode.get("scene")
    if not isinstance(scene, str):
        return []
    near = reversed(before(root, str(episode.get("id", ""))))  # the nearest one is named
    taken = [(key, s) for key, s in near if place(s) == place(scene)]
    return [
        f"scene: {scene} is the place of episode {key} ({s}), one of the two before; take "
        "another place (a time of day is the same place, spec F38)"
        for key, s in taken
    ][:1]


def note(root: Path, ep_id: str) -> str:
    """What the script and rework jobs are told: the places they may not take."""
    taken = before(root, ep_id)
    if not taken:
        return ""
    names = sorted({place(s) for _, s in taken})
    said = ", ".join(f"{key} at `{s}`" for key, s in taken)
    return (
        f"Places rotate (his button 2026-12-23, spec F38): the episodes before were {said}. "
        f"Take a scene of another place than {', '.join(f'`{p}`' for p in names)}; any time "
        "of day of a place is the same place. Pick the place the story needs from the whole "
        "list of scenes."
    )


def checked(episode: Any) -> bool:
    """Whether `hivewood validate` checks the episode's place: dated from the rule on."""
    if not isinstance(episode, dict):
        return False
    date = episode.get("date")
    if isinstance(date, str):
        try:
            date = dt.date.fromisoformat(date)
        except ValueError:
            return False
    return isinstance(date, dt.date) and date >= SINCE
