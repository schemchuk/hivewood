"""A week is one story (spec F19, task T67, his "так" 2026-12-15).

On Monday morning, before the day's idea, the writers' room plans the week's story from the
day's research snapshot and the cast: a question or a trouble in the village, the heroes it
shows with their sides (what each wants, what each hides), six moments for Monday to
Saturday and the finale, kept for Sunday's long episode (T68). The plan lives in
`episodes/week-<ISO year>-W<week>.yaml`.

Each day the ideas job gets the day's moment; every reel still stands alone (hook, payoff,
loop, the same virality bar) and names the moment it tells (`week`, `moment` in its
episode.yaml). Who appears is the story's choice (spec F37): each moment holds at most the
stage's heroes (`growth.yaml` `cast.max_on_stage`). A day whose reel
never reached release (no reel, dropped) is noted on its moment as `left`, so Sunday tells
around it.
"""

from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from hivewood import growth, places
from hivewood.brain import Brain, Job

EPISODES = Path("episodes")
WEEK = Job("week", timeout=5 * 60)
MOMENTS = 6  # Monday to Saturday; Sunday is the long episode
LAST_PLAN_DAY = 2  # Wednesday: later too few moments are left for a week's story (T99)


class WeekError(RuntimeError):
    """A week plan file that cannot be read."""


def week_id(day: dt.date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-W{week:02d}"


def monday(day: dt.date) -> dt.date:
    return day - dt.timedelta(days=day.weekday())


def path(root: Path, day: dt.date) -> Path:
    return root / EPISODES / f"week-{week_id(day)}.yaml"


def moment_of(day: dt.date) -> int | None:
    """The moment a day tells: Monday 1 .. Saturday 6; Sunday none (the long episode)."""
    return day.weekday() + 1 if day.weekday() < MOMENTS else None


def load(root: Path, day: dt.date) -> dict[str, Any] | None:
    file = path(root, day)
    if not file.is_file():
        return None
    try:
        plan = yaml.safe_load(file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise WeekError(f"{file.name}: not valid YAML ({exc})") from None
    if not isinstance(plan, dict) or len(plan.get("moments") or ()) != MOMENTS:
        raise WeekError(f"{file.name}: not a week plan with {MOMENTS} moments")
    return plan


def save(root: Path, plan: dict[str, Any]) -> Path:
    file = path(root, plan["monday"])
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(yaml.safe_dump(plan, allow_unicode=True, sort_keys=False), "utf-8")
    return file


# --- the plan ---------------------------------------------------------------------------


def problems(
    answer: dict[str, Any],
    heroes: set[str],
    levers: growth.Growth,
    scenes: frozenset[str] = frozenset(),
    taken: tuple[str, ...] = (),
) -> list[str]:
    """What a planned week breaks: unknown heroes, a moment's hero without a side, a moment
    with more heroes than the stage holds, an unknown scene, and a moment at the place of
    either of the two before it (T84; `taken`: the scenes of the last episodes made)."""
    out = []
    sides = [str(h.get("who", "")) for h in answer.get("heroes") or ()]
    for who in sides:
        if who not in heroes:
            out.append(f"heroes: unknown hero {who!r}")
    if len(set(sides)) != len(sides):
        out.append("heroes: each hero once")
    moments = answer.get("moments") or []
    if len(moments) != MOMENTS:
        out.append(f"moments: exactly {MOMENTS}, Monday to Saturday")
    for n, moment in enumerate(moments, start=1):
        cast = [str(h) for h in moment.get("heroes") or ()]
        for who in cast:
            if who not in heroes:
                out.append(f"moment {n}: unknown hero {who!r}")
            elif who not in sides:
                out.append(f"moment {n}: {who} has no side in `heroes` (wants, hides)")
        out += levers.stage.problems(cast, f"moment {n}")
        scene = str(moment.get("scene", ""))
        if scenes and scene not in scenes:
            out.append(f"moment {n}: unknown scene {scene!r}")
        recent = [*taken, *(str(m.get("scene", "")) for m in moments[: n - 1])][-places.BEFORE :]
        if any(places.place(s) == places.place(scene) for s in recent):
            out.append(
                f"moment {n}: {scene} is the place of one of the two days before; take "
                "another place (a time of day is the same place)"
            )
    return out


def plan(brain: Brain, snapshot: Path, day: dt.date) -> dict[str, Any]:
    """The week of `day` planned from one research snapshot; not saved."""
    from hivewood import writers
    from hivewood.episode import World

    root = brain.root.resolve()
    snapshot = (snapshot if snapshot.is_absolute() else root / snapshot).resolve()
    world = World.load(root)
    heroes = set(world.heroes)
    levers = growth.load(root, heroes)
    start = monday(day)
    last = places.before(root, "~")  # every episode made: ids sort below "~"
    taken = tuple(scene for _, scene in last)
    recent = "\n".join(writers.recent_titles(root)) or "(none yet)"
    task = writers._task(
        writers.show(root),
        writers.model(root),
        writers.world_block(root),
        f"Episodes already made (do not repeat their situations):\n{recent}",
        levers.stage.note(),
        "The last episodes made were at: "
        + (", ".join(f"`{s}`" for s in taken) or "(none yet)")
        + ". Monday's moment takes another place.",
        levers.ideas_note(),
        f"Research snapshot `{snapshot.name}`:\n{snapshot.read_text(encoding='utf-8')}",
    )
    answer = brain.ask_valid(WEEK, task, lambda a: problems(a, heroes, levers, world.scenes, taken))
    return {
        "week": week_id(day),
        "monday": start,
        "snapshot": snapshot.relative_to(root).as_posix(),
        "question": answer["question"],
        "heroes": answer["heroes"],
        "moments": [
            {"n": n, "day": start + dt.timedelta(days=n - 1)} | dict(m)
            for n, m in enumerate(answer["moments"], start=1)
        ],
        "finale": answer["finale"],
    }


# --- the days of the week ---------------------------------------------------------------


@dataclass(frozen=True)
class Today:
    """The day's moment of the week's plan."""

    plan: dict[str, Any]
    n: int

    @property
    def moment(self) -> dict[str, Any]:
        return self.plan["moments"][self.n - 1]

    def tag(self) -> dict[str, Any]:
        """What an idea and its episode carry to name the moment they tell."""
        return {"week": self.plan["week"], "moment": self.n}

    def note(self) -> str:
        """The ideas job's part: the week's story and the day's moment."""
        sides = "\n".join(
            f"- `{h['who']}` wants: {h['wants']}; hides: {h['hides']}" for h in self.plan["heroes"]
        )
        days = []
        for m in self.plan["moments"]:
            state = "today" if m["n"] == self.n else ("left out" if m.get("left") else "")
            mark = f" ({state})" if state else ""
            days.append(f"{m['n']}. {m['title']}{mark}: {m['what']}")
        moment = self.moment
        place = f"; place: `{moment['scene']}`" if moment.get("scene") else ""
        return (
            f"This week is one story (spec F19). The week's question: {self.plan['question']}\n"
            f"The heroes and their sides:\n{sides}\n"
            "The six moments, Monday to Saturday (the finale is kept for Sunday, never in a "
            "reel):\n" + "\n".join(days) + "\n\n"
            f"Today's moment is {self.n} of {MOMENTS}: {moment['title']}: {moment['what']} "
            f"(heroes: {', '.join(moment['heroes'])}{place}). Every idea tells this moment, and is "
            "still a whole joke of its own for a viewer who saw no other reel: its own hook, "
            "payoff and loop, the same virality bar."
        )


def today(root: Path, day: dt.date) -> Today | None:
    """The day's moment, or None: no plan this week, or Sunday."""
    n = moment_of(day)
    found = load(root, day) if n is not None else None
    return Today(found, n) if found is not None and n is not None else None


def told(root: Path, day: dt.date, n: int, episode_id: str) -> Path | None:
    """Note that `episode_id` tells moment `n` of the week of `day` (the live reel of the day:
    a later idea of the same day replaces a dropped one)."""
    found = load(root, day)
    if found is None:
        return None
    moment = found["moments"][n - 1]
    moment["episode"] = episode_id
    moment.pop("left", None)
    return save(root, found)


def settle(root: Path, day: dt.date, states: dict[str, str]) -> Path | None:
    """Mark the past days of the week whose reel left the plan: no reel told the moment, or
    its reel was dropped (`states`: episode id -> queue state). Returns the file when it
    changed."""
    found = load(root, day)
    if found is None:
        return None
    changed = False
    for moment in found["moments"]:
        if moment["day"] >= day or moment.get("left"):
            continue
        episode = moment.get("episode")
        if not episode:
            why = "no reel told it"
        elif states.get(str(episode)) == "dropped":
            why = f"{episode} was dropped"
        else:
            continue
        moment["left"] = why
        changed = True
    return save(root, found) if changed else None


def report_line(root: Path, day: dt.date) -> str | None:
    """The daily report's line: "тиждень: <question>, момент n з 6" (Sunday: the finale)."""
    try:
        found = load(root, day)
    except WeekError:
        return None
    if found is None:
        return None
    n = moment_of(day)
    if n is None:
        return f"🧵 тиждень: {found['question']}, сьогодні фінал (довга серія)"
    left = found["moments"][n - 1].get("left")
    return f"🧵 тиждень: {found['question']}, момент {n} з {MOMENTS}" + (
        " (випав із плану)" if left else ""
    )


def dumps(plan: dict[str, Any]) -> str:
    """The plan as JSON for printing (dates as text)."""
    return json.dumps(plan, ensure_ascii=False, indent=2, default=str)
