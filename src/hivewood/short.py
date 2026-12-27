"""The short version of a reel, for YouTube (T100, spec F10, ADR 010).

The writer marks some of the script's own lines as a whole joke of 20-30 s; `episode.yaml`
keeps their numbers, from 1, in `short`. No new words: the short version says what the long
one says. TikTok, Facebook and Instagram get the long version.
"""

from __future__ import annotations

from typing import Any

from hivewood import outro

KEY = "short"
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
