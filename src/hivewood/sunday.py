"""The Sunday episode: the week's whole story, 4-6 minutes (task T68, spec F19).

On Saturday, after the day's release, the writers' room gets the week's plan (T67) and the
reels released this week, and writes one long script in parts: an `opening` that sets the
week's question, every released reel as a `moment` in order (its lines kept exactly as
released, copied here by the code, never by the model), `bridge`s between them that show why
each hero acts as he does, and a `finale` that answers the question and is in no reel.

The code checks every answer (`Brain.ask_valid`): the parts' order, each released moment
once, a bridge between every two moments, known scenes, the episode rules of a reel
(`episode.validate`), the authenticity checks on every new line (his words and the folk
library, no strong word at the start, nobody's кум but the kin), and the length: 4-6 minutes,
counted from the reels' voiced seconds and the new lines' characters.

The episode is `episodes/<NNN>-<Sunday>/episode.yaml` with `format: long`, the week and its
`parts` (kind, title, scene, `start` and `count` of its lines in the flat `lines`, a moment's
number and reel). It is Sunday's slot: built, previewed and released like a reel, as a
regular YouTube video (postpilot T40).
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

import yaml
from brain import flavour

from hivewood import mix, short, week, writers
from hivewood.brain import Brain, Job
from hivewood.episode import EPISODE_FILE, NARRATOR, World, validate

EPISODES = Path("episodes")
OUT = Path("out")
WEEK_EPISODE = Job("week-episode", voice=True, timeout=20 * 60)
LONG = "long"
LENGTH = (240.0, 360.0)  # seconds: 4-6 minutes, the voiced video
AIM = (255.0, 330.0)  # the script's count before voicing, inside LENGTH with room for error
SECONDS_PER_CHAR = 0.09  # the released reels' voiced seconds per character, pauses included
NEW = ("opening", "bridge", "finale")
LINE_DROP = ("enter", "exit")  # a reel's comings and goings stay in its own plan (T58)
CHAPTER_MIN_S = 10  # YouTube ignores chapters shorter than this


class SundayError(RuntimeError):
    """No Sunday episode can be written: no plan, or no released reel this week."""


def is_long(episode: dict[str, Any]) -> bool:
    return episode.get("format") == LONG


def parts(episode: dict[str, Any]) -> list[tuple[dict[str, Any], list[dict[str, Any]]]]:
    """Each part of a long episode with its lines."""
    lines = episode.get("lines") or []
    return [(p, lines[p["start"] : p["start"] + p["count"]]) for p in episode.get("parts") or ()]


# --- the week's reels -------------------------------------------------------------------


def reels(root: Path, plan: dict[str, Any], states: dict[str, str]) -> dict[int, dict[str, Any]]:
    """Moment number -> the released episode that told it this week (`states`: queue), its
    short version when it has one (T100): six reels of 62-90 s are 6-9 minutes alone."""
    found: dict[int, dict[str, Any]] = {}
    for path in sorted((root / EPISODES).glob(f"*/{EPISODE_FILE}")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if data.get("week") != plan["week"] or is_long(data) or not data.get("moment"):
            continue
        if states.get(str(data.get("id"))) != "released":
            continue
        # a later one of the same moment wins
        found[int(data["moment"])] = short.voiced_at(root, data)
    return dict(sorted(found.items()))


def reel_seconds(root: Path, episode: dict[str, Any]) -> float:
    """The reel's voiced length, or its characters' estimate when it has no timeline."""
    path = root / OUT / str(episode["id"]) / "timeline.json"
    if path.is_file():
        return float(json.loads(path.read_text(encoding="utf-8"))["seconds"])
    return chars_seconds(episode.get("lines") or [])


def chars_seconds(lines: list[dict[str, Any]]) -> float:
    chars = sum(len(str(line.get("ua", ""))) for line in lines)
    return chars * SECONDS_PER_CHAR + sum(float(line.get("pause") or 0) for line in lines)


# --- the script -------------------------------------------------------------------------


def assemble(
    answer: dict[str, Any],
    released: dict[int, dict[str, Any]],
    plan: dict[str, Any],
    ep_id: str,
    sunday: dt.date,
) -> dict[str, Any]:
    """The episode from the model's parts, a moment's lines copied from its reel."""
    lines: list[dict[str, Any]] = []
    out_parts = []
    for part in answer["parts"]:
        kind = part["kind"]
        entry: dict[str, Any] = {"kind": kind, "title": part["title"], "scene": part["scene"]}
        if kind == "moment":
            reel = released.get(int(part.get("moment") or 0))
            got = (
                [{k: v for k, v in ln.items() if k not in LINE_DROP} for ln in reel["lines"]]
                if reel
                else []
            )
            entry["moment"] = int(part.get("moment") or 0)
            if reel:
                entry["reel"] = reel["id"]
                if reel.get("tempo"):  # its clips are voiced at it (T90)
                    entry["tempo"] = reel["tempo"]
                entry["scene"] = reel.get("scene", part["scene"])
        else:
            got = [dict(ln) for ln in part.get("lines") or ()]
            if part.get("what"):
                entry["what"] = part["what"]
        entry |= {"start": len(lines), "count": len(got)}
        lines += got
        out_parts.append(entry)
    heroes = {str(ln.get("who", "")) for ln in lines} - {NARRATOR}
    return {
        "id": ep_id,
        "title": answer["title"],
        "date": sunday,
        "source": f"week:{plan['week']}",
        "format": LONG,
        "week": plan["week"],
        "political": mix.kind(heroes) != "plain",
        "scene": out_parts[0]["scene"] if out_parts else "",
        "hook": answer["hook"],
        "loop": answer["loop"],
        "post": answer["post"],
        "estimate_s": 0.0,
        "parts": out_parts,
        "lines": lines,
    }


def estimate(root: Path, episode: dict[str, Any], released: dict[int, dict[str, Any]]) -> float:
    """Seconds: each moment's reel as voiced, each new part from its characters."""
    total = 0.0
    for part, lines in parts(episode):
        reel = released.get(int(part.get("moment") or 0)) if part["kind"] == "moment" else None
        total += reel_seconds(root, reel) if reel else chars_seconds(lines)
    return round(total, 1)


def problems(
    root: Path,
    episode: dict[str, Any],
    answer: dict[str, Any],
    released: dict[int, dict[str, Any]],
    world: World,
    items: flavour.Folk | None,
    rules: writers.Rules,
) -> list[str]:
    """What the long script breaks; empty when it can be kept."""
    out = []
    kinds = [p["kind"] for p in answer["parts"]]
    if kinds[:1] != ["opening"] or kinds.count("opening") != 1:
        out.append("parts: exactly one opening, first")
    if kinds[-1:] != ["finale"] or kinds.count("finale") != 1:
        out.append("parts: exactly one finale, last")
    told = [int(p.get("moment") or 0) for p in answer["parts"] if p["kind"] == "moment"]
    if told != list(released):
        out.append(
            f"parts: the moments must be exactly the released reels in order {list(released)},"
            f" each once; got {told}"
        )
    for a, b in zip(kinds, kinds[1:], strict=False):
        if a == "moment" and b == "moment":
            out.append("parts: a bridge between every two moments")
            break
    new_lines: list[dict[str, Any]] = []
    for n, part in enumerate(answer["parts"], start=1):
        if part["scene"] not in world.scenes and part["kind"] != "moment":
            out.append(f"part {n}: unknown scene {part['scene']!r}")
        if part["kind"] in NEW:
            if not part.get("lines"):
                out.append(f"part {n} ({part['kind']}): it needs its lines")
            new_lines += part.get("lines") or []
        elif part.get("lines"):
            out.append(f"part {n} (moment): give no lines, the reel's are kept as released")
    out += validate(episode, world)
    fresh = {"title": episode["title"], "hook": episode["hook"], "lines": new_lines}
    out += [
        f"new lines: {p}" for p in writers.flavour_problems(fresh, items, rules, hero_his=False)
    ]
    out += [f"new {p}" for p in writers.kin_problems(fresh)]
    seconds = estimate(root, episode, released)
    low, high = AIM
    if not low <= seconds <= high:
        out.append(
            f"length: about {seconds:.0f} s counted, need {low:.0f}-{high:.0f} s (about 5 minutes);"
            f" {'add' if seconds < low else 'cut'} new lines"
        )
    return out


def _plan_block(plan: dict[str, Any]) -> str:
    return "The week's plan:\n" + yaml.safe_dump(
        {k: plan[k] for k in ("week", "question", "heroes", "moments", "finale")},
        allow_unicode=True,
        sort_keys=False,
        width=100,
    )


def _reels_block(root: Path, released: dict[int, dict[str, Any]]) -> str:
    rows = []
    for n, reel in released.items():
        lines = "\n".join(f"  - {ln['who']}: {ln['ua']}" for ln in reel.get("lines") or ())
        rows.append(
            f"Moment {n}: {reel['id']} «{reel['title']}», scene {reel.get('scene')},"
            f" {reel_seconds(root, reel):.0f} s\n{lines}"
        )
    return "The reels released this week, in order:\n\n" + "\n\n".join(rows)


def next_id(root: Path, day: dt.date) -> str:
    numbers = [
        int(m.group(1)) for p in (root / EPISODES).iterdir() if (m := re.match(r"^(\d+)-", p.name))
    ]
    return f"{max(numbers, default=0) + 1:03d}-{day:%Y%m%d}"


def existing(root: Path, sunday: dt.date) -> Path | None:
    """The long episode already written for this Sunday."""
    for path in sorted((root / EPISODES).glob(f"*/{EPISODE_FILE}")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if is_long(data) and data.get("date") == sunday:
            return path
    return None


def write(brain: Brain, day: dt.date, states: dict[str, str]) -> Path:
    """The Sunday episode of the week of `day`, written and checked; its episode.yaml."""
    root = brain.root.resolve()
    sunday = week.monday(day) + dt.timedelta(days=6)
    plan = week.load(root, sunday)
    if plan is None:
        raise SundayError(f"no week plan for {week.week_id(sunday)}")
    released = reels(root, plan, states)
    if not released:
        raise SundayError(f"{plan['week']}: no reel of the week was released")
    world = World.load(root)
    items = flavour.load(brain.data)
    numbers = writers.rules(root)
    ep_id = next_id(root, sunday)
    sent = flavour.pick(items or {}, _plan_block(plan), ep_id, (), writers.PICK)
    folk = flavour.block(sent) + "\n\n" + writers.shares_note(numbers)
    kept: dict[str, Any] = {}

    def check(answer: dict[str, Any]) -> list[str]:
        episode = assemble(answer, released, plan, ep_id, sunday)
        kept["episode"] = episode
        return problems(root, episode, answer, released, world, items, numbers)

    task = writers._task(
        writers.show(root),
        writers.world_block(root),
        folk,
        _plan_block(plan),
        _reels_block(root, released),
    )
    brain.ask_valid(WEEK_EPISODE, task, check)
    episode = kept["episode"]
    episode["estimate_s"] = estimate(root, episode, released)
    path = root / EPISODES / ep_id / EPISODE_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(episode, allow_unicode=True, sort_keys=False), "utf-8")
    return path


# --- chapters ---------------------------------------------------------------------------


def _clock(seconds: float) -> str:
    whole = int(seconds)
    return f"{whole // 60}:{whole % 60:02d}"


def chapters(episode: dict[str, Any], timeline: dict[str, Any]) -> str:
    """YouTube chapters: 0:00 at the opening, one at each moment, one at the finale, each
    from its first voiced line; a chapter under 10 s after the one before is left out."""
    fps = float(timeline["fps"])
    starts = {int(t["index"]): t["start"] / fps for t in timeline.get("lines") or ()}
    rows: list[tuple[float, str]] = []
    for part, _ in parts(episode):
        if part["kind"] == "bridge" or not part["count"]:
            continue
        at = 0.0 if not rows else starts.get(part["start"], 0.0)
        if rows and at - rows[-1][0] < CHAPTER_MIN_S:
            continue
        rows.append((at, part["title"]))
    if len(rows) < 3:  # YouTube needs three chapters at least
        return ""
    return "\n".join(f"{_clock(at)} {title}" for at, title in rows)
