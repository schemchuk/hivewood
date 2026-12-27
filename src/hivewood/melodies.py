"""The reels' music: made melodies played in turn, not a new one for each reel (T103, F31).

A bed of its own for every reel took two thirds of a long reel's ElevenLabs credits (about
1 000 of 1 500), and the plan's terms allow 17 minutes of new music a month; a bed a day is 40.
So the melodies are kept in `generated/music/` of this checkout (`<mood>-<n>.wav` and its
sidecar, local like the sounds), and a reel's bed is put together from them with no call:

- a daily reel plays one melody of its mood (the script's `music`, else the usual one), the
  one not heard the longest (`pick`), from its start again if the reel is longer;
- its short version plays the same bed (`share`, T100);
- the Sunday episode plays the melodies of its week's reels one after another (`of_week`).

A bed's sidecar names its melodies (`parameters.melodies`) and says 0 credits: the producer
counted each when it was made. With no melody at all (a new machine) one is made (`make`) and
kept; the credits left at the end of the month make more (`leftover.py`). **Never a failure:**
no melody, no key, no credits or a broken call: no music, and the reel goes on.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from hivewood import audio
from hivewood.eleven import ENV, SIDECAR, at_least, copy_free, load

log = logging.getLogger("hivewood.melodies")

BANK = Path("generated/music")  # in the checkout; the same path in a reel's folder is its bed
BED = "bed"
OUT = Path("out")
NAME = re.compile(r"^([a-z]+)-(\d+)$")  # <mood>-<n>
REEL = re.compile(r"^\d+-\d{8}$")  # an episode's folder in out/, not its short version's
MAKE_TIMEOUT = 900
SPARE_S = 10.0  # a bed is this much longer than the longest video; assembly fades it out
JOIN_S = 2.0  # one melody goes over into the next
EDGES_S = 4.0  # at most this much silence is cut from a melody's ends
_CUT = "silenceremove=start_periods=1:start_threshold=-45dB"
TRIM = f"{_CUT},areverse,{_CUT},areverse"


@dataclass(frozen=True)
class Melody:
    id: str
    mood: str
    wav: Path


def side_of(wav: Path) -> Path:
    return wav.with_name(wav.stem + SIDECAR)


def bank(root: Path) -> list[Melody]:
    """The melodies made so far (file and sidecar both there), oldest number first."""
    found = []
    for wav in (root / BANK).glob("*.wav"):
        name = NAME.match(wav.stem)
        if name and side_of(wav).is_file():
            found.append((int(name.group(2)), Melody(wav.stem, name.group(1), wav)))
    return [m for _, m in sorted(found, key=lambda item: (item[0], item[1].id))]


def heard(folder: Path) -> list[str]:
    """The ids of the melodies in a built reel's bed; empty when it names none."""
    try:
        side = json.loads((folder / BANK / f"{BED}{SIDECAR}").read_text(encoding="utf-8"))
        return [str(name) for name in side["parameters"]["melodies"]]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def pick(root: Path, episode_id: str, mood: str | None = None) -> Melody | None:
    """The melody of the mood (none made: of the usual one) the reels before this one have not
    played the longest: a second build of the same reel gets the same one. The Sunday episodes,
    with several, do not count."""
    have = bank(root)
    usual = next(iter(load(root).moods), None)
    fits = next((f for m in (mood, usual) if (f := [x for x in have if x.mood == m])), have)
    last: dict[str, str] = {}
    for folder in sorted((root / OUT).glob("*-*")):
        if REEL.match(folder.name) and folder.name < episode_id and len(heard(folder)) == 1:
            last[heard(folder)[0]] = folder.name
    return min(fits, key=lambda m: last.get(m.id, ""), default=None)


def of_week(root: Path, episode: dict[str, Any]) -> list[Melody]:
    """The melodies of the reels a Sunday episode tells, each once, in their order; all there
    are when the reels name none."""
    have = {m.id: m for m in bank(root)}
    told = [p["reel"] for p in episode.get("parts") or () if p.get("reel")]
    names = dict.fromkeys(name for reel in told for name in heard(root / OUT / str(reel)))
    return [have[name] for name in names if name in have] or list(have.values())


def prompt_block(root: Path) -> str:
    """What a script writer is told of the music; nothing while there is only one mood."""
    made = {m.mood for m in bank(root)}
    moods = {mood: brief for mood, brief in load(root).moods.items() if mood in made}
    if len(moods) < 2:
        return ""
    usual, *others = moods
    rows = "\n".join(f"- `{mood}`: {moods[mood]}" for mood in others)
    return (
        f"Music: a quiet melody plays under the voices, `{usual}` as a rule. Only when the whole "
        f"story is plainly of another mood, give the episode `music`, one of:\n{rows}\n"
    )


def join(melodies: list[Melody], seconds: float, target: Path) -> None:
    """One bed of `seconds`: the melodies in turn, again from the first until it is full, the
    silence at their ends cut, each going over into the next."""
    chain: list[Melody] = []
    full = 0.0
    while full < seconds:
        chain.append(melodies[len(chain) % len(melodies)])
        full += max(audio.duration(chain[-1].wav) - EDGES_S - JOIN_S, 1.0)
    graph = [f"[{i}:a]{TRIM}[m{i}]" for i in range(len(chain))]
    end = "m0"
    for i in range(1, len(chain)):
        graph.append(f"[{end}][m{i}]acrossfade=d={JOIN_S:g}[j{i}]")
        end = f"j{i}"
    graph.append(f"[{end}]atrim=end={seconds:g}[bed]")
    inputs = [arg for m in chain for arg in ("-i", str(m.wav))]
    target.parent.mkdir(parents=True, exist_ok=True)
    audio.ffmpeg(
        *inputs, "-filter_complex", ";".join(graph), "-map", "[bed]", "-c:a", "pcm_s16le",
        str(target),
    )  # fmt: skip
    side = json.loads(side_of(melodies[0].wav).read_text(encoding="utf-8"))
    side |= {
        "id": BED,
        "parameters": {
            "length_ms": round(audio.duration(target) * 1000),
            "instrumental": True,
            "melodies": list(dict.fromkeys(m.id for m in chain)),
        },
        "credits": 0.0,
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
    }
    if "credits_measured" in side:
        side["credits_measured"] = False
    _write(side_of(target), side)


def longest(root: Path, episode: dict[str, Any]) -> float:
    """Seconds the episode's video may last at most."""
    from hivewood import growth, sunday

    return sunday.LENGTH[1] if sunday.is_long(episode) else growth.load(root).max_s


def add(engine: Any, root: Path, plan: Path, assets_yaml: Path, episode: dict[str, Any]) -> bool:
    """Put the episode's bed together and into its `assets.yaml` at the catalogue's levels;
    True when it is in. Never raises."""
    folder = assets_yaml.parent
    try:
        catalogue = load(root)
        if not catalogue.moods:
            return False
        if not bank(root):
            mood, brief = next(iter(catalogue.moods.items()))
            make(engine, root, plan, assets_yaml, mood, brief)
        if episode.get("format") == "long":
            chosen = of_week(root, episode)
        else:
            one = pick(root, str(episode["id"]), episode.get("music"))
            chosen = [one] if one else []
        if not chosen:
            log.warning("%s: no melody (no key, quota or refused): no music", folder.name)
            return False
        rel = BANK / f"{BED}.wav"
        join(chosen, longest(root, episode) + SPARE_S, folder / rel)
        side = json.loads(side_of(chosen[0].wav).read_text(encoding="utf-8"))
        entry = {
            "id": BED,
            "audio": rel.as_posix(),
            "source": "ElevenLabs music (generated)",
            "licence": side["licence"],
            "commercial": True,
            "ai_generated": True,
        }
        _put(assets_yaml, [entry | catalogue.levels])
        log.info("%s: music: %s", folder.name, ", ".join(heard(folder)))
        return True
    except Exception as e:  # never a failure: the reel goes without music
        log.warning("%s: no music bed (%s: %s): no music", folder.name, type(e).__name__, e)
        return False


def share(reel: Path, assets_yaml: Path) -> bool:
    """A short version (T100) plays the bed of its long one (`reel`, its folder in `out/`):
    assembly takes as much of a bed as the video lasts and fades it out. The long one has none:
    no music. Never raises."""
    try:
        doc = yaml.safe_load((reel / assets_yaml.name).read_text(encoding="utf-8")) or {}
        beds = doc.get("music") or []
        for bed in beds:
            copy_free(reel / bed["audio"], assets_yaml.parent / bed["audio"])
        if beds:
            _put(assets_yaml, beds)
        return bool(beds)
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        log.warning("%s: its music not taken (%s: %s): no music", reel.name, type(e).__name__, e)
        return False


def keep(root: Path, wav: Path, mood: str) -> str:
    """Put a made bed among the melodies as the next of its mood; its id. The copy says 0
    credits: the call is counted where it was made."""
    name = next_id(root, mood)
    target = root / BANK / f"{name}.wav"
    _write(side_of(target), copy_free(wav, target) | {"id": name})
    return name


def next_id(root: Path, mood: str) -> str:
    numbers = [int(m.id.rpartition("-")[2]) for m in bank(root) if m.mood == mood]
    return f"{mood}-{max(numbers, default=0) + 1}"


def make(engine: Any, root: Path, plan: Path, assets_yaml: Path, mood: str, brief: str) -> str:
    """Ask ElevenLabs, by the quota, for a new melody as long as the plan's video and keep it;
    its id, or "" when none was made."""
    folder = assets_yaml.parent
    name = next_id(root, mood)
    env, key = folder / ENV, root / ENV
    linked = False
    try:
        # assembly reads the key from the assets folder's .env; the reel's folder gets a link
        # to the checkout's for the call, never a copy of the key.
        if key.is_file() and not env.exists() and not env.is_symlink():
            env.symlink_to(key.resolve())
            linked = True
        engine.run(
            "music", "--id", name, "--plan", str(plan.resolve()),
            "--assets", str(assets_yaml.resolve()), "--brief", brief, timeout=MAKE_TIMEOUT,
        )  # fmt: skip
    finally:
        if linked:
            env.unlink(missing_ok=True)
    wav = folder / BANK / f"{name}.wav"
    return keep(root, wav, mood) if wav.is_file() and side_of(wav).is_file() else ""


def _put(assets_yaml: Path, beds: list[dict[str, Any]]) -> None:
    doc = yaml.safe_load(assets_yaml.read_text(encoding="utf-8"))
    doc["music"] = beds
    doc["contract"] = at_least(str(doc.get("contract", "")), 4)
    assets_yaml.write_text(
        yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8"
    )


def _write(path: Path, side: dict[str, Any]) -> None:
    path.write_text(json.dumps(side, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
