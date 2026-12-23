"""A new place drawn by need (his button 2026-12-23, spec F38, task T85).

A script may give one `new_place` when the story needs a place none of the list has: a `key`
(latin), a `name` (Ukrainian, how the show calls it), a `look` (a short look in English words,
for the drawing engine: what is seen, nobody in it) and `instead` (a place of the list the
story can live in when the drawing fails). Its `scene` is then the new key.

The build draws it before anything else (`draw`, called by `build.make`), never while voices or
the render run: his pick is our own computer, free (Stable Diffusion 1.5 + IP-Adapter, his
pictures in `art/reference/scenes/` as the style, `place_engine.py`), about 10 min a picture on
the CPU. The picture is set on the 1080 x 1920 canvas like his places (`place_art.compose`: one
layer and a `still.png`), listed in `scenes/scenes.drawn.yaml` with its own rights and the
episode it came with, and committed with the episode; a later script takes it by id like any
place. At most one new place per reel. A drawing that fails is no stop of the day: the episode
takes `instead`, its `new_place` is dropped, and the preview says so (`note`).
"""

from __future__ import annotations

import logging
import re
import shutil
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import yaml

from hivewood import scenes

log = logging.getLogger("hivewood.new_place")

REF = Path("art/reference/scenes")  # his pictures (place_art.REF)
KEY = re.compile(r"^[a-z][a-z0-9-]{1,23}$")
FIELDS = ("key", "name", "look", "instead")
LOOK_MAX = 300  # characters of the look: the engine's prompt is short
BLOCK = "new_places"  # in scenes.drawn.yaml: key -> its look, the episode, the engine
RIGHTS_BLOCK = "rights_by_scene"  # in scenes.drawn.yaml: a scene's own rights
RIGHTS = {
    "source": "drawn on our own computer by Stable Diffusion 1.5 with IP-Adapter, his "
    "pictures (art/reference/scenes/) as the style, for Hivewood",
    "licence": "own (Stable Diffusion 1.5: CreativeML OpenRAIL-M; IP-Adapter: Apache-2.0)",
    "commercial": True,
    "ai_generated": True,
}
NOTE = "place.note.txt"  # out/<id>/: what the preview says of the new place

# An engine draws a picture of the place in the show's look: (prompt, his pictures, out) -> out.
Engine = Callable[[str, list[Path], Path], Path]


class PlaceError(Exception):
    pass


def spec_problems(spec: Any, listed: Mapping[str, str]) -> list[str]:
    """What a script's `new_place` lacks or has wrong; empty when it can be drawn."""
    if isinstance(spec, list):
        return ["new_place: at most one new place per reel (F38)"]
    if not isinstance(spec, dict):
        return ["new_place: must be one mapping (key, name, look, instead)"]
    out = []
    missing = [f for f in FIELDS if not isinstance(spec.get(f), str) or not spec[f].strip()]
    if missing:
        out.append(f"new_place: missing {', '.join(missing)}")
    key = spec.get("key")
    if isinstance(key, str) and key and not KEY.match(key):
        out.append(f"new_place: key {key!r} must be a short latin slug like mill or old-church")
    look = spec.get("look")
    if isinstance(look, str) and len(look) > LOOK_MAX:
        out.append(f"new_place: look is {len(look)} characters, at most {LOOK_MAX}")
    if isinstance(look, str) and re.search(r"[А-Яа-яІіЇїЄєҐґ]", look):
        out.append("new_place: look must be in English words (the drawing engine reads English)")
    instead = spec.get("instead")
    if isinstance(instead, str) and instead and instead not in listed:
        out.append(f"new_place: instead {instead!r} is not a place of the list")
    return out


def problems(
    episode: dict[str, Any], listed: Mapping[str, str], drawn: Mapping[str, Any], style: bool
) -> list[str]:
    """The episode's `new_place` against the list of places (`listed`, id -> name) and the
    places drawn so far (`drawn`, the `new_places` block). `style`: the drawn style is on."""
    if "new_place" not in episode:
        return []
    spec = episode["new_place"]
    if not style:
        return ["new_place: a new place is drawn only in the drawn style"]
    if episode.get("format") == "long":
        return ["new_place: the Sunday episode retells the week's places, it draws none"]
    found = spec_problems(spec, listed)
    if found:
        return found
    key = spec["key"]
    if key in listed and (drawn.get(key) or {}).get("since") != episode.get("id"):
        return [f"new_place: {key!r} is a place of the list already; take it by id with `scene`"]
    if episode.get("scene") != key:
        return [f"new_place: the episode's scene must be the new place {key!r}"]
    return []


def scene_ok(episode: dict[str, Any], listed: Mapping[str, str]) -> bool:
    """The episode's scene is its new place, not drawn yet (validate takes it as known)."""
    spec = episode.get("new_place")
    return (
        isinstance(spec, dict)
        and isinstance(spec.get("key"), str)
        and episode.get("scene") == spec["key"]
        and spec["key"] not in listed
    )


def drawn_block(root: Path) -> dict[str, Any]:
    """The places drawn by need so far: key -> {look, since, engine}."""
    try:
        return dict(scenes.read_drawn(root).get(BLOCK) or {})
    except scenes.SceneError:
        return {}


def prompt(spec: Mapping[str, str]) -> str:
    """What the engine is told: the look, in the show's manner, nobody in it."""
    return (
        f"{spec['look'].strip().rstrip('.')}, a Ukrainian village place, wide background of a "
        "cartoon, hand-painted storybook illustration, soft warm light, empty of people and "
        "animals, no text"
    )


def references(root: Path) -> list[Path]:
    """His pictures that carry the style: the morning ones of his outdoor places first."""
    base = root / REF
    picked = [p for p in sorted(base.glob("*")) if p.suffix in {".jpeg", ".jpg", ".png"}]
    morning = [p for p in picked if p.stem.endswith("-morning")]
    return morning + [p for p in picked if p not in morning]


def draw(root: Path, episode_path: Path, engine: Engine | None = None) -> str:
    """Draw the episode's new place, if it has one not drawn yet; on a failing engine the
    episode takes `instead`. Returns what the preview says ("" when there was nothing to do)."""
    from hivewood.episode import episode_file

    file = episode_file(episode_path)
    if not file.is_file():
        return ""
    episode = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    spec = episode.get("new_place")
    if not isinstance(spec, dict):
        return ""
    listed = scenes.scene_names(root, drawn=True)
    if spec.get("key") in listed:
        return ""
    ep_id = str(episode.get("id") or file.parent.name)
    key, name = str(spec.get("key") or ""), str(spec.get("name") or spec.get("key") or "").strip()
    listing = root / scenes.SCENES_DRAWN_YAML
    stamp = root / scenes.DRAWN_FINGERPRINT
    kept = {path: path.read_bytes() for path in (listing, stamp) if path.is_file()}
    try:
        if spec_problems(spec, listed):
            raise PlaceError("; ".join(spec_problems(spec, listed)))
        with tempfile.TemporaryDirectory(prefix="hivewood-place-") as tmp:
            picture = (engine or _engine())(prompt(spec), references(root), Path(tmp) / "p.png")
            add(root, key, name, picture, {"look": spec["look"], "since": ep_id, "engine": "sd15"})
    except Exception as e:  # any failure of the engine is no stop of the day
        if key and KEY.match(key):
            shutil.rmtree(root / scenes.DRAWN_DIR / key, ignore_errors=True)
        for path, data in kept.items():  # the list and its fingerprint as they were
            path.write_bytes(data)
        instead = spec.get("instead")
        if not isinstance(instead, str) or instead not in listed:
            instead = _free(root, ep_id, listed)
        log.warning("%s: new place %s not drawn (%s); takes %s", ep_id, key, e, instead)
        episode["scene"] = instead
        del episode["new_place"]
        file.write_text(yaml.safe_dump(episode, allow_unicode=True, sort_keys=False), "utf-8")
        said = (
            f"⚠️ нове місце «{name}» не намалювалось ({type(e).__name__}: {str(e)[:120]}); "
            f"сцена — {listed[instead]} ({instead})."
        )
    else:
        said = f"🆕 нове місце: {name} ({key}), намальоване для цього ролика."
    out = root / "out" / ep_id
    out.mkdir(parents=True, exist_ok=True)
    (out / NOTE).write_text(said + "\n", encoding="utf-8")
    return said


def _free(root: Path, ep_id: str, listed: Mapping[str, str]) -> str:
    """A listed place not taken by the two episodes before (places rotate, T84)."""
    from hivewood import places

    taken = {places.place(s) for _, s in places.before(root, ep_id)}
    return next((s for s in listed if places.place(s) not in taken), next(iter(listed)))


def _engine() -> Engine:
    from hivewood import place_engine

    return place_engine.run


def add(root: Path, key: str, name: str, picture: Path, record: dict[str, Any]) -> list[Path]:
    """The picture on the canvas in `art/drawn/scenes/<key>/`, listed with its rights and its
    record, the fingerprint of the drawn scenes written anew."""
    from PIL import Image

    from hivewood import place_art

    with Image.open(picture) as im:
        im.load()
        if im.width < im.height:
            raise PlaceError(f"the engine drew {im.width} x {im.height}, not a landscape")
    folder = root / scenes.DRAWN_DIR / key
    written = place_art.write(folder, picture, 0.5, f"{key} (drawn by need, {record['since']})")
    path = root / scenes.SCENES_DRAWN_YAML
    path.write_text(listed_with(path.read_text(encoding="utf-8"), key, name, record), "utf-8")
    stamp = root / scenes.DRAWN_FINGERPRINT
    stamp.write_text(scenes.drawn_fingerprint(root) + "\n", encoding="utf-8")
    return [*written, path, stamp]


TAIL = (
    "\n# Places drawn by need (T85, F38): the look they were drawn from, the episode they came\n"
    "# with, and their own rights (the `rights` above are his redrawn pictures').\n"
)


def listed_with(text: str, key: str, name: str, record: dict[str, Any]) -> str:
    """scenes.drawn.yaml with one more place: its line at the end of `scenes`, its record and
    rights in the blocks kept at the end of the file. The comments stay as they are."""
    data = yaml.safe_load(text)
    drawn = dict(data.get(BLOCK) or {}) | {key: record}
    rights = dict(data.get(RIGHTS_BLOCK) or {}) | {key: dict(RIGHTS)}
    lines = text.split(TAIL)[0].rstrip("\n").split("\n")
    start = lines.index("scenes:")
    end = start + 1
    while end < len(lines) and (lines[end].startswith(" ") or lines[end].startswith("#")):
        end += 1
    while lines[end - 1].lstrip().startswith("#"):  # a comment before the next block
        end -= 1
    lines.insert(end, f"  {key}: {yaml.safe_dump(name, allow_unicode=True).splitlines()[0]}")
    body = yaml.safe_dump(
        {BLOCK: drawn, RIGHTS_BLOCK: rights}, allow_unicode=True, sort_keys=False, width=100
    )
    return "\n".join(lines) + "\n" + TAIL + body


def paths(root: Path) -> list[Path]:
    """The files of the places drawn by need, to commit with the episode that brought one."""
    found = [root / scenes.SCENES_DRAWN_YAML, root / scenes.DRAWN_FINGERPRINT]
    for key in drawn_block(root):
        folder = root / scenes.DRAWN_DIR / key
        found += sorted(p for p in folder.glob("*") if p.is_file())
    return [p for p in found if p.is_file()]


def note(root: Path, episode_id: str) -> str:
    """The preview's line about the reel's new place; empty when it has none."""
    path = root / "out" / episode_id / NOTE
    return path.read_text(encoding="utf-8").strip() if path.is_file() else ""


def prompt_block() -> str:
    """What a script writer is told of new places."""
    return (
        "A new place (spec F38): when the story truly needs a place none of the scenes above "
        "has, give the episode one `new_place` and set its `scene` to the new key: `key` (short "
        "latin slug, like mill or old-church), `name` (Ukrainian, how the show calls it), "
        f"`look` (English words, at most {LOOK_MAX} characters: what is seen there, nobody in "
        "it; the place is drawn from these words in the show's look) and `instead` (a scene "
        "key of the list above the story can live in if the drawing fails). At most one new "
        "place per reel, and only when no listed place will do.\n"
    )
