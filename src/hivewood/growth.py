"""Growth levers (T26, the producer's ADR 013): `growth.yaml`, read on every run.

The values that move promotion live in one plain file at the repo root, so the producer can
change one of them by a small PR and undo it by a revert: the release time, the episode
length, the virality weights and bar, the ideas' lean on heroes, the mix of political
episodes and how often regular heroes appear (T30), who stays in every episode (T30b), the
hashtag count, short briefs to the writer jobs, and who renders the video (T36). A brief
says what to aim at; the lines, titles and posts stay the jobs' own.
`problems` checks every range; `hivewood validate` reports them.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeGuard

import yaml

from hivewood.mix import Cast

FILE = Path("growth.yaml")
ITEMS = tuple(f"V{n}" for n in range(1, 8))
IDEAS_BRIEFS = ("topics",)
SCRIPT_BRIEFS = ("hook", "structure", "ending", "loop", "flow", "title", "cover", "description")
BRIEFS = IDEAS_BRIEFS + SCRIPT_BRIEFS
BRIEF_MAX = 300

RELEASE = (dt.time(9), dt.time(22))  # after the 08:00 preview
LENGTH = (8.0, 60.0)
WEIGHT = (0, 40)
BAR = (60, 85)
HERO_WEIGHT = (0, 10)
OF_4 = (0, 4)
REGULAR_OF = (2, 10)
STAGE = (3, 6)
HASHTAGS = (0, 5)
HASHTAG = re.compile(r"(?<!\w)#\w+")
RENDERERS = ("assembly", "own")  # T36: the shared renderer, or our own as the fallback
TIME = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")

# Today's numbers, the ones the prompts and docs were written for.
TODAY_LENGTH = (10.0, 30.0)
TODAY_HASHTAGS = 0


class GrowthError(ValueError):
    """`growth.yaml` is missing or has values out of range; one message per problem."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("\n".join(problems))


@dataclass(frozen=True)
class Growth:
    release: dt.time
    min_s: float
    max_s: float
    weights: dict[str, int]
    bar: int
    heroes: dict[str, int] = field(default_factory=dict)
    political_of_4: int = 3
    together: float = 0.5
    regulars: dict[str, tuple[int, int]] = field(default_factory=dict)
    cast: Cast = field(default_factory=Cast)
    hashtags: int = 0
    briefs: dict[str, str] = field(default_factory=dict)
    render: str = "assembly"

    def ideas_note(self) -> str:
        """The block for the ideas job; empty when nothing differs from today."""
        rows = []
        lean = {k: v for k, v in self.heroes.items() if v}
        if lean:
            total = sum(lean.values())
            shares = ", ".join(f"{k} {v / total:.0%}" for k, v in lean.items())
            rows.append(f"- Heroes: lean on these cast keys, in about these shares: {shares}.")
        rows += _briefs(self.briefs, IDEAS_BRIEFS)
        return _block(rows)

    def script_note(self) -> str:
        """The block for the script and rework jobs; empty when nothing differs from today."""
        rows = []
        if (self.min_s, self.max_s) != TODAY_LENGTH:
            rows.append(
                f"- Length: {self.min_s:g}-{self.max_s:g} seconds spoken; this replaces the "
                "seconds given above."
            )
        if self.hashtags != TODAY_HASHTAGS:
            rows.append(
                f"- `post`: up to {self.hashtags} hashtags at the end; this replaces "
                "'no hashtags' above."
            )
        rows += _briefs(self.briefs, SCRIPT_BRIEFS)
        return _block(rows)


def _briefs(briefs: dict[str, str], keys: tuple[str, ...]) -> list[str]:
    return [f"- {k.capitalize()}: {briefs[k].strip()}" for k in keys if briefs.get(k, "").strip()]


def _block(rows: list[str]) -> str:
    if not rows:
        return ""
    return "Aims for now (growth.yaml; they set the aim, the words stay yours):\n" + "\n".join(rows)


def _map(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _int(value: Any) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def _number(value: Any) -> TypeGuard[int | float]:
    return isinstance(value, int | float) and not isinstance(value, bool)


def problems(data: Any, heroes: set[str] | None = None) -> list[str]:
    """Every range broken by the parsed `growth.yaml`; `heroes` are the cast's keys."""
    if not isinstance(data, dict):
        return ["growth.yaml must be a mapping"]
    out: list[str] = []
    known = {"release", "length", "virality", "heroes", "political", "regulars", "cast"}
    known.add("hashtags")
    known.add("briefs")
    known.add("render")
    out += [f"unknown key {k!r}" for k in sorted(set(data) - known, key=str)]

    time = _map(data.get("release")).get("time")
    match = TIME.match(time) if isinstance(time, str) else None
    if match is None:
        out.append("release.time must be HH:MM")
    elif not RELEASE[0] <= dt.time(int(match[1]), int(match[2])) <= RELEASE[1]:
        out.append(f"release.time {time} is outside 09:00-22:00")

    length = _map(data.get("length"))
    low, high = length.get("min_s"), length.get("max_s")
    for name, value in (("min_s", low), ("max_s", high)):
        if not _number(value) or not LENGTH[0] <= value <= LENGTH[1]:
            out.append(f"length.{name} must be a number of seconds in 8-60")
    if _number(low) and _number(high) and low >= high:
        out.append("length.min_s must be below length.max_s")

    virality = _map(data.get("virality"))
    weights = virality.get("weights")
    if not isinstance(weights, dict) or sorted(weights) != list(ITEMS):
        out.append("virality.weights must name V1-V7, each once")
    else:
        bad = [k for k in ITEMS if not _int(weights[k]) or not WEIGHT[0] <= weights[k] <= WEIGHT[1]]
        out += [f"virality.weights.{k} must be a whole number in 0-40" for k in bad]
        if not bad:
            if sum(weights.values()) != 100:
                out.append(f"virality.weights add up to {sum(weights.values())}, not 100")
            out += [f"virality.weights.{k} must be above 0" for k in ("V1", "V3") if not weights[k]]
    bar = virality.get("bar")
    if not _int(bar) or not BAR[0] <= bar <= BAR[1]:
        out.append("virality.bar must be a whole number in 60-85")

    lean = data.get("heroes", {})
    if not isinstance(lean, dict):
        out.append("heroes must be a mapping of cast key -> weight")
    else:
        for key, weight in lean.items():
            if heroes is not None and key not in heroes:
                out.append(f"heroes.{key}: not in the cast")
            if not _int(weight) or not HERO_WEIGHT[0] <= weight <= HERO_WEIGHT[1]:
                out.append(f"heroes.{key} must be a whole number in 0-10")
        if lean and not any(_int(w) and w > 0 for w in lean.values()):
            out.append("heroes: at least one weight above 0, or leave it empty")

    political = _map(data.get("political"))
    of_4, together = political.get("of_4"), political.get("together")
    if not _int(of_4) or not OF_4[0] <= of_4 <= OF_4[1]:
        out.append("political.of_4 must be a whole number in 0-4")
    if not _number(together) or not 0 <= together <= 1:
        out.append("political.together must be a share in 0-1")

    regulars = data.get("regulars", {})
    if not isinstance(regulars, dict):
        out.append("regulars must be a mapping of cast key -> {in, of}")
    else:
        for key, rate in regulars.items():
            if heroes is not None and key not in heroes:
                out.append(f"regulars.{key}: not in the cast")
            rate = _map(rate)
            times, of = rate.get("in"), rate.get("of")
            if not _int(of) or not REGULAR_OF[0] <= of <= REGULAR_OF[1]:
                out.append(f"regulars.{key}.of must be a whole number in 2-10")
            elif not _int(times) or not 0 <= times <= of:
                out.append(f"regulars.{key}.in must be a whole number in 0-{of}")

    cast = data.get("cast", {})
    if not isinstance(cast, dict):
        out.append("cast must be a mapping with always, core, two_out_of_4")
    else:
        for part in ("always", "core"):
            keys = cast.get(part, [])
            if not isinstance(keys, list) or not all(isinstance(k, str) for k in keys):
                out.append(f"cast.{part} must be a list of cast keys")
                continue
            if heroes is not None:
                out += [f"cast.{part}.{k}: not in the cast" for k in keys if k not in heroes]
        both = set(cast.get("always") or []) & set(cast.get("core") or [])
        out += [f"cast.{k}: both always and core" for k in sorted(both)]
        two = cast.get("two_out_of_4", 1)
        if not _int(two) or not OF_4[0] <= two <= OF_4[1]:
            out.append("cast.two_out_of_4 must be a whole number in 0-4")
        stage = cast.get("max_on_stage", 4)
        if not _int(stage) or not STAGE[0] <= stage <= STAGE[1]:
            out.append("cast.max_on_stage must be a whole number in 3-6")
        elif _int(stage) and len(set(cast.get("always") or [])) + 3 > stage:
            out.append("cast.max_on_stage leaves no room for one core hero beside both")
        away = cast.get("away", 0)
        if not _int(away) or not 0 <= away <= 6:
            out.append("cast.away must be a whole number in 0-6 (0: off)")

    if data.get("render", "assembly") not in RENDERERS:
        out.append("render must be assembly or own")

    tags = data.get("hashtags")
    if not _int(tags) or not HASHTAGS[0] <= tags <= HASHTAGS[1]:
        out.append("hashtags must be a whole number in 0-5")

    briefs = data.get("briefs")
    if not isinstance(briefs, dict):
        out.append("briefs must be a mapping")
    else:
        out += [f"briefs.{k}: unknown brief" for k in sorted(set(briefs) - set(BRIEFS), key=str)]
        out += [f"briefs.{k} is missing" for k in BRIEFS if k not in briefs]
        for key in BRIEFS:
            text = briefs.get(key)
            if key not in briefs:
                continue
            if not isinstance(text, str):
                out.append(f"briefs.{key} must be text")
            elif len(text) > BRIEF_MAX:
                out.append(f"briefs.{key} is {len(text)} characters, at most {BRIEF_MAX}")
            elif "\n" in text.strip():
                out.append(f"briefs.{key} must be one paragraph")
    return out


def read(root: Path) -> Any:
    path = root / FILE
    if not path.is_file():
        raise GrowthError([f"{FILE}: no such file"])
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise GrowthError([f"{FILE}: not valid YAML ({exc})"]) from None


def check(root: Path, heroes: set[str] | None = None) -> list[str]:
    """`problems` of the repo's `growth.yaml`, each prefixed with the file name."""
    try:
        data = read(root)
    except GrowthError as exc:
        return exc.problems
    return [f"{FILE}: {p}" for p in problems(data, heroes)]


def load(root: Path, heroes: set[str] | None = None) -> Growth:
    """The repo's levers; raises `GrowthError` when any value is out of range."""
    data = read(root)
    found = problems(data, heroes)
    if found:
        raise GrowthError([f"{FILE}: {p}" for p in found])
    hour, minute = map(int, data["release"]["time"].split(":"))
    return Growth(
        release=dt.time(hour, minute),
        min_s=float(data["length"]["min_s"]),
        max_s=float(data["length"]["max_s"]),
        weights=dict(data["virality"]["weights"]),
        bar=int(data["virality"]["bar"]),
        heroes=dict(data.get("heroes") or {}),
        political_of_4=int(data["political"]["of_4"]),
        together=float(data["political"]["together"]),
        regulars={k: (int(v["in"]), int(v["of"])) for k, v in (data.get("regulars") or {}).items()},
        cast=Cast(
            frozenset((data.get("cast") or {}).get("always") or []),
            frozenset((data.get("cast") or {}).get("core") or []),
            int((data.get("cast") or {}).get("two_out_of_4", 1)),
            int((data.get("cast") or {}).get("max_on_stage", 4)),
            int((data.get("cast") or {}).get("away", 0)),
        ),
        hashtags=int(data["hashtags"]),
        briefs={k: str(data["briefs"][k]) for k in BRIEFS},
        render=str(data.get("render", "assembly")),
    )


def hashtag_problems(post: str, allowed: int) -> list[str]:
    """`post` may carry at most `allowed` hashtags (growth.yaml `hashtags`)."""
    count = len(HASHTAG.findall(post))
    if count > allowed:
        return [f"post has {count} hashtags, at most {allowed} (growth.yaml)"]
    return []
