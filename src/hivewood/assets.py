"""A reel's `assets.yaml` for the shared renderer assembly (task T35, consumers part 4).

`hivewood assets <episode> [--plan plan.json]` writes `out/<id>/assets.yaml` (`assets/v1.2`,
assembly's `schema/assets.v1.json`) and copies every file it names next to it, since
assembly reads only files inside the yaml's folder:

- `heroes`: the episode's speakers and any hero the plan draws, with their rig (T34);
- `scenes`: the episode's scene image (T33);
- with the drawn style (T51, `assets/v1.5`): each hero's `parts`, `points` and `moves` from
  `characters/rig.drawn.yaml`, each scene's `layers` and still from `art/drawn/scenes/`, and
  `acts` (a hero plays a movement in a shot) from the plan's shot `moves`; the classic style
  writes `assets/v1.2` as before. A walk across the frame (`from`, `to`) waits for assembly T14;
- `voice`: one entry per line, id `l<index>` as in `script/v1`, `who`, `text` verbatim,
  `audio` (the voiced clip, refused when missing or stale), `pose` from the line's
  `action` and `mouth` (the same lip levels as our own render);
- `sounds`: the episode's own `sfx` and every `sound` text of the plan, each id spelled as
  assembly asks (`sound_id`) and pointing to the one of our nine that fits
  (`sounds/match.yaml`); a text that fits none is left out, so `assembly check` names it.
  A sound of `sounds/eleven.yaml` (T73) is the file ElevenLabs made, copied in with its
  `fallback` (one of our nine, also listed); not made yet: that fallback's file under its id.

Every asset carries its rights; a voice cloned from a person's recording needs that
person's file in `consent/`.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

import yaml

from hivewood import eleven, heroes, scenes, style
from hivewood.episode import validate_path
from hivewood.timing import FPS, TimingError, check_clips, frames, load_clips, mouth_levels
from hivewood.voices import WORK_DIR, CastError, Voice, clip_key, load_voices

CONTRACT = "assets/v1.2"
CONTRACT_DRAWN = "assets/v1.5"  # a drawn hero or scene needs parts, points, moves, layers (T51)
PROJECT = "hivewood"
PROFILES = {
    "9:16": {"aspect": "9:16", "width": 1080, "height": 1920, "fps": FPS, "captions": "line"}
}
OUT = Path("out")
FILE = "assets.yaml"
SOUNDS_YAML = Path("sounds/sounds.yaml")
MATCH_YAML = Path("sounds/match.yaml")
CONSENT = Path("consent")
DEFAULT_POSE = "talking"  # assembly's default when a line names none

SOUND_RIGHTS = {
    "source": "synthesized in code by Claude for Hivewood (src/hivewood/sfx.py)",
    "licence": "own",
    "commercial": True,
    "ai_generated": True,
}


class AssetsError(Exception):
    """Raised with every problem found, one message per row."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("\n".join(problems))


def sound_id(text: str) -> str:
    """The sound id assembly asks for a plan's `sound` text (assembly `check.sound_id`)."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def our_sounds(root: Path) -> list[str]:
    data = yaml.safe_load((root / SOUNDS_YAML).read_text(encoding="utf-8")) or {}
    return list(data.get("sounds") or {})


def match_words(root: Path) -> dict[str, list[str]]:
    path = root / MATCH_YAML
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else None
    return {key: list(words or ()) for key, words in ((data or {}).get("match") or {}).items()}


def nearest(text: str, ours: list[str], words: dict[str, list[str]]) -> str | None:
    """Which of our sounds fits a plan's sound text: its own id, else the one sharing most
    words with it (first in sounds.yaml on a tie), else None."""
    wanted = sound_id(text)
    if wanted in ours:
        return wanted
    tokens = set(wanted.split("-")) - {""}
    best, score = None, 0
    for key in ours:
        hits = len(tokens & ({key} | set(words.get(key, ()))))
        if hits > score:
            best, score = key, hits
    return best


def plan_sounds(plan: dict[str, Any] | None) -> list[str]:
    """Every shot's `sound` text, once each, in order."""
    texts = [shot["sound"] for shot in (plan or {}).get("shots") or () if shot.get("sound")]
    return list(dict.fromkeys(texts))


def plan_heroes(plan: dict[str, Any] | None) -> list[str]:
    """Heroes the plan draws on screen."""
    found = [
        member["who"]
        for shot in (plan or {}).get("shots") or ()
        for member in shot.get("frame") or ()
        if member.get("where") != "off_screen"
    ]
    return list(dict.fromkeys(found))


def plan_acts(plan: dict[str, Any] | None) -> list[dict[str, str]]:
    """`acts` of assets/v1.5: every `{who, move}` of a shot, as the hero playing it in that shot;
    a walk that goes somewhere (`from`, `to` of shotplan/v1.2, T54) crosses the frame, and
    assembly draws the view its direction shows."""
    return [
        {"hero": m["who"], "move": m["move"], "shot": shot["id"]}
        | {key: m[key] for key in ("from", "to") if key in m}
        for shot in (plan or {}).get("shots") or ()
        for m in shot.get("moves") or ()
    ]


def unwalked(plan: dict[str, Any] | None, movers: list[str]) -> list[str]:
    """Heroes the script brings in or sends off (T58) that the plan never walks anywhere (no
    `moves` walk with `from` and `to`); the others are meant to stand (his word 2026-12-11)."""
    walkers = {a["hero"] for a in plan_acts(plan) if a["move"] == "walk" and "to" in a}
    return [who for who in movers if who not in walkers]


def voice_rights(root: Path, voice: Voice) -> dict[str, Any]:
    """Rights of a line voiced by HolosTTS: a clone needs the person's consent file."""
    base = voice.base
    if base.clone and not voice.stand_in:
        person = Path(base.clone).stem
        consent = CONSENT / f"{person}.md"
        if not (root / consent).is_file():
            raise AssetsError([f"voice of {voice.hero}: cloned from {person}, {consent} missing"])
        source = f"HolosTTS clone of {person}'s recording, consent in {consent.as_posix()}"
    else:
        source = f"HolosTTS mix of preset voices {', '.join(base.presets)}"
    return {"source": source, "licence": "own", "commercial": True, "ai_generated": True}


def build(
    root: Path,
    episode_path: Path,
    plan: dict[str, Any] | None = None,
    style_override: str | None = None,
) -> tuple[Path, dict[str, Any]]:
    """Copy the reel's files into `out/<id>/` and return the yaml's path and contents.
    `style_override` is a pilot build's `--style` (T39); drawn art that is missing fails here."""
    from hivewood.episode import episode_file
    from hivewood.sfx import write_sfx

    errors = validate_path(episode_path, root)
    if errors:
        raise AssetsError(["episode is not valid: " + "; ".join(errors)])
    try:
        chosen = style.require(root, style_override)
    except style.StyleError as e:
        raise AssetsError([str(e)]) from e
    episode = yaml.safe_load(episode_file(episode_path).read_text(encoding="utf-8"))
    base = root / OUT / episode["id"]
    base.mkdir(parents=True, exist_ok=True)
    lines = episode["lines"]

    voices_dir = root / WORK_DIR / episode["id"] / "voices"
    try:
        voices = load_voices(root)
        clips = load_clips(voices_dir)
        keys = {
            i: clip_key(str(line["ua"]).strip(), voices[line["who"]], root)
            for i, line in enumerate(lines)
            if line["who"] in voices
        }
        check_clips(episode, clips, voices_dir, keys)
    except (TimingError, CastError) as e:
        raise AssetsError(getattr(e, "problems", None) or [str(e)]) from e
    stand_ins = sorted({clips[i].who for i in clips if clips[i].stand_in})
    if stand_ins:
        raise AssetsError([f"stand-in voice for {', '.join(stand_ins)}: not for publishing"])

    drawn_heroes = chosen.heroes == "drawn"
    rig = heroes.load(root, drawn_heroes)
    speakers = list(dict.fromkeys(line["who"] for line in lines))
    acts = plan_acts(plan) if drawn_heroes else []
    cast = list(dict.fromkeys(speakers + plan_heroes(plan) + [a["hero"] for a in acts]))
    unrigged = [key for key in cast if key not in rig.heroes]
    if unrigged:
        raise AssetsError([f"hero {key}: not in {heroes.RIG_YAML}" for key in unrigged])
    problems = []
    for i, line in enumerate(lines):
        pose = line.get("action") or DEFAULT_POSE
        if pose not in rig.heroes[line["who"]].poses:
            problems.append(f"lines[{i}] {line['who']}: unknown pose {pose!r}")
    for act in acts:
        if act["move"] not in rig.heroes[act["hero"]].poses:
            problems.append(
                f"plan shot {act['shot']}: {act['hero']} has no movement {act['move']!r}"
                f" in {rig.yaml_path}"
            )
    if problems:
        raise AssetsError(problems)

    (base / "scenes").mkdir(exist_ok=True)
    # The Sunday episode (T68) moves between its parts' scenes; the first is the default.
    wanted = [episode["scene"]] + [p["scene"] for p in episode.get("parts") or ()]
    scene_entries = []
    for scene in dict.fromkeys(wanted):
        if chosen.scenes == "drawn":
            try:
                scene_entries.append(scenes.drawn_entry(root, base, scene))
            except scenes.SceneError as e:
                raise AssetsError([str(e)]) from e
            continue
        image = scenes.image_path(root, scene)
        if not image.is_file():
            rel = image.relative_to(root)
            raise AssetsError([f"scene {scene}: {rel} missing, run `hivewood scenes export`"])
        shutil.copyfile(image, base / "scenes" / image.name)
        scene_entries.append({"id": scene, "image": f"scenes/{image.name}"} | scenes.rights(root))

    (base / "voices").mkdir(exist_ok=True)
    voice_entries = []
    for i, line in enumerate(lines):
        clip = clips[i]
        name = f"l{i}.wav"
        shutil.copyfile(voices_dir / clip.file, base / "voices" / name)
        length = max(1, frames(clip.duration))
        entry = {
            "id": f"l{i}",
            "who": line["who"],
            "text": str(line["ua"]).strip(),
            "audio": f"voices/{name}",
            "pose": line.get("action") or DEFAULT_POSE,
            "mouth": {"fps": FPS, "levels": mouth_levels(voices_dir / clip.file, length)},
        }
        voice_entries.append(entry | voice_rights(root, voices[line["who"]]))

    ours, words = our_sounds(root), match_words(root)
    generated = eleven.load(root).sounds
    wanted = {line["sfx"]: line["sfx"] for line in lines if line.get("sfx")}
    made: dict[str, dict[str, Any]] = {}  # T73: a sound ElevenLabs made, copied in
    for text in plan_sounds(plan):
        key = sound_id(text)
        if key and key not in ours and key in generated:
            if key not in made and eleven.made(root, key) is not None:
                try:
                    made[key] = eleven.copy_into(root, base, key)
                except (OSError, ValueError) as e:  # never a failure: the fallback plays
                    eleven.log.warning("%s not copied (%s): its fallback plays", key, e)
            fallback = generated[key].fallback  # plays when the file is not made (or lost)
            if key in made:
                wanted.setdefault(fallback, fallback)
            else:
                wanted.setdefault(key, fallback)
            continue
        fit = nearest(text, ours, words)
        if fit is not None and key:
            wanted.setdefault(key, fit)
    files = write_sfx(set(wanted.values()), base / "sounds") if wanted else {}
    sound_entries = [
        {"id": key, "audio": f"sounds/{files[fit].name}"} | SOUND_RIGHTS
        for key, fit in wanted.items()
    ] + list(made.values())

    contract = CONTRACT_DRAWN if chosen.drawn else CONTRACT
    doc: dict[str, Any] = {
        # a sound's `fallback` is assets/v1.4 (T73)
        "contract": eleven.at_least(contract, 4) if made else contract,
        "project": PROJECT,
        "profiles": PROFILES,
        "heroes": heroes.entries(root, base, cast, drawn_heroes),
        "scenes": scene_entries,
        "voice": voice_entries,
    }
    if acts:
        doc["acts"] = acts
    if sound_entries:
        doc["sounds"] = sound_entries
    return base / FILE, doc


def write(
    root: Path,
    episode_path: Path,
    plan_path: Path | None = None,
    style_override: str | None = None,
) -> tuple[Path, list[str]]:
    """`hivewood assets`: write `out/<id>/assets.yaml`; also return the plan's sound texts
    that fit none of our sounds (assembly check will name their shots)."""
    plan = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path else None
    path, doc = build(root, episode_path, plan, style_override)
    path.write_text(
        yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8"
    )
    have = {s["id"] for s in doc.get("sounds", ())}
    lost = [text for text in plan_sounds(plan) if sound_id(text) not in have]
    return path, lost
