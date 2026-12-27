"""Voice step (ADR 004, task T07): one 48 kHz wav per line, cached by content hash.

Voices come from `characters/cast.yaml`: `bases` say where a voice comes from (a local
recording to clone, anonymous HolosTTS presets to mix, or a `tts_uk` speaker, T77), each hero
picks a base and its `fx`; `roles` (the narrator and heroes picked at an audition, T77) carry
their base inline. No two voices share a base, and his clone is Опанас's only (spec F35).
`hivewood voices <episode>` writes `work/<id>/voices/NN-<hero>-<key>.wav` and `voices.json`;
a line whose text, base and fx did not change is not synthesised again.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Protocol

import yaml

from hivewood import audio
from hivewood.episode import CAST_PATH

FORMAT = 1  # bump to re-voice everything after a change in post-processing
WORK_DIR = Path("work")


class CastError(Exception):
    pass


HOLOS = "holos"
TTS_UK = "tts_uk"
ENGINES = (HOLOS, TTS_UK)
TTS_UK_SPEAKERS = ("lada", "mykyta", "tetiana")  # tts_uk's three voices (RAD-TTS++)
# His clone speaks for one hero only (spec F35): the base of his recording and its hero.
HIS_CLONE = ("volodymyr", "opanas")


@dataclass(frozen=True)
class Base:
    """Where a voice comes from: a recording to clone, HolosTTS presets to mix, or a
    `tts_uk` speaker."""

    name: str
    clone: str | None = None  # path relative to the repo root
    presets: tuple[str, ...] = ()
    engine: str = HOLOS
    speaker: str | None = None  # tts_uk: one of TTS_UK_SPEAKERS

    def identity(self) -> tuple[str, ...]:
        """What makes the sound: two bases with the same identity are the same voice."""
        if self.engine == TTS_UK:
            return (TTS_UK, str(self.speaker))
        if self.clone:
            return (HOLOS, "clone", self.clone)
        return (HOLOS, *sorted(self.presets))


@dataclass(frozen=True)
class Voice:
    hero: str
    base: Base
    pitch: float = 0.0  # semitones
    tempo: float = 1.0  # ratio
    hoarse: float = 0.0  # 0..1
    speed: float = 1.0  # the engine's speaking rate, before fx (HolosTTS `speed`)
    stand_in: bool = False  # the real recording is missing; never publish this clip

    def fx(self) -> list[str]:
        return audio.fx_filters(self.pitch, self.tempo, self.hoarse)


class Engine(Protocol):
    def say(self, text: str, base: Base, root: Path, dst: Path, speed: float = 1.0) -> None:
        """Write the raw (unprocessed) speech of `text` in `base`'s voice to `dst`."""


@dataclass(frozen=True)
class Clip:
    line: int  # index in episode lines, from 0
    who: str
    file: str  # relative to the voices folder
    key: str
    duration: float
    cached: bool
    stand_in: bool


def episode_voices(root: Path, episode: dict[str, Any]) -> dict[str, Voice]:
    """The voices at this episode's own `tempo` (T90, set by `timing.fit`); 1 when it has none."""
    voices, tempo = load_voices(root), float(episode.get("tempo") or 1.0)
    if tempo == 1.0:
        return voices
    return {who: replace(v, tempo=v.tempo * tempo) for who, v in voices.items()}


def load_voices(root: Path) -> dict[str, Voice]:
    """Every hero's and role's voice; a missing clone recording falls back to its `stand_in`
    base. Refused: two voices on one base, his clone outside Опанас (T77)."""
    path = root / CAST_PATH
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    bases = {name: _base(path, name, raw) for name, raw in (data.get("bases") or {}).items()}
    stand_ins = {n: (r or {}).get("stand_in") for n, r in (data.get("bases") or {}).items()}
    specs: dict[str, dict[str, Any]] = {}
    roles = data.get("roles") or {}
    for hero, raw in (data.get("heroes") or {}).items():
        voice = (raw or {}).get("voice")
        if voice is None:
            continue  # voiced by its role, picked at an audition (T80), or not voiced yet
        specs[hero] = dict(voice)
    for role, raw in roles.items():
        if role in specs:
            raise CastError(f"{path}: role {role} is also a hero with a voice of its own")
        spec = dict((raw or {}).get("voice") or {})
        inline = spec.get("base")
        if not isinstance(inline, dict):
            raise CastError(f"{path}: role {role}: voice.base must be a mapping (inline base)")
        name = f"role:{role}"
        bases[name] = _base(path, name, inline)
        specs[role] = spec | {"base": name}
    from hivewood import guests

    try:
        jar = guests.load(root)
    except guests.GuestError as e:
        raise CastError(str(e)) from e
    for key, guest in jar.items():  # the jar's guests (T81): their own mixes, checked alike
        if key in specs:
            raise CastError(f"{guests.JAR}: guest {key} is also a hero or a role")
        name = f"guest:{key}"
        bases[name] = _base(root / guests.JAR, name, guest.voice["base"])
        specs[key] = dict(guest.voice) | {"base": name}
    check_unique(path, {who: spec.get("base") for who, spec in specs.items()}, bases)
    voices = {}
    for hero, spec in specs.items():
        name = spec.get("base")
        if name not in bases:
            raise CastError(f"{path}: {hero}: unknown voice base {name!r} (known: {sorted(bases)})")
        base, stand_in = bases[name], False
        if base.clone and not (root / base.clone).is_file():
            fallback = stand_ins.get(name)
            if fallback not in bases:
                raise CastError(f"{path}: {hero}: recording {base.clone} is missing")
            base, stand_in = bases[fallback], True
        fx = spec.get("fx") or {}
        extra = set(fx) - {"pitch", "tempo", "hoarse"}
        if extra:
            raise CastError(f"{path}: {hero}: unknown fx {', '.join(sorted(extra))}")
        tempo = float(fx.get("tempo", 1.0))
        hoarse = float(fx.get("hoarse", 0.0))
        if tempo <= 0 or not 0 <= hoarse <= 1:
            raise CastError(f"{path}: {hero}: fx tempo must be > 0 and hoarse 0..1")
        speed = float(spec.get("speed", 1.0))
        if speed <= 0:
            raise CastError(f"{path}: {hero}: speed must be > 0")
        pitch = float(fx.get("pitch", 0.0))
        voices[hero] = Voice(hero, base, pitch, tempo, hoarse, speed, stand_in)
    return voices


def check_unique(path: Path, chosen: dict[str, Any], bases: dict[str, Base]) -> None:
    """No two voices on one base (by what makes the sound), his clone only for Опанас."""
    seen: dict[tuple[str, ...], str] = {}
    clone_base, clone_hero = HIS_CLONE
    his = bases.get(clone_base)
    for who, name in chosen.items():
        base = bases.get(name) if isinstance(name, str) else None
        if base is None:
            continue
        if his is not None and base.identity() == his.identity() and who != clone_hero:
            raise CastError(f"{path}: {who}: his clone ({clone_base}) is {clone_hero}'s only")
        other = seen.setdefault(base.identity(), who)
        if other != who:
            raise CastError(f"{path}: {other} and {who} share one voice ({name})")


def _base(path: Path, name: str, raw: Any) -> Base:
    raw = raw or {}
    engine = raw.get("engine", HOLOS)
    if engine not in ENGINES:
        raise CastError(f"{path}: base {name}: unknown engine {engine!r} (known: {ENGINES})")
    clone, presets = raw.get("clone"), tuple(raw.get("presets") or ())
    if engine == TTS_UK:
        speaker = raw.get("speaker")
        if speaker not in TTS_UK_SPEAKERS or clone or presets:
            raise CastError(
                f"{path}: base {name}: tts_uk needs a speaker of {TTS_UK_SPEAKERS} only"
            )
        return Base(name, engine=TTS_UK, speaker=speaker)
    if bool(clone) == bool(presets):
        raise CastError(f"{path}: base {name}: needs exactly one of clone or presets")
    return Base(name, clone, presets)


def clip_key(text: str, voice: Voice, root: Path) -> str:
    """Hash of everything that changes the sound; a new recording re-voices its heroes."""
    base: dict[str, Any] = {"presets": list(voice.base.presets)}
    if voice.base.engine != HOLOS:  # old keys stay as they were for HolosTTS voices
        base |= {"engine": voice.base.engine, "speaker": voice.base.speaker}
    if voice.base.clone:
        base["clone"] = hashlib.sha256((root / voice.base.clone).read_bytes()).hexdigest()
    blob = json.dumps(
        {"v": FORMAT, "text": text, "base": base, "fx": voice.fx(), "speed": voice.speed},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def synthesize(text: str, voice: Voice, dst: Path, root: Path, engine: Engine) -> None:
    """The one interface of ADR 004: text in, finished 48 kHz wav at `dst`."""
    with tempfile.TemporaryDirectory(dir=dst.parent, prefix=".tmp-") as tmp:
        raw, done = Path(tmp) / "raw.wav", Path(tmp) / "line.wav"
        engine.say(text, voice.base, root, raw, voice.speed)
        audio.finish(raw, done, voice.fx())
        done.replace(dst)  # only a complete clip lands in the cache


def voice_episode(
    episode: dict[str, Any],
    voices: dict[str, Voice],
    out_dir: Path,
    root: Path,
    engine: Engine,
    log: Callable[[str], None] = print,
) -> list[Clip]:
    """Voice every line into out_dir; drop stale clips; write out_dir/voices.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    clips, keep = [], set()
    for i, line in enumerate(episode["lines"]):
        who, text = line["who"], line["ua"].strip()
        voice = voices.get(who)
        if voice is None:
            raise CastError(f"cast.yaml has no voice for {who}")
        key = clip_key(text, voice, root)
        name = f"{i:02d}-{who}-{key}.wav"
        dst = out_dir / name
        cached = dst.exists()
        if not cached:
            log(f"voice {i:02d} {who}{' (stand-in)' if voice.stand_in else ''}: {text}")
            synthesize(text, voice, dst, root, engine)
        keep.add(name)
        clips.append(Clip(i, who, name, key, audio.duration(dst), cached, voice.stand_in))
    for stale in out_dir.glob("*.wav"):
        if stale.name not in keep:
            stale.unlink()
    (out_dir / "voices.json").write_text(
        json.dumps([asdict(c) for c in clips], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return clips


class Holos:
    """HolosTTS on CPU. Heavy imports happen on first use, so tests and CI do not need them."""

    SR = 24000
    REPO = "patriotyk/HolosTTS"

    def __init__(self) -> None:
        self._model = None
        self._clones: dict[str, Any] = {}

    def _load(self):
        if self._model is None:
            from holos.models import HolosTTS
            from ipa_uk import ipa
            from ukrainian_word_stress import Stressifier

            self._model = (HolosTTS(self.REPO, device="cpu"), Stressifier(), ipa)
        return self._model

    def embedding(self, base: Base, root: Path):
        import torch

        model, _, _ = self._load()
        if base.presets:
            unknown = [p for p in base.presets if p not in model.voices]
            if unknown:
                raise CastError(f"base {base.name}: unknown HolosTTS presets {unknown}")
            return torch.stack([model.voices[p] for p in base.presets]).mean(0)
        ref = str((root / base.clone).resolve())
        if ref not in self._clones:
            from holos.models import VoiceEncoder

            with torch.inference_mode():
                self._clones[ref] = VoiceEncoder(self.REPO, device="cpu")(ref).squeeze()
        return self._clones[ref]

    def say(self, text: str, base: Base, root: Path, dst: Path, speed: float = 1.0) -> None:
        import soundfile as sf
        import torch

        model, stress, ipa = self._load()
        voice = self.embedding(base, root)
        with torch.inference_mode():
            wav = model.generate(ipa(stress(text)), voice=voice, speed=speed)
        sf.write(dst, wav.squeeze().cpu().numpy(), self.SR)


class TtsUk:
    """`tts_uk` (egorsmkv; RAD-TTS++ and Vocos, 44.1 kHz) on CPU. Its import downloads the
    weights into `./models/` of the working folder and loads them, so it is imported once,
    inside `CACHE`, on first use."""

    SR = 44_100
    CACHE = Path("~/.cache/hivewood/tts_uk")

    def __init__(self) -> None:
        self._synthesis: Any = None

    def _load(self) -> Any:
        if self._synthesis is None:
            cache = self.CACHE.expanduser()
            cache.mkdir(parents=True, exist_ok=True)
            here = Path.cwd()
            os.chdir(cache)
            try:
                from tts_uk.inference import synthesis
            finally:
                os.chdir(here)
            self._synthesis = synthesis
        return self._synthesis

    def say(self, text: str, base: Base, root: Path, dst: Path, speed: float = 1.0) -> None:
        import soundfile as sf

        _, wave, _ = self._load()(
            text=text,
            voice=str(base.speaker),
            n_takes=1,
            use_latest_take=False,
            token_dur_scaling=1 / speed,  # a duration factor: above 1 is slower
            f0_mean=0,
            f0_std=0,
            energy_mean=0,
            energy_std=0,
            sigma_decoder=0.8,
            sigma_token_duration=0.666,
            sigma_f0=1,
            sigma_energy=1,
        )
        sf.write(dst, wave.squeeze().cpu().numpy(), self.SR)


class Engines:
    """Each base to its engine (T77): HolosTTS by default, `tts_uk` when the base says so."""

    def __init__(self, **engines: Engine) -> None:
        self._engines = dict(engines)

    def get(self, name: str) -> Engine:
        if name not in self._engines:
            self._engines[name] = Holos() if name == HOLOS else TtsUk()
        return self._engines[name]

    def say(self, text: str, base: Base, root: Path, dst: Path, speed: float = 1.0) -> None:
        self.get(base.engine).say(text, base, root, dst, speed)


def run(episode_path: Path, root: Path, engine: Engine | None = None) -> list[Clip]:
    """`hivewood voices`: validate, then voice the episode into work/<id>/voices/."""
    from hivewood.episode import episode_file, validate_path

    errors = validate_path(episode_path, root)
    if errors:
        raise CastError("episode is not valid: " + "; ".join(errors))
    episode = yaml.safe_load(episode_file(episode_path).read_text(encoding="utf-8"))
    out_dir = root / WORK_DIR / episode["id"] / "voices"
    voices = episode_voices(root, episode)
    reel_clips(episode, voices, out_dir, root)
    return voice_episode(episode, voices, out_dir, root, engine or Engines())


def run_apart(episode_path: Path, root: Path) -> int:
    """`run` in a child process, for the long-lived bot (T74). HolosTTS pulls torch and the
    model (~1.6 GB); in the bot's own process that memory stayed after the build and sat in
    swap all day. A spawned child gives all of it back when it exits. Returns the clip count;
    a CastError in the child comes back as a CastError here."""
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor

    ctx = multiprocessing.get_context("spawn")  # a fork would copy the bot, not start clean
    with ProcessPoolExecutor(max_workers=1, mp_context=ctx) as pool:
        return pool.submit(_count, episode_path.resolve(), root.resolve()).result()


def _count(episode_path: Path, root: Path) -> int:
    return len(run(episode_path, root))


def reel_clips(
    episode: dict[str, Any], voices: dict[str, Voice], out_dir: Path, root: Path
) -> list[str]:
    """The Sunday episode (T68): each moment's lines take its reel's own clips, so they sound
    as released and last exactly as long as the shots the director keeps from the reel. A
    clip is taken only under the same key (same text, same voice, the reel's tempo); the rest
    are voiced."""
    lines, taken = episode.get("lines") or [], []
    if episode.get("short_of"):
        return _long_clips(str(episode["short_of"]), lines, voices, out_dir, root)
    if episode.get("format") != "long":
        return []
    out_dir.mkdir(parents=True, exist_ok=True)
    for part in episode.get("parts") or ():
        reel = part.get("reel")
        if not reel:
            continue
        for j in range(part["count"]):
            i = part["start"] + j
            line = lines[i]
            voice = voices.get(line["who"])
            if voice is None:
                continue
            text = str(line["ua"]).strip()
            key = clip_key(text, voice, root)
            released = replace(voice, tempo=voice.tempo * float(part.get("tempo") or 1.0))
            was = clip_key(text, released, root)
            src = root / WORK_DIR / reel / "voices" / f"{j:02d}-{line['who']}-{was}.wav"
            dst = out_dir / f"{i:02d}-{line['who']}-{key}.wav"
            if src.is_file() and not dst.exists():
                shutil.copyfile(src, dst)
                taken.append(dst.name)
    return taken


def _long_clips(
    long_id: str, lines: list[dict[str, Any]], voices: dict[str, Voice], out_dir: Path, root: Path
) -> list[str]:
    """A short version (T100) sounds as its long one: the same clips under its own line
    numbers, found by their key (same text, same voice, same tempo)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    taken = []
    for i, line in enumerate(lines):
        voice = voices.get(line["who"])
        if voice is None:
            continue
        name = f"{line['who']}-{clip_key(str(line['ua']).strip(), voice, root)}.wav"
        src = next((root / WORK_DIR / long_id / "voices").glob(f"[0-9]*-{name}"), None)
        dst = out_dir / f"{i:02d}-{name}"
        if src is not None and not dst.exists():
            shutil.copyfile(src, dst)
            taken.append(dst.name)
    return taken
