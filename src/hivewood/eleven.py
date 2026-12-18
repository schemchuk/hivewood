"""Sound and music from ElevenLabs, by its quota (task T73, producer T49, assembly T23).

Hivewood's share of the month's ElevenLabs credits is counted by the producer
(`producer eleven`, `~/.local/share/producer/elevenlabs-quota.json`); assembly checks it before
every call. ElevenLabs gives sound and music only: the heroes' voices and lines never change.

- `sounds/eleven.yaml` `sounds`: sounds none of our nine fits (`steps`, `hooves`, ...). The
  director may plan them by id. The first plan that names one makes it once with
  `assembly sfx --list ... --assets <checkout>` into `generated/sfx/` of this checkout
  (the producer counts the files under the checkout as Hivewood's); every later reel reuses
  it with no call. A reel's folder gets a copy whose sidecar says 0 credits, so the call is
  counted once.
- `sounds/eleven.yaml` `music.brief`: every reel's music bed, `assembly music`, as long as the
  reel, made in `out/<id>/generated/music/`.

**Never a failure:** no key, no quota, an API refusal or a broken call leaves the asset
unmade; a sound then plays its `fallback` (one of our nine), a reel without a bed has no
music, and the build goes on.
"""

from __future__ import annotations

import json
import logging
import shutil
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
SFX_TIMEOUT_EACH = 240  # seconds a sound may take: the call and up to 120 s of counter reads
MUSIC_TIMEOUT = 900


@dataclass(frozen=True)
class Sound:
    id: str
    prompt: str
    duration: float | None
    fallback: str


@dataclass(frozen=True)
class Catalogue:
    sounds: dict[str, Sound]
    brief: str | None  # the music bed's brief; None: no music


def load(root: Path) -> Catalogue:
    """`sounds/eleven.yaml`; no file: nothing generated, no music."""
    path = root / CATALOGUE
    if not path.is_file():
        return Catalogue({}, None)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    sounds = {}
    for item in data.get("sounds") or ():
        duration = item.get("duration")
        sounds[str(item["id"])] = Sound(
            str(item["id"]),
            str(item["prompt"]),
            None if duration is None else float(duration),
            str(item["fallback"]),
        )
    brief = str((data.get("music") or {}).get("brief") or "").strip() or None
    return Catalogue(sounds, brief)


def sound_ids(root: Path) -> list[str]:
    """The ids of the sounds ElevenLabs may make for us, in the catalogue's order."""
    return list(load(root).sounds)


def made(root: Path, sound: str) -> Path | None:
    """The made sound in the checkout (its file and sidecar both there), else None."""
    wav = root / SFX_DIR / f"{sound}.wav"
    side = wav.with_name(wav.stem + SIDECAR)
    return wav if wav.is_file() and side.is_file() else None


def wanted(root: Path, plan: dict[str, Any] | None, ours: list[str]) -> list[str]:
    """The catalogue sounds the plan names (by assembly's id), not one of our nine."""
    from hivewood.assets import plan_sounds, sound_id

    have = load(root).sounds
    ids = [sound_id(text) for text in plan_sounds(plan)]
    return list(dict.fromkeys(i for i in ids if i in have and i not in ours))


def make_sounds(engine: Any, root: Path, plan: dict[str, Any] | None, ours: list[str]) -> None:
    """Make every catalogue sound the plan names that is not made yet. Never raises."""
    catalogue = load(root)
    missing = [i for i in wanted(root, plan, ours) if made(root, i) is None]
    if not missing:
        return
    items = []
    for key in missing:
        sound = catalogue.sounds[key]
        item: dict[str, Any] = {"id": key, "prompt": sound.prompt, "fallback": sound.fallback}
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
    except Exception as e:  # never a failure: the fallbacks play
        log.warning("ElevenLabs sounds not made (%s: %s)", type(e).__name__, e)
    left = [i for i in missing if made(root, i) is None]
    if left:
        log.warning(
            "ElevenLabs made none of %s (no key, no quota or refused): their fallbacks play",
            ", ".join(f"{i}->{catalogue.sounds[i].fallback}" for i in left),
        )


def copy_into(root: Path, base: Path, sound: str) -> dict[str, Any]:
    """Copy the made sound into the reel's folder and return its `sounds:` entry. The copy's
    sidecar says 0 credits (unmeasured): the producer counts the call once, in the checkout."""
    wav = made(root, sound)
    if wav is None:
        raise FileNotFoundError(f"{SFX_DIR / sound}.wav is not made")
    side = json.loads(wav.with_name(wav.stem + SIDECAR).read_text(encoding="utf-8"))
    target = base / SFX_DIR / wav.name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(wav, target)
    side["credits"] = 0.0
    if "credits_measured" in side:
        side["credits_measured"] = False
    target.with_name(target.stem + SIDECAR).write_text(
        json.dumps(side, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "id": sound,
        "audio": (SFX_DIR / wav.name).as_posix(),
        "source": SOURCE,
        "licence": str(side.get("licence") or "ElevenLabs paid plan terms (commercial use)"),
        "commercial": True,
        "ai_generated": True,
        "fallback": load(root).sounds[sound].fallback,
    }


def add_music(engine: Any, root: Path, plan: Path, assets_yaml: Path) -> bool:
    """Make the reel's music bed and add it to its `assets.yaml`; True when it is in.
    No brief, no file made or any failure: no music. Never raises."""
    brief = load(root).brief
    if brief is None:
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
            brief,
            timeout=MUSIC_TIMEOUT,
        )
        entries = (yaml.safe_load(out) or {}).get("music") or []
        beds = [e for e in entries if isinstance(e, dict) and (folder / e["audio"]).is_file()]
        if not beds:
            log.warning("%s: no music bed made (no key, quota or refused): no music", folder.name)
            return False
        doc = yaml.safe_load(assets_yaml.read_text(encoding="utf-8"))
        doc["music"] = beds
        doc["contract"] = at_least(str(doc.get("contract", "")), 4)
        assets_yaml.write_text(
            yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8"
        )
        return True
    except Exception as e:  # never a failure: the reel goes without music
        log.warning("%s: music bed not made (%s: %s): no music", folder.name, type(e).__name__, e)
        return False
    finally:
        if linked:
            env.unlink(missing_ok=True)


def at_least(contract: str, minor: int) -> str:
    """`assets/v1.<n>` raised to `minor` (music and fallbacks are assets/v1.4)."""
    head, _, have = contract.rpartition(".")
    if head == "assets/v1" and have.isdigit() and int(have) < minor:
        return f"assets/v1.{minor}"
    return contract
