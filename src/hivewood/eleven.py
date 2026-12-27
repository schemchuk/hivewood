"""Every sound and the music from ElevenLabs, by its quota (T73, T75; producer T49, assembly T23).

Hivewood's share of the month's ElevenLabs credits is counted by the producer
(`producer eleven`, `~/.local/share/producer/elevenlabs-quota.json`); assembly checks it before
every call. ElevenLabs gives sound and music only: the heroes' voices and lines never change.

- Any sound at all (T76, his word 2026-12-20): the writers' `sfx` and the director's `sound`
  are free text in English. The old synthesized sounds are gone (T75). A reel's sound is the
  catalogue's (`sounds/eleven.yaml` `sounds`, tuned prompts for common ids) by id, else a new
  one made from its own text (`resolve`). The first
  reel that needs one makes it once with `assembly sfx --list ... --assets <checkout>` into
  `generated/sfx/` of this checkout (the producer counts the files under the checkout as
  Hivewood's); every later reel reuses it with no call. A reel's folder gets a copy whose
  sidecar says 0 credits, so the call is counted once.
- `sounds/eleven.yaml` `music`: every reel's music bed, `assembly music`, as long as the reel,
  made in `out/<id>/generated/music/`, mixed at the catalogue's `gain_db` / `duck_db`.

**Never a failure here:** no key, no quota, an API refusal or a broken call leaves the asset
unmade; what one call left unmade is asked for once more (T89). A line's `sfx` still not made
goes without (assembly skips a generated file that is not there), the reel without music. A
plan's shot `sound` left unmade is taken out of the plan by `build.mute_unplayable` (T89):
assembly's check refuses a shot whose sound is missing.
"""

from __future__ import annotations

import json
import logging
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

log = logging.getLogger("hivewood.eleven")

CATALOGUE = Path("sounds/eleven.yaml")
SFX_DIR = Path("generated/sfx")  # assembly's folder, under the --assets folder
LIST = Path("work/eleven/sounds.yaml")  # the sounds one build asks for
ENV = ".env"
SIDECAR = ".gen.json"
SOURCE = "ElevenLabs sound effects (generated)"
PENDING_LICENCE = "ElevenLabs paid plan terms (commercial use)"
# A plan sound the catalogue lacks is made from its own text, in the reels' manner.
NEW_PROMPT = "{text}: one short comic sound effect for a Ukrainian village cartoon"
SFX_TIMEOUT_EACH = 240  # seconds a sound may take: the call and up to 120 s of counter reads
SFX_TRIES = 2  # T89: one refused call (a network blip) is asked for once more
SFX_RETRY_WAIT = 20.0  # seconds before the second try
MUSIC_TIMEOUT = 900


@dataclass(frozen=True)
class Sound:
    id: str
    prompt: str
    duration: float | None


@dataclass(frozen=True)
class Catalogue:
    sounds: dict[str, Sound]
    brief: str | None  # the music bed's brief; None: no music
    levels: dict[str, float]  # the bed's gain_db / duck_db in assets.yaml


def load(root: Path) -> Catalogue:
    """`sounds/eleven.yaml`; no file: no sounds, no music."""
    path = root / CATALOGUE
    if not path.is_file():
        return Catalogue({}, None, {})
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    sounds = {}
    for item in data.get("sounds") or ():
        duration = item.get("duration")
        sounds[str(item["id"])] = Sound(
            str(item["id"]), str(item["prompt"]), None if duration is None else float(duration)
        )
    music = data.get("music") or {}
    brief = str(music.get("brief") or "").strip() or None
    levels = {k: float(music[k]) for k in ("gain_db", "duck_db") if music.get(k) is not None}
    return Catalogue(sounds, brief, levels)


def sound_ids(root: Path) -> list[str]:
    """The ids of the catalogue's sounds, in its order."""
    return list(load(root).sounds)


def resolve(root: Path, text: str, catalogue: Catalogue | None = None) -> Sound | None:
    """The sound for a line's `sfx` or a plan's `sound` text: the catalogue's by id (its
    tuned prompt), else a new one made from the text itself (T76: any sound at all).
    None: the text spells no id (assembly's `sound_id` is empty)."""
    from hivewood.assets import sound_id

    found = catalogue or load(root)
    key = sound_id(text)
    if not key:
        return None
    if key in found.sounds:
        return found.sounds[key]
    return Sound(key, NEW_PROMPT.format(text=text.strip()), None)


def needed(
    root: Path, lines: list[dict[str, Any]], plan: dict[str, Any] | None
) -> dict[str, Sound]:
    """Every sound the reel names, by the id assembly asks for: the lines' `sfx` first, then
    the plan's `sound` texts, once each."""
    from hivewood.assets import plan_sounds, sound_id

    catalogue = load(root)
    found: dict[str, Sound] = {}
    texts = [str(line["sfx"]) for line in lines if line.get("sfx")] + plan_sounds(plan)
    for text in texts:
        sound = resolve(root, text, catalogue)
        if sound is not None:
            found.setdefault(sound_id(text), sound)
    return found


def made(root: Path, sound: str) -> Path | None:
    """The made sound in the checkout (its file and sidecar both there), else None."""
    wav = root / SFX_DIR / f"{sound}.wav"
    side = wav.with_name(wav.stem + SIDECAR)
    return wav if wav.is_file() and side.is_file() else None


def made_for(root: Path, plan: Path) -> list[str]:
    """The ids of the sounds a built reel's plan names, those that are made; empty when it
    has no plan that can be read."""
    from hivewood.assets import plan_sounds, sound_id

    try:
        doc = json.loads(plan.read_text(encoding="utf-8"))
        ids = dict.fromkeys(sound_id(text) for text in plan_sounds(doc))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []
    return [key for key in ids if key and made(root, key) is not None]


def make_sounds(engine: Any, root: Path, sounds: list[Sound]) -> None:
    """Make every sound not made yet, in up to `SFX_TRIES` calls. Never raises."""
    wanted = {s.id: s for s in sounds}
    for attempt in range(SFX_TRIES):
        missing = [s for s in wanted.values() if made(root, s.id) is None]
        if not missing:
            return
        if attempt:
            time.sleep(SFX_RETRY_WAIT)
        _ask(engine, root, missing)
    left = [s.id for s in wanted.values() if made(root, s.id) is None]
    if left:
        log.warning(
            "ElevenLabs made none of %s (no key, no quota or refused): the reel goes without",
            ", ".join(left),
        )


def _ask(engine: Any, root: Path, missing: list[Sound]) -> None:
    """One `assembly sfx --list` call for `missing`; a failure is only logged."""
    items = []
    for sound in missing:
        item: dict[str, Any] = {"id": sound.id, "prompt": sound.prompt}
        if sound.duration is not None:
            item["duration"] = sound.duration
        items.append(item)
    listing = root / LIST
    try:
        listing.parent.mkdir(parents=True, exist_ok=True)
        listing.write_text(
            yaml.safe_dump({"sounds": items}, allow_unicode=True, sort_keys=False), "utf-8"
        )
        engine.run(
            "sfx",
            "--list",
            str(listing.resolve()),
            "--assets",
            str(root.resolve()),
            timeout=60 + SFX_TIMEOUT_EACH * len(items),
        )
    except Exception as e:  # never a failure: the reel goes without them
        log.warning("ElevenLabs sounds not made (%s: %s)", type(e).__name__, e)


def entry(root: Path, base: Path, asked: str, sound: Sound) -> dict[str, Any]:
    """The `sounds:` entry for the id assembly asks for. A made sound is copied into the reel's
    folder; its copy's sidecar says 0 credits (unmeasured), so the producer counts the call
    once, in the checkout. Not made: the entry names the file still to come, and assembly
    skips it (a generated file may be absent)."""
    rel = SFX_DIR / f"{sound.id}.wav"
    licence = PENDING_LICENCE
    wav = made(root, sound.id)
    if wav is not None:
        try:
            licence = str(_copy_free(wav, base / rel).get("licence") or PENDING_LICENCE)
        except (OSError, ValueError) as e:  # never a failure: the reel goes without it
            log.warning("%s not copied (%s): the reel goes without it", sound.id, e)
    return {
        "id": asked,
        "audio": rel.as_posix(),
        "source": SOURCE,
        "licence": licence,
        "commercial": True,
        "ai_generated": True,
    }


def _copy_free(wav: Path, target: Path) -> dict[str, Any]:
    """A made file and its sidecar copied to `target`; the copy says 0 credits (unmeasured), so
    the producer counts the call once. Returns the copy's sidecar."""
    side = json.loads(wav.with_name(wav.stem + SIDECAR).read_text(encoding="utf-8"))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(wav, target)
    side["credits"] = 0.0
    if "credits_measured" in side:
        side["credits_measured"] = False
    target.with_name(target.stem + SIDECAR).write_text(
        json.dumps(side, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return side


def _put_music(assets_yaml: Path, beds: list[dict[str, Any]]) -> None:
    doc = yaml.safe_load(assets_yaml.read_text(encoding="utf-8"))
    doc["music"] = beds
    doc["contract"] = at_least(str(doc.get("contract", "")), 4)
    assets_yaml.write_text(
        yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8"
    )


def share_music(reel: Path, assets_yaml: Path) -> bool:
    """A short version (T100) plays the music bed of its long one (`reel`, its folder in
    `out/`) with no call and no credits: assembly takes as much of a bed as the video lasts and
    fades it out. The long one has none: no music. Never raises."""
    try:
        doc = yaml.safe_load((reel / assets_yaml.name).read_text(encoding="utf-8")) or {}
        beds = doc.get("music") or []
        for bed in beds:
            _copy_free(reel / bed["audio"], assets_yaml.parent / bed["audio"])
        if beds:
            _put_music(assets_yaml, beds)
        return bool(beds)
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        log.warning("%s: its music not taken (%s: %s): no music", reel.name, type(e).__name__, e)
        return False


def add_music(engine: Any, root: Path, plan: Path, assets_yaml: Path) -> bool:
    """Make the reel's music bed and add it to its `assets.yaml` at the catalogue's levels;
    True when it is in. No brief, no file made or any failure: no music. Never raises."""
    catalogue = load(root)
    if catalogue.brief is None:
        return False
    folder = assets_yaml.parent
    env, key = folder / ENV, root / ENV
    linked = False
    try:
        # assembly reads the key from the assets folder's .env; the reel's folder gets a link
        # to the checkout's for the call, never a copy of the key.
        if key.is_file() and not env.exists() and not env.is_symlink():
            env.symlink_to(key.resolve())
            linked = True
        out = engine.run(
            "music",
            "--plan",
            str(plan.resolve()),
            "--assets",
            str(assets_yaml.resolve()),
            "--brief",
            catalogue.brief,
            timeout=MUSIC_TIMEOUT,
        )
        entries = (yaml.safe_load(out) or {}).get("music") or []
        beds = [
            e | catalogue.levels
            for e in entries
            if isinstance(e, dict) and (folder / e["audio"]).is_file()
        ]
        if not beds:
            log.warning("%s: no music bed made (no key, quota or refused): no music", folder.name)
            return False
        _put_music(assets_yaml, beds)
        return True
    except Exception as e:  # never a failure: the reel goes without music
        log.warning("%s: music bed not made (%s: %s): no music", folder.name, type(e).__name__, e)
        return False
    finally:
        if linked:
            env.unlink(missing_ok=True)


def at_least(contract: str, minor: int) -> str:
    """`assets/v1.<n>` raised to `minor` (music and generated sounds are assets/v1.4)."""
    head, _, have = contract.rpartition(".")
    if head == "assets/v1" and have.isdigit() and int(have) < minor:
        return f"assets/v1.{minor}"
    return contract
