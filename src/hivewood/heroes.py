"""Heroes for assembly (task T34, assembly consumers part 3).

`characters/rig.yaml` is the one source of each hero's rig (viewBox, neck and shoulder
points, blink offset, `holds`) and of the poses it may take, out of those the adapter draws
(`draws`, remotion-2d's list). Hivewood's own render reads the same numbers from
`animation/src/heroes/rig.json`, written from the yaml by `hivewood heroes --write`; `problems`
names it when the two part, a pose the adapter does not draw, and an SVG that lacks a part id.
`entries` gives the `heroes` of an assets/v1 file; `check_with_assembly` asks assembly itself.
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import re
import shutil
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

if TYPE_CHECKING:
    from hivewood.assembly import Assembly

RIG_YAML = Path("characters/rig.yaml")
RIG_JSON = Path("animation/src/heroes/rig.json")
# The drawn style (T40, ADR 009): its own rig file and the json written from it.
RIG_DRAWN_YAML = Path("characters/rig.drawn.yaml")
RIG_DRAWN_JSON = Path("animation/src/heroes/rig.drawn.json")
CHECK_DIR = Path("work/heroes-check")
# The groups every hero SVG has (assets/v1 `hero`); assembly finds them by id.
PARTS = (
    "legs",
    "arm-back",
    "body",
    "head",
    "eyes-open",
    "eyes-closed",
    "mouth-closed",
    "mouth-open",
    "mouth-wide",
    "arm-front",
)
# The drawn human rig: two legs with hip and knee, back to front.
PARTS_DRAWN = (
    "leg-back",
    "arm-back",
    "body",
    "head",
    "eyes-open",
    "eyes-closed",
    "mouth-closed",
    "mouth-open",
    "mouth-wide",
    "leg-front",
    "arm-front",
)
# Inside the head group, so not parts of their own in assets/v1.5.
INSIDE_HEAD = ("eyes-open", "eyes-closed", "mouth-closed", "mouth-open", "mouth-wide")
LEGS = ("leg-front", "leg-back")
JOINTS = ("hip", "knee")
RIGHTS = ("source", "licence", "commercial", "ai_generated")
HERO_KEYS = {"svg", "neck", "front", "back", "blink", "holds", "poses"}
HERO_KEYS_DRAWN = (HERO_KEYS - {"poses"}) | {
    "moves",
    "legs",
    "walk",
    "views",
    "kind",
    "parts",
    "points",
    "cycles",
    "knees",
    "head_width",
}
# A view of a drawn hero (T53): its own art, joints and walk; the blink is the hero's.
VIEW_KEYS = {"svg", "neck", "front", "back", "legs", "walk", "parts", "points", "cycles"}
# The two builds of a drawn hero (T45, T46): a human (two legs, two arms) and a quadruped (four
# legs, a mane, no arms). A hero may list its own `parts` back to front (a tail, a held
# trident): the ones its kind needs must be in it. `points` gives the pivot of a part that
# turns around a point of its own (a tail).
QUAD_LEGS = ("leg-front-a", "leg-front-b", "leg-back-a", "leg-back-b")
# A flyer (T80, Бзинька from the beekeeper factory) has no legs: assembly's A-fly hero, its
# wings turn on their own loop (`flap`) and its ground shadow stays on the ground.
KIND_LEGS = {"human": LEGS, "quadruped": QUAD_LEGS, "flyer": ()}
KIND_PARTS = {
    "human": ("leg-back", "arm-back", "body", "head", "leg-front", "arm-front"),
    "quadruped": (
        "tail",
        "leg-front-b",
        "leg-back-b",
        "body",
        "leg-front-a",
        "leg-back-a",
        "mane",
        "head",
    ),
    "flyer": ("shadow", "wing-back", "wing-front", "arm-back", "body", "head", "arm-front"),
}
# The parts a hero of a kind must have when it lists its own (Колючка has no tail or mane).
KIND_NEEDS = KIND_PARTS | {"quadruped": ("body", *QUAD_LEGS, "head")}
VIEWS = ("side", "back")  # besides the front: the hero's own art
# The walk cycle (T41): four phases, each a turn per limb in degrees, a lift and a sway.
WALK_PHASES = 4
WALK_FIELDS = ("leg-front", "leg-back", "arm-front", "arm-back", "lift", "sway")
KIND_WALK = {
    "human": WALK_FIELDS,
    "quadruped": (*QUAD_LEGS, "head", "lift", "sway"),
    "flyer": (),
}
# What a drawn hero's `moves` may list: the five still poses, and the movements that have a
# cycle in the rig file (T51: a movement without one fails by name).
POSES_DRAWN = ("idle", "talking", "point", "shrug", "laugh")
# The movements after walk (T48) are `cycles` in the rig file: looped, a few phases each, any
# subset of the fields below turned, the same fields in every phase. A quadruped does only
# `walk`, `idle` and `head_shake`; a hero that holds a prop never turns `arm-back`.
MOVES_T48 = ("wave", "sit", "carry", "look_around", "hands_on_hips", "head_shake")
# T80, from the beekeeper factory: a flyer hovers and flies across (`fly`). Пилип's `typing`
# stayed in the factory: assembly does not draw it.
MOVES_T80 = ("fly",)
MOVES = (*MOVES_T48, *MOVES_T80)
CYCLES = ("walk", *MOVES)
# A movement of a part's own (T55): looped all the time, standing or walking, besides what the
# hero's movement does with that part (a tail's swish). It is a cycle in the rig file that no
# `moves` list names, so the director is never offered it; a part's `own` points at it.
OWN_MOVES = ("swish", "flap")
OWN_PARTS = ("tail", "wing-front", "wing-back")  # the parts an own movement may turn
CYCLE_FIELDS = {
    "human": (
        "leg-front",
        "leg-back",
        "shin-front",
        "shin-back",
        "arm-front",
        "arm-back",
        "head",
        "turn",
        "lift",
        "sway",
    ),
    "quadruped": ("head", "turn", "lift", "sway"),
    "flyer": ("arm-front", "arm-back", "head", "turn", "lift", "sway"),
}
# A hero with `knees: true` has its legs cut at the knee (T48, tools/drawn_knees.py): the parts
# `shin-back` / `shin-front` follow their leg and bend around its `knee` point.
SHINS = {"leg-back": "shin-back", "leg-front": "shin-front"}
KIND_MOVES = {
    "human": MOVES_T48,
    "quadruped": ("look_around", "head_shake"),
    "flyer": ("wave", "look_around", "head_shake", "fly"),
}
SVG_ID = re.compile(r"""\bid\s*=\s*["']([^"']+)["']""")


class HeroError(Exception):
    pass


@dataclass(frozen=True)
class Hero:
    id: str
    svg: str  # path from the repo root
    neck: tuple[float, float]
    front: tuple[float, float]
    back: tuple[float, float]
    blink: int
    holds: bool
    poses: tuple[str, ...]
    legs: dict[str, dict[str, tuple[float, float]]] | None = None  # drawn rigs only
    walk: dict[str, Any] | None = None  # drawn rigs only: {"cycle": frames, "phases": [...]}
    views: dict[str, Hero] | None = None  # drawn rigs only: `side` and `back`, each a Hero
    kind: str = "human"  # drawn rigs only: human or quadruped
    parts: tuple[str, ...] = ()  # drawn rigs only: the part ids back to front (not the face)
    cycles: dict[str, dict[str, Any]] | None = None  # drawn rigs only (T48): name -> cycle
    knees: bool = False  # drawn rigs only (T48): the legs are cut at the knee (shin parts)
    points: dict[str, tuple[float, float]] | None = None  # drawn rigs only: part -> pivot
    links: dict[str, dict[str, str]] | None = None  # drawn rigs only (T55): part -> parent / own
    head_width: float | None = None  # drawn rigs only (T80): the head with ears, hat, antennae


@dataclass(frozen=True)
class Rig:
    adapter: str
    draws: tuple[str, ...]
    viewbox: tuple[float, float]
    rights: dict[str, Any]
    heroes: dict[str, Hero]
    drawn: bool = False

    @property
    def parts(self) -> tuple[str, ...]:
        return PARTS_DRAWN if self.drawn else PARTS

    @property
    def yaml_path(self) -> Path:
        return RIG_DRAWN_YAML if self.drawn else RIG_YAML

    @property
    def json_path(self) -> Path:
        return RIG_DRAWN_JSON if self.drawn else RIG_JSON


def _point(where: str, value: Any, file: Path = RIG_YAML) -> tuple[float, float]:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(isinstance(v, int | float) and not isinstance(v, bool) for v in value)
    ):
        raise HeroError(f"{file}: {where} must be [x, y]")
    return (value[0], value[1])


def _legs(
    file: Path, where: str, raw: Any, legs: tuple[str, ...] = LEGS
) -> dict[str, dict[str, tuple[float, float]]]:
    """The hip and knee of each leg of a drawn hero; a missing point fails by name. A flyer has
    no legs, so none may be given."""
    if not legs:
        if raw is not None:
            raise HeroError(f"{file}: {where}: a flyer has no legs")
        return {}
    if not isinstance(raw, dict):
        raise HeroError(f"{file}: {where}: legs must give hip and knee for {', '.join(legs)}")
    out: dict[str, dict[str, tuple[float, float]]] = {}
    for leg in legs:
        joints = raw.get(leg)
        if not isinstance(joints, dict):
            raise HeroError(f"{file}: {where}: legs.{leg} is missing")
        out[leg] = {}
        for joint in JOINTS:
            if joint not in joints:
                raise HeroError(f"{file}: {where}: legs.{leg}.{joint} is missing")
            out[leg][joint] = _point(f"{where}: legs.{leg}.{joint}", joints[joint], file)
    return out


def _width(file: Path, where: str, raw: Any) -> float | None:
    """`head_width`: the head with what sticks out of it, for assembly's camera (assets/v1.3)."""
    if raw is None:
        return None
    if isinstance(raw, bool) or not isinstance(raw, int | float) or raw <= 0:
        raise HeroError(f"{file}: {where}: head_width must be a positive number")
    return raw


def _walk(
    file: Path, where: str, raw: Any, moves: list[str], fields: tuple[str, ...] = WALK_FIELDS
) -> dict[str, Any] | None:
    """The walk cycle of a drawn hero; a hero that walks must give 4 distinct phases."""
    if raw is None:
        if "walk" in moves:
            raise HeroError(f"{file}: {where}: moves has walk but there is no walk cycle")
        return None
    if "walk" not in moves:
        raise HeroError(f"{file}: {where}: a walk cycle is given but moves lacks walk")
    if not isinstance(raw, dict) or set(raw) - {"cycle", "phases"}:
        raise HeroError(f"{file}: {where}: walk is {{cycle, phases}}")
    cycle = raw.get("cycle")
    if isinstance(cycle, bool) or not isinstance(cycle, int) or cycle < WALK_PHASES:
        raise HeroError(f"{file}: {where}: walk.cycle must be a whole number of frames >= 4")
    phases = raw.get("phases")
    if not isinstance(phases, list) or len(phases) != WALK_PHASES:
        raise HeroError(f"{file}: {where}: walk.phases must have {WALK_PHASES} phases")
    rows: list[dict[str, float]] = []
    for i, phase in enumerate(phases):
        if not isinstance(phase, dict):
            raise HeroError(f"{file}: {where}: walk.phases[{i}] must be a mapping")
        for field in fields:
            value = phase.get(field)
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise HeroError(f"{file}: {where}: walk.phases[{i}].{field} must be a number")
        extra = sorted(set(phase) - set(fields))
        if extra:
            raise HeroError(f"{file}: {where}: walk.phases[{i}]: unknown fields {', '.join(extra)}")
        rows.append({field: phase[field] for field in fields})
    if len({tuple(r.values()) for r in rows}) != WALK_PHASES:
        raise HeroError(f"{file}: {where}: the 4 walk phases must differ from each other")
    return {"cycle": cycle, "phases": rows}


def _parts(file: Path, where: str, raw: Any, kind: str) -> tuple[str, ...]:
    """The part ids of a drawn hero, back to front: its own list or its kind's; every part the
    kind needs must be there."""
    if raw is None:
        return KIND_PARTS[kind]
    if not isinstance(raw, list) or not all(isinstance(p, str) for p in raw):
        raise HeroError(f"{file}: {where}: parts must be a list of part ids")
    if len(set(raw)) != len(raw):
        raise HeroError(f"{file}: {where}: parts lists a part twice")
    lacking = [p for p in KIND_NEEDS[kind] if p not in raw]
    if lacking:
        raise HeroError(f"{file}: {where}: parts lacks {', '.join(lacking)} (a {kind} needs them)")
    return tuple(raw)


def _pivots(
    file: Path, where: str, raw: Any, parts: tuple[str, ...]
) -> tuple[dict[str, tuple[float, float]] | None, dict[str, dict[str, str]] | None]:
    """`points: {part: {pivot: [x, y], parent: part, own: movement}}`: the point a part turns
    around (T51), the part it follows, like a trident its hand (T55), and the looped movement
    that turns it all the time, like a tail (T55). Each part gives at least one of the three;
    `own` needs the part's `pivot`."""
    if raw is None:
        return None, None
    if not isinstance(raw, dict):
        raise HeroError(f"{file}: {where}: points is a mapping of part to its pivot, parent, own")
    pivots: dict[str, tuple[float, float]] = {}
    links: dict[str, dict[str, str]] = {}
    for part, spec in raw.items():
        if part not in parts:
            raise HeroError(f"{file}: {where}: points names {part!r}, which is not a part")
        if not isinstance(spec, dict) or not spec or set(spec) - {"pivot", "parent", "own"}:
            raise HeroError(f"{file}: {where}: points.{part} is {{pivot, parent, own}}")
        if "pivot" in spec:
            pivots[part] = _point(f"{where}: points.{part}.pivot", spec["pivot"], file)
        link = {key: spec[key] for key in ("parent", "own") if key in spec}
        if "parent" in link and (link["parent"] not in parts or link["parent"] == part):
            raise HeroError(f"{file}: {where}: points.{part}.parent is not another part")
        if "own" in link and link["own"] not in OWN_MOVES:
            raise HeroError(
                f"{file}: {where}: points.{part}.own is not an own movement"
                f" (known: {', '.join(OWN_MOVES)})"
            )
        if "own" in link and "pivot" not in spec:
            raise HeroError(f"{file}: {where}: points.{part}.own needs points.{part}.pivot")
        if link:
            links[part] = link
    return pivots or None, links or None


def _views(
    file: Path, where: str, raw: Any, hero: dict[str, Any], draws: tuple[str, ...]
) -> dict[str, Hero] | None:
    """The side and back views of a drawn hero. A view is checked like the hero itself, with the
    one movement it has, `walk`; an unknown view or a missing walk fails by name."""
    if raw is None:
        return None
    if not isinstance(raw, dict) or not raw or set(raw) - set(VIEWS):
        raise HeroError(f"{file}: {where}: views is a mapping of {', '.join(VIEWS)}")
    out: dict[str, Hero] = {}
    for name, view in raw.items():
        here = f"{where}: view {name}"
        if not isinstance(view, dict):
            raise HeroError(f"{file}: {here} must be a mapping")
        extra = sorted(set(view) - VIEW_KEYS)
        if extra:
            raise HeroError(f"{file}: {here}: unknown fields {', '.join(extra)}")
        # a flyer's view exists to fly across (T80), any other hero's to walk
        move = "fly" if hero.get("kind") == "flyer" else "walk"
        if move == "walk" and "walk" not in view:
            raise HeroError(f"{file}: {here}: walk is missing (a view exists to walk)")
        if set(view.get("cycles") or {}) - set(OWN_MOVES):
            raise HeroError(f"{file}: {here}: cycles may give only own movements of its parts")
        inherited = {key: hero[key] for key in ("kind", "parts") if key in hero and key not in view}
        cycles = hero.get("cycles") or {}
        own = {k: v for k, v in cycles.items() if k in OWN_MOVES or (move == "fly" and k == move)}
        own |= view.get("cycles") or {}
        if own:  # a tail swishes and wings beat in every view
            inherited["cycles"] = own
        out[name] = _hero(
            f"{where.removeprefix('hero ')}-{name}",
            inherited
            | {k: v for k, v in view.items() if k != "cycles"}
            | {"moves": [move], "blink": hero.get("blink", 0), "holds": hero.get("holds", False)},
            draws,
            True,
        )
    return out


def _cycles(
    file: Path, where: str, raw: Any, moves: list[str], kind: str, holds: bool, knees: bool
) -> dict[str, dict[str, Any]]:
    """The movements after walk (T48): each listed in `moves` has a cycle, each cycle is listed."""
    raw = {} if raw is None else raw
    if not isinstance(raw, dict):
        raise HeroError(f"{file}: {where}: cycles is a mapping of movement name to cycle")
    moves = [m for m in moves if m not in OWN_MOVES]
    listed = [m for m in moves if m in MOVES]
    for name in listed:
        if name not in KIND_MOVES[kind]:
            raise HeroError(f"{file}: {where}: a {kind} cannot {name}")
        if name not in raw:
            raise HeroError(f"{file}: {where}: moves has {name} but there is no cycle for it")
    out: dict[str, dict[str, Any]] = {}
    for name, cyc in raw.items():
        at = f"{where}: cycles.{name}"
        if name not in MOVES and name not in OWN_MOVES:
            raise HeroError(
                f"{file}: {at}: not a movement (known: {', '.join((*MOVES, *OWN_MOVES))})"
            )
        if name not in listed and name not in OWN_MOVES:
            raise HeroError(f"{file}: {at}: a cycle is given but moves lacks {name}")
        if not isinstance(cyc, dict) or set(cyc) - {"cycle", "phases"}:
            raise HeroError(f"{file}: {at}: is {{cycle, phases}}")
        frames, phases = cyc.get("cycle"), cyc.get("phases")
        if not isinstance(phases, list) or len(phases) < 2:
            raise HeroError(f"{file}: {at}: phases must be a list of at least 2")
        if isinstance(frames, bool) or not isinstance(frames, int) or frames < len(phases):
            raise HeroError(f"{file}: {at}: cycle must be a whole number of frames >= the phases")
        allowed = set(CYCLE_FIELDS[kind]) - ({"arm-back"} if holds else set())
        if name in OWN_MOVES:
            allowed = set(OWN_PARTS)
        if not knees:
            allowed -= set(SHINS.values())
        fields = sorted(phases[0]) if isinstance(phases[0], dict) else []
        if not fields:
            raise HeroError(f"{file}: {at}: phases[0] must be a mapping with a field")
        rows: list[dict[str, float]] = []
        for i, phase in enumerate(phases):
            if not isinstance(phase, dict) or sorted(phase) != fields:
                raise HeroError(f"{file}: {at}: phases[{i}] must give the same fields as phases[0]")
            for field, value in phase.items():
                if field not in allowed:
                    why = " (it holds a prop)" if holds and field == "arm-back" else ""
                    why = (
                        " (the legs are not cut at the knee)"
                        if field in SHINS.values() and not knees
                        else why
                    )
                    raise HeroError(f"{file}: {at}: phases[{i}]: {field} cannot turn here{why}")
                if isinstance(value, bool) or not isinstance(value, int | float):
                    raise HeroError(f"{file}: {at}: phases[{i}].{field} must be a number")
            rows.append({f: phase[f] for f in fields})
        if len({tuple(r.values()) for r in rows}) < 2:
            raise HeroError(f"{file}: {at}: the phases must differ from each other")
        out[name] = {"cycle": frames, "phases": rows}
    return out


def _hero(key: str, raw: Any, draws: tuple[str, ...], drawn: bool = False) -> Hero:
    file = RIG_DRAWN_YAML if drawn else RIG_YAML
    where = f"hero {key}"
    if not isinstance(raw, dict):
        raise HeroError(f"{file}: {where} must be a mapping")
    extra = sorted(set(raw) - (HERO_KEYS_DRAWN if drawn else HERO_KEYS))
    if extra:
        raise HeroError(f"{file}: {where}: unknown fields {', '.join(extra)}")
    svg = raw.get("svg")
    if not isinstance(svg, str) or not svg:
        raise HeroError(f"{file}: {where}: svg is missing")
    blink = raw.get("blink", 0)
    if isinstance(blink, bool) or not isinstance(blink, int) or blink < 0:
        raise HeroError(f"{file}: {where}: blink must be a whole number of frames >= 0")
    holds = raw.get("holds", False)
    if not isinstance(holds, bool):
        raise HeroError(f"{file}: {where}: holds must be true or false")
    names = "moves" if drawn else "poses"
    poses = raw.get(names)
    if not isinstance(poses, list) or not poses or not all(isinstance(p, str) for p in poses):
        raise HeroError(f"{file}: {where}: {names} must be a list of pose names")
    undrawn = [p for p in poses if p not in draws]
    if undrawn:
        raise HeroError(
            f"{file}: {where}: the adapter does not draw {', '.join(undrawn)}"
            f" (draws: {', '.join(draws)})"
        )
    kind = raw.get("kind", "human") if drawn else "human"
    if kind not in KIND_PARTS:
        raise HeroError(f"{file}: {where}: kind must be one of {', '.join(KIND_PARTS)}")
    parts = _parts(file, where, raw.get("parts"), kind) if drawn else ()
    knees = raw.get("knees", False) if drawn else False
    if not isinstance(knees, bool) or (knees and kind != "human"):
        raise HeroError(f"{file}: {where}: knees must be true or false (a human only)")
    if knees:
        parts = tuple(q for p in parts for q in ((p, SHINS[p]) if p in SHINS else (p,)))
    if drawn:
        bare = [p for p in poses if p not in POSES_DRAWN and p not in CYCLES]
        if bare:
            raise HeroError(
                f"{file}: {where}: moves lists {', '.join(bare)} but the rig has no cycle for it"
            )
    # a quadruped has no arms, so no shoulders: the neck stands in for them
    neck_default = raw.get("neck") if kind == "quadruped" else None
    hero = Hero(
        id=key,
        svg=svg,
        neck=_point(f"{where}: neck", raw.get("neck"), file),
        front=_point(f"{where}: front", raw.get("front", neck_default), file),
        back=_point(f"{where}: back", raw.get("back", neck_default), file),
        blink=blink,
        holds=holds,
        poses=tuple(dict.fromkeys(poses)),
        legs=_legs(file, where, raw.get("legs"), KIND_LEGS[kind]) if drawn else None,
        head_width=_width(file, where, raw.get("head_width")),
        walk=_walk(file, where, raw.get("walk"), poses, KIND_WALK[kind]) if drawn else None,
        views=_views(file, where, raw.get("views"), raw, draws) if drawn else None,
        kind=kind,
        parts=parts,
        knees=knees,
    )
    if not drawn:
        return hero
    pivots, links = _pivots(file, where, raw.get("points"), parts)
    cycles = _cycles(file, where, raw.get("cycles"), poses, kind, holds, knees)
    used = {link["own"] for link in (links or {}).values() if "own" in link}
    for name in sorted(used - set(cycles)):
        raise HeroError(f"{file}: {where}: points name own {name!r} but cycles has no {name}")
    for name in sorted((set(cycles) & set(OWN_MOVES)) - used):
        raise HeroError(f"{file}: {where}: cycles.{name} is no part's own movement")
    for part, link in (links or {}).items():
        if "own" in link and not any(part in ph for ph in cycles[link["own"]]["phases"]):
            raise HeroError(f"{file}: {where}: cycles.{link['own']} does not turn {part!r}")
    return replace(hero, points=pivots, links=links, cycles=cycles)


def load(root: Path, drawn: bool = False, guests: bool = True) -> Rig:
    """The rig of every hero, checked; HeroError names what is wrong. `drawn` reads
    `characters/rig.drawn.yaml` (ADR 009) instead of `characters/rig.yaml`; the guests of the
    jar (T81) join it on their villager's rig with their own art, unless `guests` is off (the
    own render's json is written without them)."""
    file = RIG_DRAWN_YAML if drawn else RIG_YAML
    path = root / file
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise HeroError(f"{file}: {e}") from e
    if not isinstance(data, dict):
        raise HeroError(f"{file}: expected a mapping at the top level")
    draws = data.get("draws")
    if not isinstance(draws, list) or not draws or not all(isinstance(p, str) for p in draws):
        raise HeroError(f"{file}: draws must list the poses the adapter draws")
    viewbox = _point("viewbox", data.get("viewbox"), file)
    if viewbox[0] <= 0 or viewbox[1] <= 0:
        raise HeroError(f"{file}: viewbox must be positive")
    rights = data.get("rights") or {}
    missing = [key for key in RIGHTS if key not in rights]
    if missing:
        raise HeroError(f"{file}: rights miss {', '.join(missing)}")
    if rights["commercial"] is not True:
        raise HeroError(f"{file}: rights.commercial must be true (assembly refuses false)")
    heroes = data.get("heroes")
    if not isinstance(heroes, dict) or not heroes:
        raise HeroError(f"{file}: heroes is missing")
    chosen = tuple(draws)
    built = {key: _hero(key, raw, chosen, drawn) for key, raw in heroes.items()}
    if drawn and guests:
        built |= {key: _hero(key, raw, chosen, drawn) for key, raw in _guest_raws(root, heroes)}
    return Rig(
        adapter=str(data.get("adapter") or ""),
        draws=chosen,
        viewbox=viewbox,
        rights={key: rights[key] for key in RIGHTS},
        heroes=built,
        drawn=drawn,
    )


def _guest_raws(root: Path, heroes: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Each guest of the jar (T81) as a rig entry: its villager's, with the guest's art."""
    from hivewood import guests as guests_mod

    try:
        jar = guests_mod.load(root)
    except guests_mod.GuestError as e:
        raise HeroError(str(e)) from e
    out = []
    for key, guest in jar.items():
        if key in heroes:
            raise HeroError(f"{guests_mod.JAR}: guest {key} is a hero of {RIG_DRAWN_YAML}")
        raw = copy.deepcopy(heroes[guest.base])
        raw["svg"] = guest.svg()
        for name, view in (raw.get("views") or {}).items():
            view["svg"] = guest.svg(name)
        out.append((key, raw))
    return out


def _json_entry(hero: Hero) -> dict[str, Any]:
    """The numbers of one hero (and its views) for the Remotion rig."""
    entry: dict[str, Any] = {
        "neck": list(hero.neck),
        "front": list(hero.front),
        "back": list(hero.back),
        "blink": hero.blink,
    }
    if hero.holds:
        entry["holds"] = True
    if hero.legs is not None:
        entry["legs"] = {
            leg: {joint: list(point) for joint, point in joints.items()}
            for leg, joints in hero.legs.items()
        }
    if hero.walk is not None:
        entry["walk"] = hero.walk
    if hero.cycles:
        entry["cycles"] = hero.cycles
    if hero.knees:
        entry["knees"] = True
    if hero.head_width is not None:
        entry["head_width"] = hero.head_width
    if hero.kind != "human":
        entry["kind"] = hero.kind
    if hero.points:
        entry["points"] = {part: list(point) for part, point in hero.points.items()}
    if hero.links:
        entry["links"] = hero.links
    if hero.views:
        entry["views"] = {name: _json_entry(view) for name, view in hero.views.items()}
    return entry


def rig_json(rig: Rig) -> str:
    """What `animation/src/heroes/rig.json` holds: the numbers the Remotion rig needs, one
    hero per line."""
    rows = [
        f"    {json.dumps(hero.id)}: {json.dumps(_json_entry(hero))}"
        for hero in rig.heroes.values()
    ]
    flag = " --style drawn" if rig.drawn else ""
    note = json.dumps(
        f"written from {rig.yaml_path} by `hivewood heroes{flag} --write`; do not edit"
    )
    return (
        "{\n"
        f'  "_": {note},\n'
        f'  "viewbox": {json.dumps(list(rig.viewbox))},\n'
        '  "heroes": {\n' + ",\n".join(rows) + "\n  }\n}\n"
    )


def write(root: Path, drawn: bool = False) -> Path:
    rig = load(root, drawn, guests=False)  # the own render draws no guest (T81)
    out = root / rig.json_path
    out.write_text(rig_json(rig), encoding="utf-8")
    return out


def svg_problems(root: Path, hero: Hero, parts: tuple[str, ...] = PARTS) -> list[str]:
    path = root / hero.svg
    if not path.is_file():
        return [f"hero {hero.id}: {hero.svg} not found"]
    ids = set(SVG_ID.findall(path.read_text(encoding="utf-8")))
    missing = [part for part in parts if part not in ids]
    return [f"hero {hero.id}: {hero.svg} lacks part ids {', '.join(missing)}"] if missing else []


def problems(root: Path, cast: set[str] | None = None, drawn: bool = False) -> list[str]:
    """Every reason the heroes are not ready for assembly; empty when they are. `drawn` checks
    the drawn rig; its heroes are a part of the cast while the art is made, so only an unknown
    hero is named."""
    try:
        rig = load(root, drawn)
    except HeroError as e:
        return [str(e)]
    found: list[str] = []
    for hero in rig.heroes.values():
        wanted = (*hero.parts, *INSIDE_HEAD) if drawn else rig.parts
        found += svg_problems(root, hero, wanted)
        for name, view in (hero.views or {}).items():
            # a view needs the body parts; the face is only in the views that show it
            found += [f"view {name}: {p}" for p in svg_problems(root, view, view.parts)]
    if cast is not None:
        file = rig.yaml_path
        if not drawn:
            # the heroes from the beekeeper factory (T80) are drawn only: no classic art
            try:
                drawn_only = set(load(root, True).heroes) - set(rig.heroes)
            except HeroError:
                drawn_only = set()
            found += [
                f"hero {key}: in the cast but not in {file}"
                for key in cast - set(rig.heroes) - drawn_only
            ]
        found += [f"hero {key}: in {file} but not in the cast" for key in set(rig.heroes) - cast]
    js = root / rig.json_path
    own = load(root, drawn, guests=False)
    if not js.is_file() or js.read_text(encoding="utf-8") != rig_json(own):
        flag = " --style drawn" if drawn else ""
        found.append(
            f"{rig.json_path}: differs from {rig.yaml_path}, run `hivewood heroes{flag} --write`"
        )
    return found


def _drawn_rig(rig: Rig, hero: Hero) -> dict[str, Any]:
    """The assets/v1.5 `rig` of one drawn art (a hero or one of its views)."""
    assert hero.legs is not None
    spec: dict[str, Any] = {
        "viewbox": list(rig.viewbox),
        "neck": list(hero.neck),
        "front": list(hero.front),
        "back": list(hero.back),
        "blink": hero.blink,
        "points": {
            leg: {"pivot": list(joints["hip"]), "knee": list(joints["knee"])}
            for leg, joints in hero.legs.items()
        }
        | {
            part: ({"pivot": list(hero.points[part])} if part in (hero.points or {}) else {})
            | (hero.links or {}).get(part, {})
            for part in dict.fromkeys([*(hero.points or {}), *(hero.links or {})])
        }
        | {
            SHINS[leg]: {"pivot": list(joints["knee"]), "parent": leg}
            for leg, joints in hero.legs.items()
            if hero.knees and leg in SHINS
        },
    }
    if hero.holds:
        spec["holds"] = True
    if hero.head_width is not None:
        spec["head_width"] = hero.head_width
    return spec


def drawn_spec(rig: Rig, hero: Hero) -> dict[str, Any]:
    """A drawn hero's `rig`, `parts`, `moves` and `poses` for assets/v1.5, all read from the rig
    file: a leg turns around its hip (`pivot`), the knee is kept (T51). With views (T53) the hero
    says `facing: front` and lists `views` (`svg` is the copy under `heroes/`, see `entries`)."""
    parts = list(hero.parts)
    moves = {"walk": hero.walk} if hero.walk is not None else {}
    moves |= hero.cycles or {}
    spec: dict[str, Any] = {
        "rig": _drawn_rig(rig, hero),
        "parts": parts,
        "moves": moves,
        "poses": [p for p in hero.poses if p not in moves],
    }
    if hero.views:
        spec["facing"] = "front"
        spec["views"] = {
            name: {
                "svg": f"heroes/{hero.id}-{name}.svg",
                "rig": _drawn_rig(rig, view),
                "parts": list(view.parts),
                "moves": ({"walk": view.walk} if view.walk else {}) | (view.cycles or {}),
            }
            for name, view in hero.views.items()
        }
    return spec


def entries(
    root: Path, base: Path, ids: list[str] | None = None, drawn: bool = False
) -> list[dict[str, Any]]:
    """The `heroes` of an assets/v1 file kept in `base`. Assembly takes only files inside the
    yaml's folder, so each SVG is copied to `base/heroes/<id>.svg`. `drawn` reads the drawn rig
    and writes assets/v1.5 heroes (parts, points, moves)."""
    rig = load(root, drawn)
    chosen = rig.heroes if ids is None else {key: rig.heroes[key] for key in ids}
    (base / "heroes").mkdir(parents=True, exist_ok=True)
    out = []
    for hero in chosen.values():
        spec: dict[str, Any] = {
            "viewbox": list(rig.viewbox),
            "neck": list(hero.neck),
            "front": list(hero.front),
            "back": list(hero.back),
            "blink": hero.blink,
        }
        if hero.holds:
            spec["holds"] = True
        shutil.copyfile(root / hero.svg, base / "heroes" / f"{hero.id}.svg")
        for name, view in (hero.views or {}).items():
            shutil.copyfile(root / view.svg, base / "heroes" / f"{hero.id}-{name}.svg")
        if drawn:
            out.append(
                {"id": hero.id, "svg": f"heroes/{hero.id}.svg"} | drawn_spec(rig, hero) | rig.rights
            )
            continue
        out.append(
            {"id": hero.id, "svg": f"heroes/{hero.id}.svg", "rig": spec, "poses": list(hero.poses)}
            | rig.rights
        )
    return out


def check_plan(ids: list[str], aspect: str = "9:16") -> dict[str, Any]:
    """A shotplan/v1 with one wide shot per hero and no lines: lets `assembly check` look at
    the heroes alone."""
    shots = [
        {
            "id": f"s{n}",
            "beat_id": "b1",
            "start_s": n - 1,
            "length_s": 1,
            "size": "wide",
            "angle": "eye",
            "move": "static",
            "frame": [{"who": key, "where": "center"}],
            "action": f"{key} stands.",
            "transition": "cut",
        }
        for n, key in enumerate(ids, start=1)
    ]
    return {
        "contract": "shotplan/v1",
        "id": "plan-heroes-check",
        "script_id": "heroes-check",
        "style": "lively-comedy",
        "made_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "length_s": len(ids),
        "format": {"aspect": aspect},
        "shots": shots,
    }


def drawn_check_plan(rig: Rig) -> dict[str, Any]:
    """A shotplan/v1 with one shot per movement of each hero (every cycle, walk included), so
    `assembly check` looks at every movement the rig lists (T48)."""
    pairs = [
        (key, move) for key, hero in rig.heroes.items() for move in hero.poses if move in CYCLES
    ]
    plan = check_plan([key for key, _ in pairs])
    for shot, (key, move) in zip(plan["shots"], pairs, strict=True):
        shot["moves"] = [{"who": key, "move": move}]
    return plan


def check_with_assembly(root: Path, found: Assembly, drawn: bool = False) -> list[str]:
    """`assembly check` on every hero; returns the problems it names (empty: none). `drawn` asks
    for every movement of the drawn rig too (assets/v1.5, T48)."""
    from hivewood.assembly import AssemblyError

    rig = load(root, drawn)
    folder = root / CHECK_DIR
    folder.mkdir(parents=True, exist_ok=True)
    caps = found.capabilities()
    lost = [p for p in rig.draws if p not in caps.poses and not (drawn and p in CYCLES)]
    if lost or caps.adapter != rig.adapter:
        return [
            f"{rig.yaml_path}: adapter {rig.adapter} draws {', '.join(rig.draws)}; assembly has"
            f" {caps.adapter} drawing {', '.join(caps.poses)}"
        ]
    plan_doc = drawn_check_plan(rig) if drawn else check_plan(list(rig.heroes))
    assets: dict[str, Any] = {
        "contract": "assets/v1.5" if drawn else "assets/v1.2",
        "project": "hivewood",
        "profiles": {
            "9:16": {"aspect": "9:16", "width": 1080, "height": 1920, "fps": 30, "captions": "line"}
        },
        "heroes": entries(root, folder, drawn=drawn),
    }
    if drawn:
        assets["acts"] = [
            {"hero": shot["moves"][0]["who"], "move": shot["moves"][0]["move"], "shot": shot["id"]}
            for shot in plan_doc["shots"]
        ]
    (folder / "assets.yaml").write_text(
        yaml.safe_dump(assets, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    plan = folder / "plan.json"
    plan.write_text(json.dumps(plan_doc, indent=2), encoding="utf-8")
    try:
        found.run("check", str(plan.resolve()), str((folder / "assets.yaml").resolve()))
    except AssemblyError as e:
        return [str(e)]
    return []
