"""Heroes for assembly (task T34, assembly consumers part 3).

`characters/rig.yaml` is the one source of each hero's rig (viewBox, neck and shoulder
points, blink offset, `holds`) and of the poses it may take, out of those the adapter draws
(`draws`, remotion-2d's list). Hivewood's own render reads the same numbers from
`animation/src/heroes/rig.json`, written from the yaml by `hivewood heroes --write`; `problems`
names it when the two part, a pose the adapter does not draw, and an SVG that lacks a part id.
`entries` gives the `heroes` of an assets/v1 file; `check_with_assembly` asks assembly itself.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import shutil
from dataclasses import dataclass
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
HERO_KEYS_DRAWN = (HERO_KEYS - {"poses"}) | {"moves", "legs", "walk"}
# The walk cycle (T41): four phases, each a turn per limb in degrees, a lift and a sway.
WALK_PHASES = 4
WALK_FIELDS = ("leg-front", "leg-back", "arm-front", "arm-back", "lift", "sway")
# What a drawn hero's `moves` may list: the five still poses, and the movements that have a
# cycle in the rig file (T51: a movement without one fails by name).
POSES_DRAWN = ("idle", "talking", "point", "shrug", "laugh")
CYCLES = ("walk",)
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


def _legs(file: Path, where: str, raw: Any) -> dict[str, dict[str, tuple[float, float]]]:
    """The hip and knee of each leg of a drawn hero; a missing point fails by name."""
    if not isinstance(raw, dict):
        raise HeroError(f"{file}: {where}: legs must give hip and knee for {', '.join(LEGS)}")
    out: dict[str, dict[str, tuple[float, float]]] = {}
    for leg in LEGS:
        joints = raw.get(leg)
        if not isinstance(joints, dict):
            raise HeroError(f"{file}: {where}: legs.{leg} is missing")
        out[leg] = {}
        for joint in JOINTS:
            if joint not in joints:
                raise HeroError(f"{file}: {where}: legs.{leg}.{joint} is missing")
            out[leg][joint] = _point(f"{where}: legs.{leg}.{joint}", joints[joint], file)
    return out


def _walk(file: Path, where: str, raw: Any, moves: list[str]) -> dict[str, Any] | None:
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
        for field in WALK_FIELDS:
            value = phase.get(field)
            if isinstance(value, bool) or not isinstance(value, int | float):
                raise HeroError(f"{file}: {where}: walk.phases[{i}].{field} must be a number")
        extra = sorted(set(phase) - set(WALK_FIELDS))
        if extra:
            raise HeroError(f"{file}: {where}: walk.phases[{i}]: unknown fields {', '.join(extra)}")
        rows.append({field: phase[field] for field in WALK_FIELDS})
    if len({tuple(r.values()) for r in rows}) != WALK_PHASES:
        raise HeroError(f"{file}: {where}: the 4 walk phases must differ from each other")
    return {"cycle": cycle, "phases": rows}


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
    if drawn:
        bare = [p for p in poses if p not in POSES_DRAWN and p not in CYCLES]
        if bare:
            raise HeroError(
                f"{file}: {where}: moves lists {', '.join(bare)} but the rig has no cycle for it"
            )
    return Hero(
        id=key,
        svg=svg,
        neck=_point(f"{where}: neck", raw.get("neck"), file),
        front=_point(f"{where}: front", raw.get("front"), file),
        back=_point(f"{where}: back", raw.get("back"), file),
        blink=blink,
        holds=holds,
        poses=tuple(dict.fromkeys(poses)),
        legs=_legs(file, where, raw.get("legs")) if drawn else None,
        walk=_walk(file, where, raw.get("walk"), poses) if drawn else None,
    )


def load(root: Path, drawn: bool = False) -> Rig:
    """The rig of every hero, checked; HeroError names what is wrong. `drawn` reads
    `characters/rig.drawn.yaml` (ADR 009) instead of `characters/rig.yaml`."""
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
    return Rig(
        adapter=str(data.get("adapter") or ""),
        draws=chosen,
        viewbox=viewbox,
        rights={key: rights[key] for key in RIGHTS},
        heroes={key: _hero(key, raw, chosen, drawn) for key, raw in heroes.items()},
        drawn=drawn,
    )


def rig_json(rig: Rig) -> str:
    """What `animation/src/heroes/rig.json` holds: the numbers the Remotion rig needs, one
    hero per line."""
    rows = []
    for hero in rig.heroes.values():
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
        rows.append(f"    {json.dumps(hero.id)}: {json.dumps(entry)}")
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
    rig = load(root, drawn)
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
        found += svg_problems(root, hero, rig.parts)
    if cast is not None:
        file = rig.yaml_path
        if not drawn:
            found += [
                f"hero {key}: in the cast but not in {file}" for key in cast - set(rig.heroes)
            ]
        found += [f"hero {key}: in {file} but not in the cast" for key in set(rig.heroes) - cast]
    js = root / rig.json_path
    if not js.is_file() or js.read_text(encoding="utf-8") != rig_json(rig):
        flag = " --style drawn" if drawn else ""
        found.append(
            f"{rig.json_path}: differs from {rig.yaml_path}, run `hivewood heroes{flag} --write`"
        )
    return found


def drawn_spec(rig: Rig, hero: Hero) -> dict[str, Any]:
    """A drawn hero's `rig`, `parts`, `moves` and `poses` for assets/v1.5, all read from the rig
    file: a leg turns around its hip (`pivot`), the knee is kept (T51)."""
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
        },
    }
    if hero.holds:
        spec["holds"] = True
    moves = {"walk": hero.walk} if hero.walk is not None else {}
    return {
        "rig": spec,
        "parts": [p for p in rig.parts if p not in INSIDE_HEAD],
        "moves": moves,
        "poses": [p for p in hero.poses if p not in moves],
    }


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


def check_with_assembly(root: Path, found: Assembly) -> list[str]:
    """`assembly check` on every hero; returns the problems it names (empty: none)."""
    from hivewood.assembly import AssemblyError

    rig = load(root)
    folder = root / CHECK_DIR
    folder.mkdir(parents=True, exist_ok=True)
    caps = found.capabilities()
    lost = [p for p in rig.draws if p not in caps.poses]
    if lost or caps.adapter != rig.adapter:
        return [
            f"{RIG_YAML}: adapter {rig.adapter} draws {', '.join(rig.draws)}; assembly has"
            f" {caps.adapter} drawing {', '.join(caps.poses)}"
        ]
    assets = {
        "contract": "assets/v1.2",
        "project": "hivewood",
        "profiles": {
            "9:16": {"aspect": "9:16", "width": 1080, "height": 1920, "fps": 30, "captions": "line"}
        },
        "heroes": entries(root, folder),
    }
    (folder / "assets.yaml").write_text(
        yaml.safe_dump(assets, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    plan = folder / "plan.json"
    plan.write_text(json.dumps(check_plan(list(rig.heroes)), indent=2), encoding="utf-8")
    try:
        found.run("check", str(plan.resolve()), str((folder / "assets.yaml").resolve()))
    except AssemblyError as e:
        return [str(e)]
    return []
