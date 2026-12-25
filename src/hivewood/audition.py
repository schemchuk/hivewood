"""Voice auditions (task T77, spec F35): new voices for the narrator and the factory's heroes.

`hivewood audition <role>...` makes up to three takes of one test line per role from voices
nobody in the cast uses (HolosTTS mixes of two unused presets, or a free `tts_uk` speaker),
and the bot sends them to him with buttons: a take's number, or three other takes. His pick
goes into `characters/cast.yaml` under `roles`, checked like every voice (no two on one
base, his clone only for Опанас) and committed as content.

The roles, their test lines, registers and fx are in `characters/audition.yaml`. HolosTTS
presets are sorted by their own pitch (median F0, measured once into `work/audition/`), so a
bear never gets a girl's mix. The takes of one run never share a preset or a speaker, so any
picks of that run can stand side by side.
"""

from __future__ import annotations

import itertools
import json
import re
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from hivewood import locks, voices
from hivewood.episode import CAST_PATH

if TYPE_CHECKING:
    from hivewood.bot import BotController

ROLES_PATH = Path("characters/audition.yaml")
WORK = Path("work/audition")
PITCH_FILE = WORK / "presets.json"
TAKES = 3
MALE_BELOW = 165.0  # Hz: a preset with a lower median F0 counts as a male voice
REGISTERS = ("low", "male", "female", "any")
PICK, MORE, NEXT, FIRST = "vpick", "vmore", "vnext", "vfirst"
ROLES_MARK = "# Roles picked by Volodymyr at an audition (T77): written by `hivewood audition`."
PITCH_LINE = "Добрий день, люди добрі, слухайте мене уважно."


class AuditionError(Exception):
    pass


@dataclass(frozen=True)
class Role:
    id: str
    name: str
    line: str
    register: str = "any"
    speaker: str | None = None  # a tts_uk speaker to offer as one take
    speed: float = 1.0
    fx: dict[str, float] = field(default_factory=dict)


@dataclass
class Take:
    base: dict[str, Any]  # an inline base, as it goes into cast.yaml
    speed: float = 1.0
    fx: dict[str, float] = field(default_factory=dict)
    file: str = ""  # relative to the role's folder

    def voice(self, role: str) -> voices.Voice:
        base = voices._base(CAST_PATH, f"role:{role}", self.base)
        fx = self.fx
        return voices.Voice(
            role,
            base,
            float(fx.get("pitch", 0.0)),
            float(fx.get("tempo", 1.0)),
            float(fx.get("hoarse", 0.0)),
            self.speed,
        )

    def presets(self) -> tuple[str, ...]:
        return tuple(self.base.get("presets") or ())

    def label(self) -> str:
        if self.base.get("engine") == voices.TTS_UK:
            return f"tts_uk {self.base['speaker']}"
        return "HolosTTS " + " + ".join(self.presets())


@dataclass
class Audition:
    role: str
    takes: list[Take]
    state: str = "pending"  # pending, picked
    message_id: int | None = None
    offered: list[str] = field(default_factory=list)  # pairs, speakers
    shown: int = 0  # the take on screen, from 0: one at a time (his word 2026-12-21)

    def to_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "state": self.state,
            "message_id": self.message_id,
            "offered": self.offered,
            "shown": self.shown,
            "takes": [vars(t) for t in self.takes],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Audition:
        takes = [Take(**t) for t in data.get("takes") or ()]
        got = cls(
            data["role"],
            takes,
            data.get("state", "pending"),
            data.get("message_id"),
            list(data.get("offered") or ()),
        )
        got.shown = int(data.get("shown") or 0)
        return got


# --- roles and the cast ------------------------------------------------------------------


def load_roles(root: Path) -> dict[str, Role]:
    path = root / ROLES_PATH
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    roles = {}
    for key, raw in (data.get("roles") or {}).items():
        raw = dict(raw or {})
        role = Role(key, **raw)
        if role.register not in REGISTERS:
            raise AuditionError(f"{path}: {key}: register must be one of {REGISTERS}")
        if role.speaker is not None and role.speaker not in voices.TTS_UK_SPEAKERS:
            raise AuditionError(f"{path}: {key}: unknown tts_uk speaker {role.speaker!r}")
        roles[key] = role
    return roles


def cast_data(root: Path) -> dict[str, Any]:
    return yaml.safe_load((root / CAST_PATH).read_text(encoding="utf-8")) or {}


def taken(root: Path) -> tuple[set[str], set[str]]:
    """Presets and tts_uk speakers some voice in the cast already uses."""
    data = cast_data(root)
    raws = list((data.get("bases") or {}).values())
    raws += [((r or {}).get("voice") or {}).get("base") for r in (data.get("roles") or {}).values()]
    presets, speakers = set(), set()
    for raw in raws:
        if not isinstance(raw, dict):
            continue
        presets.update(raw.get("presets") or ())
        if raw.get("engine") == voices.TTS_UK:
            speakers.add(raw["speaker"])
    return presets, speakers


# --- choosing the takes ------------------------------------------------------------------


def plan(
    roles: Iterable[Role],
    pitch: dict[str, float],
    used: set[str],
    takes: int = TAKES,
) -> dict[str, list[Take]]:
    """Up to `takes` takes per role. A role's tts_uk speaker is one take, unless the cast or an
    earlier take has it; the rest are HolosTTS mixes of two anonymous presets of the role's
    register. `used` holds the cast's presets (never offered), its speakers and every pair
    or speaker offered before (`pair_key`): no pair is offered twice, and the presets least
    offered in this run go first, so the roles sound apart (only 27 presets, T77)."""
    free = {p: f for p, f in pitch.items() if ANONYMOUS.fullmatch(p) and p not in used and f > 0}
    spent = set(used)
    count = dict.fromkeys(free, 0)
    out: dict[str, list[Take]] = {}
    for role in roles:
        got: list[Take] = []
        if role.speaker and role.speaker not in spent:
            spent.add(role.speaker)
            got.append(
                Take({"engine": voices.TTS_UK, "speaker": role.speaker}, role.speed, dict(role.fx))
            )
        n = 0
        while len(got) < takes:
            register = role.register
            if register == "any":
                register = ("male", "female")[n % 2]
            pair = _pair(free, register, spent, count)
            if pair is None:
                break
            spent.add(pair_key(pair))
            for p in pair:
                count[p] += 1
            got.append(Take({"presets": list(pair)}, role.speed, dict(role.fx)))
            n += 1
        out[role.id] = got
    return out


ANONYMOUS = re.compile(r"Speaker_\d+")  # a preset named after a person is never offered


def pair_key(pair: Iterable[str]) -> str:
    return "+".join(sorted(pair))


def _pair(
    free: dict[str, float], register: str, spent: set[str], count: dict[str, int]
) -> tuple[str, str] | None:
    """The best unoffered pair of `register`: presets least used in this run first, then
    `low` the deepest, `male` and `female` the two nearest in pitch."""
    if register == "female":
        pool = [p for p, f in free.items() if f >= MALE_BELOW]
    else:
        pool = [p for p, f in free.items() if f < MALE_BELOW]
    pairs = [
        (a, b) for a, b in itertools.combinations(sorted(pool), 2) if pair_key((a, b)) not in spent
    ]
    if not pairs:
        return None

    def score(pair: tuple[str, str]) -> tuple[float, ...]:
        a, b = pair
        uses = count[a] + count[b]
        if register == "low":
            return (uses, free[a] + free[b])
        return (uses, abs(free[a] - free[b]))

    return min(pairs, key=score)


# --- making the takes --------------------------------------------------------------------


def preset_pitch(root: Path, holos: Any, measure: Callable[[Path], float] | None = None) -> dict:
    """The median F0 of every HolosTTS preset, measured once into `work/audition/`."""
    path = root / PITCH_FILE
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    model, _, _ = holos._load()
    measure = measure or median_f0
    path.parent.mkdir(parents=True, exist_ok=True)
    out: dict[str, float] = {}
    tmp = path.parent / ".pitch.wav"
    for preset in sorted(model.voices):
        holos.say(PITCH_LINE, voices.Base(preset, presets=(preset,)), root, tmp)
        out[preset] = round(measure(tmp), 1)
    tmp.unlink(missing_ok=True)
    path.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return out


def median_f0(wav: Path) -> float:
    import librosa
    import numpy as np

    y, sr = librosa.load(wav, sr=16_000)
    f0, voiced, _ = librosa.pyin(y, fmin=60, fmax=450, sr=sr)
    got = f0[voiced]
    return float(np.median(got)) if got.size else 0.0


def folder(root: Path, role: str) -> Path:
    return root / WORK / role


def load(root: Path, role: str) -> Audition | None:
    path = folder(root, role) / "audition.yaml"
    if not path.is_file():
        return None
    return Audition.from_dict(yaml.safe_load(path.read_text(encoding="utf-8")))


def save(root: Path, audition: Audition) -> None:
    path = folder(root, audition.role) / "audition.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(yaml.safe_dump(audition.to_dict(), allow_unicode=True, sort_keys=False), "utf-8")
    tmp.replace(path)


def guest_pairs(root: Path) -> set[str]:
    """The mixes of the jar's guests (T81): never offered to a role."""
    from hivewood import guests

    return {pair_key(g.voice["base"].get("presets") or ()) for g in guests.load(root).values()}


def offered_all(root: Path) -> set[str]:
    """Every pair and speaker offered at any audition still open or picked."""
    out: set[str] = set()
    for path in (root / WORK).glob("*/audition.yaml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        out.update(data.get("offered") or ())
    return out


def make(
    root: Path,
    role_ids: list[str],
    engine: voices.Engines | None = None,
    pitch: dict[str, float] | None = None,
) -> list[Audition]:
    """The takes of each role into `work/audition/<role>/`, ready for the bot to send."""
    roles = load_roles(root)
    unknown = [r for r in role_ids if r not in roles]
    if unknown:
        raise AuditionError(f"unknown roles {unknown} (known: {sorted(roles)})")
    cast = cast_data(root)
    # a hero with no voice of its own (T80) is voiced by its role: auditioned like a role
    voiced = {h for h, raw in (cast.get("heroes") or {}).items() if (raw or {}).get("voice")}
    known = voiced | set(cast.get("roles") or ())
    engine = engine or voices.Engines()
    if pitch is None:
        pitch = preset_pitch(root, engine.get(voices.HOLOS))
    presets, speakers = taken(root)
    used = presets | speakers | offered_all(root) | guest_pairs(root)
    redo = {r: load(root, r) for r in role_ids}
    chosen = plan([roles[r] for r in role_ids], pitch, used)
    for role_id in role_ids:  # all checked before any take is made
        if role_id in known:
            raise AuditionError(f"{role_id} already has a voice in {CAST_PATH}")
        if not chosen[role_id]:
            raise AuditionError(f"{role_id}: no unused voice left to offer")
    out = []
    for role_id in role_ids:
        takes = chosen[role_id]
        where = folder(root, role_id)
        where.mkdir(parents=True, exist_ok=True)
        for old in where.glob("take-*.wav"):
            old.unlink()
        for n, take in enumerate(takes, 1):
            take.file = f"take-{n}.wav"
            voices.synthesize(
                roles[role_id].line, take.voice(role_id), where / take.file, root, engine
            )
        before = redo[role_id]
        offered = list(before.offered) if before else []
        offered += [str(t.base.get("speaker") or pair_key(t.presets())) for t in takes]
        audition = Audition(role_id, takes, offered=offered)
        save(root, audition)
        out.append(audition)
    return out


def make_apart(root: Path, role_ids: list[str]) -> None:
    """`make` in a spawned child, for the bot (T74: torch and the models go when it exits)."""
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor

    ctx = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=1, mp_context=ctx) as pool:
        pool.submit(_make, root.resolve(), role_ids).result()


def _make(root: Path, role_ids: list[str]) -> None:
    make(root, role_ids)


# --- the bot -----------------------------------------------------------------------------


def send(bot: BotController, audition: Audition) -> int:
    """One take at a time (his word 2026-12-21: three in a row played over each other): the
    take's audio with the question and its buttons: take it, or the next one."""
    from hivewood.telegram import question

    role = load_roles(bot.root)[audition.role]
    where = folder(bot.root, audition.role)
    n = audition.shown + 1
    take = audition.takes[audition.shown]
    mp3 = (where / take.file).with_suffix(".mp3")
    _mp3(where / take.file, mp3)
    total = len(audition.takes)
    text = question(
        f"🎙 {role.name}: варіант {n} з {total}.\n«{role.line}»",
        f"Береш цей голос для ролі {role.name}?",
    )
    buttons = [[("✅ Беру цей", f"{PICK}:{audition.role}.{n}")]]
    if n < total:
        buttons.append([("▶️ Наступний", f"{NEXT}:{audition.role}")])
    else:
        buttons.append([("🔁 Інші три", f"{MORE}:{audition.role}")])
        buttons.append([("⏮ Знову з першого", f"{FIRST}:{audition.role}")])
    audition.message_id = bot.telegram.send_audio(bot.owner_id, mp3, text, buttons=buttons)
    save(bot.root, audition)
    return audition.message_id


def send_next(bot: BotController) -> int | None:
    """One role at a time (his word 2026-12-21): the next made audition is sent only when
    none waits for his answer, in the order of `characters/audition.yaml`."""
    waiting = [load(bot.root, r) for r in load_roles(bot.root)]
    ready = [a for a in waiting if a is not None and a.state == "pending"]
    if any(a.message_id is not None for a in ready):
        return None
    return send(bot, ready[0]) if ready else None


def _mp3(wav: Path, mp3: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(wav),
            "-c:a",
            "libmp3lame",
            "-q:a",
            "3",
            str(mp3),
        ],
        check=True,
    )


def button(bot: BotController, action: str, key: str, message_id: int | None) -> str | None:
    """His tap at an audition: the answer for the button, None if it is not an audition's."""
    if action not in (PICK, MORE, NEXT, FIRST):
        return None
    role, _, number = key.partition(".")
    audition = load(bot.root, role)
    if audition is None or audition.state != "pending" or audition.message_id != message_id:
        return "Ця кнопка вже не активна."
    if message_id is not None:
        bot.telegram.remove_buttons(bot.owner_id, message_id)
    name = load_roles(bot.root)[role].name
    if action in (NEXT, FIRST):
        audition.shown = 0 if action == FIRST else min(audition.shown + 1, len(audition.takes) - 1)
        send(bot, audition)
        return "Слухай."
    if action == MORE:
        bot.telegram.send_message(bot.owner_id, f"🔁 {name}: роблю інші три голоси, кілька хвилин.")
        make_apart(bot.root, [role])
        fresh = load(bot.root, role)
        if fresh is None:
            raise AuditionError(f"{role}: no takes after a redo")
        send(bot, fresh)
        return "Роблю інші."
    n = int(number) if number.isdigit() else 0
    if not 1 <= n <= len(audition.takes):
        return "Ця кнопка вже не активна."
    pick(bot.root, audition, audition.takes[n - 1], name)
    bot.telegram.send_message(
        bot.owner_id, f"✅ {name}: голос {n} ({audition.takes[n - 1].label()}) записано в акторів."
    )
    send_next(bot)
    return "Голос обрано."


def pick(root: Path, audition: Audition, take: Take, name: str, commit: bool = True) -> None:
    """His take into `cast.yaml` `roles`, checked by `voices.load_voices`, then committed."""
    path = root / CAST_PATH
    text = path.read_text(encoding="utf-8")
    roles = dict(cast_data(root).get("roles") or {})
    voice: dict[str, Any] = {"base": dict(take.base), "speed": take.speed}
    if take.fx:
        voice["fx"] = dict(take.fx)
    roles[audition.role] = {"name": name, "voice": voice}
    new = write_roles(text, roles)
    path.write_text(new, encoding="utf-8")
    try:
        voices.load_voices(root)
    except voices.CastError:
        path.write_text(text, encoding="utf-8")
        raise
    audition.state = "picked"
    save(root, audition)
    if commit:
        rel = CAST_PATH.as_posix()
        with locks.REPO:
            subprocess.run(["git", "add", "--", rel], cwd=root, check=True, capture_output=True)
            subprocess.run(
                ["git", "commit", "--only", "-m", f"content: voice for {audition.role}", "--", rel],
                cwd=root,
                check=True,
                capture_output=True,
            )


def write_roles(text: str, roles: dict[str, Any]) -> str:
    """`cast.yaml` with its `roles` block (kept last, after `ROLES_MARK`) rewritten."""
    head = text.split(ROLES_MARK)[0].rstrip("\n")
    block = yaml.safe_dump(
        {"roles": roles}, allow_unicode=True, sort_keys=False, default_flow_style=None, width=100
    )
    return f"{head}\n\n{ROLES_MARK}\n{block}"
