"""The short version of a reel, for YouTube (T100, spec F10, ADR 010).

The writer marks some of the script's own lines as a whole joke of 20-30 s; `episode.yaml`
keeps their numbers, from 1, in `short`. No new words: the short version says what the long
one says. TikTok, Facebook and Instagram get the long version.

It is built on its own, never cut out of the long video: `write` makes it an episode of its
own, `work/<id>-short/episode.yaml`, and every step keyed by an episode's id (voices, timing,
beats, director, assembly, check) builds it unchanged, with the long version's voice clips.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from hivewood import outro

KEY = "short"
OF = "short_of"  # in a short version's own episode: the id of the episode it is made of
WORK = Path("work")
LENGTH = (20.0, 30.0)  # seconds of the finished video, the call to like included
VOICED = (LENGTH[0] - outro.SECONDS, LENGTH[1] - outro.SECONDS)
SHOT_ROOM = 2.0  # seconds the director's silent shots add to a reel this short
# The script's count before voicing: inside VOICED with room for its error (2 s) and the shots.
AIM = (VOICED[0] + 2.0, VOICED[1] - SHOT_ROOM)
MIN_HERO_LINES = 2  # the heroes play the joke, the narrator only frames it


def needed(min_s: float) -> bool:
    """A reel whose shortest length is over the short version's needs one of its own."""
    return min_s > LENGTH[1]


def numbered(answer: dict[str, Any]) -> dict[str, Any]:
    """The writer's answer with the flags on its lines (`short: true`) turned into `short`,
    the numbers of those lines: a model flags a line reliably and miscounts a long list."""
    lines = answer.get("lines") or []
    picked = [n for n, line in enumerate(lines, 1) if line.get(KEY)]
    clean = [{k: v for k, v in line.items() if k != KEY} for line in lines]
    rest = {k: v for k, v in answer.items() if k not in (KEY, "lines")}
    return rest | ({KEY: picked} if picked else {}) | {"lines": clean}


def picked(episode: dict[str, Any]) -> list[dict[str, Any]]:
    """The lines of the short version, in order."""
    lines = episode.get("lines") or []
    return [lines[n - 1] for n in episode.get(KEY) or ()]


def text(episode: dict[str, Any]) -> str:
    """The short version as it will be heard, for the review."""
    return "\n".join(f"{line['who']}: {str(line['ua']).strip()}" for line in picked(episode))


def problems(episode: dict[str, Any]) -> list[str]:
    """What is wrong with the marked lines; empty when there are none."""
    from hivewood.episode import NARRATOR

    if KEY not in episode:
        return []
    numbers, total = episode[KEY], len(episode.get("lines") or [])
    if (
        not isinstance(numbers, list)
        or not numbers
        or any(isinstance(n, bool) or not isinstance(n, int) for n in numbers)
        or numbers != sorted(set(numbers))
        or not 1 <= numbers[0] <= numbers[-1] <= total
    ):
        return [f"short: must be line numbers from 1 to {total}, in order, each once"]
    found = []
    if numbers[0] != 1:
        found.append("short: line 1, the hook, must be in it")
    if numbers[-1] != total:
        found.append(f"short: line {total}, the payoff that loops, must be in it")
    if sum(line.get("who") != NARRATOR for line in picked(episode)) < MIN_HERO_LINES:
        found.append(f"short: at least {MIN_HERO_LINES} lines of the heroes")
    return found


def script_problems(episode: dict[str, Any]) -> list[str]:
    """A new script must mark its short version, of the right length (nothing is cut after)."""
    from hivewood.timing import estimate

    if not episode.get(KEY):
        return ["short: no line is marked `short: true`; mark the 20-30 s version for YouTube"]
    if problems(episode):
        return []  # named by the validator
    seconds, (low, high) = estimate(picked(episode)), AIM
    if low <= seconds <= high:
        return []
    return [
        f"short: its lines take about {seconds:.0f} s, need {low:g}-{high:g} s;"
        f" mark {'more' if seconds < low else 'fewer or shorter'} lines"
    ]


# --- the short version as an episode of its own -----------------------------------------


def version_id(episode_id: str) -> str:
    return f"{episode_id}-short"


def is_short(episode: dict[str, Any]) -> bool:
    return bool(episode.get(OF))


def _load(episode_path: Path) -> dict[str, Any]:
    from hivewood.episode import episode_file

    try:
        data = yaml.safe_load(episode_file(episode_path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


def marked(episode_path: Path) -> bool:
    """The episode on disk has a short version."""
    return bool(_load(episode_path).get(KEY))


def derive(episode: dict[str, Any]) -> dict[str, Any]:
    """The short version as an episode: the marked lines, the rest as in the long one."""
    from hivewood.episode import NARRATOR
    from hivewood.timing import estimate

    lines = [dict(line) for line in picked(episode)]
    heroes = {line["who"] for line in lines} - {NARRATOR}
    for mark in ("enter", "exit"):  # with fewer heroes left, all may come or go in step (T58)
        if len(heroes) > 1 and {ln["who"] for ln in lines if ln.get(mark)} == heroes:
            for line in lines:
                line.pop(mark, None)
    # The new place is drawn by now and known by its id; the guest may have no line here.
    gone = {KEY, "lines", "new_place"}
    if (episode.get("guest") or {}).get("key") not in heroes:
        gone.add("guest")
    return {k: v for k, v in episode.items() if k not in gone} | {
        "id": version_id(str(episode["id"])),
        OF: str(episode["id"]),
        "estimate_s": round(estimate(lines), 1),
        "lines": lines,
    }


def on_youtube(episode: dict[str, Any]) -> dict[str, Any]:
    """What the viewers of the episode saw on YouTube: its short version, when it has one."""
    return derive(episode) if episode.get(KEY) else episode


def write(root: Path, episode_path: Path) -> Path | None:
    """`work/<id>-short/episode.yaml` made anew from the episode; None when it has no short
    version. Not under `episodes/`: it is no episode of the day, only a second build."""
    from hivewood.episode import EPISODE_FILE

    episode = _load(episode_path)
    if not episode.get(KEY):
        return None
    path = root / WORK / version_id(str(episode["id"])) / EPISODE_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    text = yaml.safe_dump(derive(episode), allow_unicode=True, sort_keys=False)
    path.write_text(text, encoding="utf-8")
    return path


def built(root: Path, episode_path: Path) -> Path | None:
    """The file the short version was built from, with the tempo it was voiced at
    (`timing.fit`); made anew only when it is gone."""
    path = root / WORK / version_id(episode_path.parent.name) / episode_path.name
    return path if path.is_file() else write(root, episode_path)


def voiced_at(root: Path, episode: dict[str, Any]) -> dict[str, Any]:
    """`on_youtube`, with the tempo its clips have: a short version may get one of its own."""
    seen = on_youtube(episode)
    kept = _load(root / WORK / str(seen["id"])) if is_short(seen) else {}
    return seen | ({"tempo": kept["tempo"]} if kept.get("tempo") else {})
