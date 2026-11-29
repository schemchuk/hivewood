"""Episode format and validator (ADR 001, task T02).

An episode lives in `episodes/NNN-slug/episode.yaml`. Heroes and poses come from
`characters/cast.yaml`, scenes from `scenes/scenes.yaml`. `validate` returns every problem
found, each as one readable message; an empty list means the episode is valid.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

CAST_PATH = Path("characters/cast.yaml")
SCENES_PATH = Path("scenes/scenes.yaml")
SOUNDS_PATH = Path("sounds/sounds.yaml")
EPISODE_FILE = "episode.yaml"

ID_RE = re.compile(r"^\d{3}-[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED_TEXT = ("title", "source", "hook", "loop", "post")
# flavour: the source of a flavoured line, "his" or "folk:<id>" (checked in writers.py)
LINE_KEYS = {"who", "ua", "action", "shot", "onscreen", "sfx", "pause", "flavour"}


@dataclass(frozen=True)
class World:
    """What exists: heroes, their poses, the scenes and the sound effects."""

    heroes: frozenset[str]
    poses: frozenset[str]
    scenes: frozenset[str]
    sounds: frozenset[str] = frozenset()

    @classmethod
    def load(cls, root: Path) -> World:
        cast = _read_yaml(root / CAST_PATH)
        scenes = _read_yaml(root / SCENES_PATH)
        sounds_path = root / SOUNDS_PATH
        sounds = _read_yaml(sounds_path) if sounds_path.exists() else {}
        return cls(
            heroes=frozenset((cast.get("heroes") or {}).keys()),
            poses=frozenset(cast.get("poses") or ()),
            scenes=frozenset((scenes.get("scenes") or {}).keys()),
            sounds=frozenset((sounds.get("sounds") or {}).keys()),
        )


def _read_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at the top level")
    return data


def episode_file(path: Path) -> Path:
    """Accept an episode folder or its episode.yaml."""
    return path / EPISODE_FILE if path.is_dir() else path


def _blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def validate(episode: Any, world: World) -> list[str]:
    """Return every rule the episode breaks; empty when it is valid."""
    if not isinstance(episode, dict):
        return ["episode: expected a mapping of fields"]
    errors: list[str] = []

    ep_id = episode.get("id")
    if _blank(ep_id):
        errors.append("id: missing")
    elif not isinstance(ep_id, str) or not ID_RE.match(ep_id):
        errors.append(f"id: {ep_id!r} must look like 001-short-slug")

    for key in REQUIRED_TEXT:
        if _blank(episode.get(key)):
            errors.append(f"{key}: missing or empty")

    if not isinstance(episode.get("date"), dt.date):
        errors.append("date: missing or not a date (YYYY-MM-DD)")

    if not isinstance(episode.get("political"), bool):
        errors.append("political: must be true or false")

    scene = episode.get("scene")
    if _blank(scene):
        errors.append("scene: missing")
    elif not isinstance(scene, str) or scene not in world.scenes:
        errors.append(f"scene: unknown scene {scene!r} (known: {_known(world.scenes)})")

    lines = episode.get("lines")
    if not isinstance(lines, list) or not lines:
        errors.append("lines: the episode has no lines")
        return errors
    for n, line in enumerate(lines, start=1):
        errors.extend(_validate_line(n, line, world))
    return errors


def _validate_line(n: int, line: Any, world: World) -> list[str]:
    where = f"line {n}"
    if not isinstance(line, dict):
        return [f"{where}: expected a mapping with who and ua"]
    errors: list[str] = []
    extra = sorted(set(line) - LINE_KEYS)
    if extra:
        errors.append(f"{where}: unknown fields {', '.join(extra)}")

    who = line.get("who")
    if _blank(who):
        errors.append(f"{where}: who is missing")
    elif not isinstance(who, str) or who not in world.heroes:
        errors.append(f"{where}: unknown hero {who!r} (known: {_known(world.heroes)})")

    if _blank(line.get("ua")):
        errors.append(f"{where}: empty line, ua has no text")

    action = line.get("action")
    if action is not None and (not isinstance(action, str) or action not in world.poses):
        errors.append(f"{where}: unknown pose {action!r} (known: {_known(world.poses)})")

    sfx = line.get("sfx")
    if sfx is not None and (not isinstance(sfx, str) or sfx not in world.sounds):
        errors.append(f"{where}: unknown sfx {sfx!r} (known: {_known(world.sounds)})")

    pause = line.get("pause")
    if pause is not None and (
        isinstance(pause, bool) or not isinstance(pause, int | float) or pause < 0
    ):
        errors.append(f"{where}: pause must be a number of seconds >= 0")
    return errors


def _known(items: frozenset[str]) -> str:
    return ", ".join(sorted(items))


def validate_path(path: Path, root: Path) -> list[str]:
    """Load an episode from disk and validate it against the world under `root`."""
    file = episode_file(path)
    if not file.is_file():
        return [f"{file}: no such file"]
    try:
        episode = yaml.safe_load(file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"{file}: not valid YAML ({exc})"]
    return validate(episode, World.load(root))
