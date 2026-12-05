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
RIGHTS = ("source", "licence", "commercial", "ai_generated")
HERO_KEYS = {"svg", "neck", "front", "back", "blink", "holds", "poses"}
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


@dataclass(frozen=True)
class Rig:
    adapter: str
    draws: tuple[str, ...]
    viewbox: tuple[float, float]
    rights: dict[str, Any]
    heroes: dict[str, Hero]


def _point(where: str, value: Any) -> tuple[float, float]:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(isinstance(v, int | float) and not isinstance(v, bool) for v in value)
    ):
        raise HeroError(f"{RIG_YAML}: {where} must be [x, y]")
    return (value[0], value[1])


def _hero(key: str, raw: Any, draws: tuple[str, ...]) -> Hero:
    where = f"hero {key}"
    if not isinstance(raw, dict):
        raise HeroError(f"{RIG_YAML}: {where} must be a mapping")
    extra = sorted(set(raw) - HERO_KEYS)
    if extra:
        raise HeroError(f"{RIG_YAML}: {where}: unknown fields {', '.join(extra)}")
    svg = raw.get("svg")
    if not isinstance(svg, str) or not svg:
        raise HeroError(f"{RIG_YAML}: {where}: svg is missing")
    blink = raw.get("blink", 0)
    if isinstance(blink, bool) or not isinstance(blink, int) or blink < 0:
        raise HeroError(f"{RIG_YAML}: {where}: blink must be a whole number of frames >= 0")
    holds = raw.get("holds", False)
    if not isinstance(holds, bool):
        raise HeroError(f"{RIG_YAML}: {where}: holds must be true or false")
    poses = raw.get("poses")
    if not isinstance(poses, list) or not poses or not all(isinstance(p, str) for p in poses):
        raise HeroError(f"{RIG_YAML}: {where}: poses must be a list of pose names")
    undrawn = [p for p in poses if p not in draws]
    if undrawn:
        raise HeroError(
            f"{RIG_YAML}: {where}: the adapter does not draw {', '.join(undrawn)}"
            f" (draws: {', '.join(draws)})"
        )
    return Hero(
        id=key,
        svg=svg,
        neck=_point(f"{where}: neck", raw.get("neck")),
        front=_point(f"{where}: front", raw.get("front")),
        back=_point(f"{where}: back", raw.get("back")),
        blink=blink,
        holds=holds,
        poses=tuple(dict.fromkeys(poses)),
    )


def load(root: Path) -> Rig:
    """The rig of every hero, checked; HeroError names what is wrong."""
    path = root / RIG_YAML
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise HeroError(f"{RIG_YAML}: {e}") from e
    if not isinstance(data, dict):
        raise HeroError(f"{RIG_YAML}: expected a mapping at the top level")
    draws = data.get("draws")
    if not isinstance(draws, list) or not draws or not all(isinstance(p, str) for p in draws):
        raise HeroError(f"{RIG_YAML}: draws must list the poses the adapter draws")
    viewbox = _point("viewbox", data.get("viewbox"))
    if viewbox[0] <= 0 or viewbox[1] <= 0:
        raise HeroError(f"{RIG_YAML}: viewbox must be positive")
    rights = data.get("rights") or {}
    missing = [key for key in RIGHTS if key not in rights]
    if missing:
        raise HeroError(f"{RIG_YAML}: rights miss {', '.join(missing)}")
    if rights["commercial"] is not True:
        raise HeroError(f"{RIG_YAML}: rights.commercial must be true (assembly refuses false)")
    heroes = data.get("heroes")
    if not isinstance(heroes, dict) or not heroes:
        raise HeroError(f"{RIG_YAML}: heroes is missing")
    drawn = tuple(draws)
    return Rig(
        adapter=str(data.get("adapter") or ""),
        draws=drawn,
        viewbox=viewbox,
        rights={key: rights[key] for key in RIGHTS},
        heroes={key: _hero(key, raw, drawn) for key, raw in heroes.items()},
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
        rows.append(f"    {json.dumps(hero.id)}: {json.dumps(entry)}")
    note = json.dumps(f"written from {RIG_YAML} by `hivewood heroes --write`; do not edit")
    return (
        "{\n"
        f'  "_": {note},\n'
        f'  "viewbox": {json.dumps(list(rig.viewbox))},\n'
        '  "heroes": {\n' + ",\n".join(rows) + "\n  }\n}\n"
    )


def write(root: Path) -> Path:
    out = root / RIG_JSON
    out.write_text(rig_json(load(root)), encoding="utf-8")
    return out


def svg_problems(root: Path, hero: Hero) -> list[str]:
    path = root / hero.svg
    if not path.is_file():
        return [f"hero {hero.id}: {hero.svg} not found"]
    ids = set(SVG_ID.findall(path.read_text(encoding="utf-8")))
    missing = [part for part in PARTS if part not in ids]
    return [f"hero {hero.id}: {hero.svg} lacks part ids {', '.join(missing)}"] if missing else []


def problems(root: Path, cast: set[str] | None = None) -> list[str]:
    """Every reason the heroes are not ready for assembly; empty when they are."""
    try:
        rig = load(root)
    except HeroError as e:
        return [str(e)]
    found: list[str] = []
    for hero in rig.heroes.values():
        found += svg_problems(root, hero)
    if cast is not None:
        found += [
            f"hero {key}: in the cast but not in {RIG_YAML}" for key in cast - set(rig.heroes)
        ]
        found += [
            f"hero {key}: in {RIG_YAML} but not in the cast" for key in set(rig.heroes) - cast
        ]
    js = root / RIG_JSON
    if not js.is_file() or js.read_text(encoding="utf-8") != rig_json(rig):
        found.append(f"{RIG_JSON}: differs from {RIG_YAML}, run `hivewood heroes --write`")
    return found


def entries(root: Path, base: Path, ids: list[str] | None = None) -> list[dict[str, Any]]:
    """The `heroes` of an assets/v1 file kept in `base`. Assembly takes only files inside the
    yaml's folder, so each SVG is copied to `base/heroes/<id>.svg`."""
    rig = load(root)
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
