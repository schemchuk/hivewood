"""Episode format and validator (ADR 001, task T02).

An episode lives in `episodes/NNN-slug/episode.yaml`. Heroes and poses come from
`characters/cast.yaml`, the poses each hero may take from `characters/rig.yaml` (T34),
scenes from `scenes/scenes.yaml`. `validate` returns every problem found, each as one
readable message; an empty list means the episode is valid.
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml

from hivewood import guests as guests_mod
from hivewood import new_place, short

CAST_PATH = Path("characters/cast.yaml")
SCENES_PATH = Path("scenes/scenes.yaml")
EPISODE_FILE = "episode.yaml"

ID_RE = re.compile(r"^\d{3}-[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED_TEXT = ("title", "source", "hook", "loop", "post")
# flavour: the source of a flavoured line, "his" or "folk:<id>" (checked in writers.py)
SFX_MAX = 60  # a line's sound, in English words (T76)
LINE_KEYS = {"who", "ua", "action", "shot", "onscreen", "sfx", "pause", "flavour", "enter", "exit"}
# The off-screen narrator (T78, spec F32): a role of `cast.yaml`, heard and captioned, never drawn.
NARRATOR = "narrator"
NARRATOR_NOT = ("action", "enter", "exit", "flavour")  # nobody on screen says it


@dataclass(frozen=True)
class World:
    """What exists: heroes, their poses, the scenes and the sound effects."""

    heroes: frozenset[str]
    poses: frozenset[str]
    scenes: frozenset[str]
    # hero -> the poses its rig may take (what the adapter draws); empty: no rig.yaml
    hero_poses: Mapping[str, frozenset[str]] = field(default_factory=dict)
    narrator: bool = False  # `cast.yaml` has the narrator's role (T78)
    guests: frozenset[str] = frozenset()  # the jar's guests (T81), among `heroes` too
    drawn: bool = False  # the drawn style's scenes: a new place may be drawn (T85)
    new_places: Mapping[str, Any] = field(default_factory=dict)  # those drawn so far (T85)

    @classmethod
    def load(cls, root: Path) -> World:
        from hivewood import scenes as scenes_mod
        from hivewood import style as style_mod

        cast = _read_yaml(root / CAST_PATH)
        try:
            drawn = style_mod.load(root).scenes == "drawn"
            scene_names = scenes_mod.scene_names(root, drawn)
        except (style_mod.StyleError, scenes_mod.SceneError) as e:
            raise ValueError(str(e)) from e
        hero_poses = rig_poses(root)
        try:
            jar = frozenset(guests_mod.load(root))
        except guests_mod.GuestError as e:
            raise ValueError(str(e)) from e
        return cls(
            heroes=frozenset((cast.get("heroes") or {}).keys()) | jar,
            guests=jar,
            poses=frozenset(cast.get("poses") or ()),
            scenes=frozenset(scene_names),
            hero_poses=hero_poses,
            narrator=NARRATOR in (cast.get("roles") or {}),
            drawn=drawn,
            new_places=new_place.drawn_block(root) if drawn else {},
        )


def rig_poses(root: Path) -> dict[str, frozenset[str]]:
    """Hero -> the poses its rig may take, from the rig the release draws with (T64): the drawn
    rig when `style.yaml` says `heroes: drawn`, else `rig.yaml`. Empty when there is no rig.
    A drawn hero may lack a cast pose (Гнідко has no shoulders to shrug), so a line's `action`
    is checked against this, not the cast's list alone."""
    from hivewood import heroes
    from hivewood import style as style_mod

    try:
        drawn = style_mod.load(root).heroes == "drawn"
    except style_mod.StyleError as e:
        raise ValueError(str(e)) from e
    if not (root / (heroes.RIG_DRAWN_YAML if drawn else heroes.RIG_YAML)).exists():
        return {}
    try:
        rig = heroes.load(root, drawn)
    except heroes.HeroError as e:
        raise ValueError(str(e)) from e
    return {key: frozenset(hero.poses) for key, hero in rig.heroes.items()}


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

    tempo = episode.get("tempo")  # T90: how much faster or slower the reel is voiced
    if tempo is not None and (
        isinstance(tempo, bool) or not isinstance(tempo, int | float) or not 0.8 <= tempo <= 1.25
    ):
        errors.append("tempo: must be a number in 0.8-1.25")

    scene = episode.get("scene")
    if _blank(scene):
        errors.append("scene: missing")
    elif not isinstance(scene, str) or (
        scene not in world.scenes and not new_place.scene_ok(episode, world.scenes)
    ):
        errors.append(f"scene: unknown scene {scene!r} (known: {_known(world.scenes)})")

    listed = dict.fromkeys(world.scenes, "")
    errors += new_place.problems(episode, listed, world.new_places, world.drawn)

    lines = episode.get("lines")
    if not isinstance(lines, list) or not lines:
        errors.append("lines: the episode has no lines")
        return errors
    found, new = guests_mod.episode_problems(episode, world.heroes, world.guests)
    errors += found
    if new is not None:  # a new guest (T81) is a hero of this episode, on its villager's rig
        build = guests_mod.BUILDS[episode["guest"]["build"]]
        poses = dict(world.hero_poses)
        if build in poses:
            poses[new] = poses[build]
        world = replace(world, heroes=world.heroes | {new}, hero_poses=poses)
    for n, line in enumerate(lines, start=1):
        errors.extend(_validate_line(n, line, world))
    if not errors:
        errors.extend(comings_and_goings(lines))
        errors.extend(short.problems(episode))
    return errors


def comings_and_goings(lines: list[dict[str, Any]]) -> list[str]:
    """The heroes come and go as the story needs (T58, his word 2026-12-11), never in step:
    `enter` only on a hero's first line (he walks in just before it), `exit` only on his last
    (he walks out right after it); with two heroes or more, not all come in, not all go out."""
    errors: list[str] = []
    first: dict[str, int] = {}
    last: dict[str, int] = {}
    for n, line in enumerate(lines, start=1):
        if line["who"] == NARRATOR:
            continue  # never on screen, never walks
        first.setdefault(line["who"], n)
        last[line["who"]] = n
    entering: set[str] = set()
    leaving: set[str] = set()
    for n, line in enumerate(lines, start=1):
        who = line["who"]
        if who == NARRATOR:
            continue
        for key, where, seen in (("enter", first, entering), ("exit", last, leaving)):
            value = line.get(key)
            if value is None:
                continue
            if not isinstance(value, bool):
                errors.append(f"line {n}: {key} must be true or false")
            elif value:
                if where[who] != n:
                    side = "first" if key == "enter" else "last"
                    errors.append(f"line {n}: {key} goes on {who}'s {side} line ({where[who]})")
                seen.add(who)
    if len(first) > 1:
        if entering == set(first):
            errors.append("enter: not every hero walks in, someone is there when it starts")
        if leaving == set(first):
            errors.append("exit: not every hero walks out, nobody leaves in step")
    return errors


def narration(lines: Any) -> list[str]:
    """The narrator's place in a reel (T78, spec F32): the first line is his (who, where and
    what is going on) and the last line is his, the sum-up. In between he speaks as often and
    as long as the story needs (his word 2026-12-25, T88). The Sunday episode is not checked
    by this: its moments keep their reels' narrator lines and its bridges may add their own."""
    if not isinstance(lines, list) or not lines:
        return []
    said = [n for n, ln in enumerate(lines, 1) if isinstance(ln, dict) and _says(ln)]
    errors = []
    if 1 not in said:
        errors.append(f"line 1: the {NARRATOR} opens the reel: who, where, what is going on")
    if len(lines) not in said or len(lines) == 1:
        errors.append(f"line {len(lines)}: the {NARRATOR} closes the reel, the sum-up")
    return errors


def _says(line: dict[str, Any]) -> bool:
    return line.get("who") == NARRATOR


def _validate_line(n: int, line: Any, world: World) -> list[str]:
    where = f"line {n}"
    if not isinstance(line, dict):
        return [f"{where}: expected a mapping with who and ua"]
    errors: list[str] = []
    extra = sorted(set(line) - LINE_KEYS)
    if extra:
        errors.append(f"{where}: unknown fields {', '.join(extra)}")

    who = line.get("who")
    if who == NARRATOR and world.narrator:
        said = [key for key in NARRATOR_NOT if key in line]
        if said:
            errors.append(f"{where}: the narrator is off screen, no {', '.join(said)}")
    elif _blank(who):
        errors.append(f"{where}: who is missing")
    elif not isinstance(who, str) or who not in world.heroes:
        errors.append(f"{where}: unknown hero {who!r} (known: {_known(world.heroes)})")

    if _blank(line.get("ua")):
        errors.append(f"{where}: empty line, ua has no text")

    action = line.get("action")
    if who == NARRATOR:
        action = None  # already refused above
    if action is not None and (not isinstance(action, str) or action not in world.poses):
        errors.append(f"{where}: unknown pose {action!r} (known: {_known(world.poses)})")
    elif action is not None and isinstance(who, str) and world.hero_poses:
        can = world.hero_poses.get(who)
        if can is None:
            if who in world.heroes:
                errors.append(f"{where}: hero {who!r} has no rig")
        elif action not in can:
            errors.append(
                f"{where}: hero {who!r} cannot take pose {action!r}"
                f" (its poses: {_known(can & world.poses)})"
            )

    sfx = line.get("sfx")
    # T76: any sound at all, a few words in English; ElevenLabs makes it for the reel.
    if sfx is not None and (
        not isinstance(sfx, str) or not re.sub(r"[^a-z0-9]+", "", sfx.lower()) or len(sfx) > SFX_MAX
    ):
        errors.append(
            f"{where}: sfx {sfx!r} must be a sound in a few English words"
            f" (up to {SFX_MAX} characters), e.g. 'door slams'"
        )

    pause = line.get("pause")
    if pause is not None and (
        isinstance(pause, bool) or not isinstance(pause, int | float) or pause < 0
    ):
        errors.append(f"{where}: pause must be a number of seconds >= 0")
    return errors


def _known(items: frozenset[str]) -> str:
    return ", ".join(sorted(items))


FIT_POSES = ("talking", "idle")


def fit_poses(path: Path, root: Path) -> list[str]:
    """Give each line whose hero cannot take its pose one the hero can (`talking`, else `idle`),
    rewrite the file and return what changed (T69). A check that came after approval (T64: 017's
    Гнідко could not shrug) then costs one gesture at release, not the day's reel."""
    file = episode_file(path)
    try:
        episode = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
        hero_poses = rig_poses(root)
    except (OSError, yaml.YAMLError, ValueError):
        return []  # the release check names it
    lines = episode.get("lines") if isinstance(episode, dict) else None
    if not hero_poses or not isinstance(lines, list):
        return []
    changed = []
    for n, line in enumerate(lines, start=1):
        if not isinstance(line, dict):
            continue
        who, action = line.get("who"), line.get("action")
        can = hero_poses.get(who) if isinstance(who, str) else None
        if not can or not isinstance(action, str) or action in can:
            continue
        pose = next((p for p in FIT_POSES if p in can), None) or sorted(can)[0]
        line["action"] = pose
        changed.append(f"line {n}: {who} {action} -> {pose}")
    if changed:
        file.write_text(yaml.safe_dump(episode, allow_unicode=True, sort_keys=False), "utf-8")
    return changed


def validate_path(path: Path, root: Path) -> list[str]:
    """Load an episode from disk and validate it against the world under `root`; the style
    switch (T39) is read too, so a bad `characters/style.yaml` fails every run by name."""
    from hivewood import style

    try:
        style.require(root)
    except style.StyleError as e:
        return [str(e)]
    file = episode_file(path)
    if not file.is_file():
        return [f"{file}: no such file"]
    try:
        episode = yaml.safe_load(file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"{file}: not valid YAML ({exc})"]
    world = World.load(root)
    errors = validate(episode, world)
    guest = episode.get("guest") if isinstance(episode, dict) else None
    if not errors and isinstance(guest, dict) and guest.get("key") not in world.guests:
        # T81: a guest is drawn and voiced when it goes into the jar; nothing can before
        errors.append(f"guest: {guest.get('key')} is not in the jar, run `hivewood guests {file}`")
    return errors
