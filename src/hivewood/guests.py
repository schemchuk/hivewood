"""Guest heroes and their jar (task T81, spec F36, his words 2026-12-21).

A script may bring in one guest the story needs (`guest:` in episode.yaml): a key, a name, who
it is, its look in words and in parts (a villager's build, hair, hat, beard and clothes from
fixed lists) and a voice hint. The guest is drawn from a villager of the drawn style (Степан's
build for a man, Одарка's for a woman) with new colours, a hat and a beard over the head, never
a photo face (T70); it moves on its villager's rig and gets a HolosTTS mix of two presets no
voice of the cast has as a pair.

Every guest goes into the jar (`characters/guests.yaml`, his word: "героїв-гостей колекціонуй
у якійсь банці"), its art into `art/drawn/guests/`, so any later reel may bring it back by its
key with the same look and voice. The jar is a part of the cast: the rig, the voices, the names
and the episode check read it. At most one guest per reel.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from hivewood import guest_art

JAR = Path("characters/guests.yaml")
ART = Path("art/drawn/guests")
HEROES_ART = Path("art/drawn/heroes")
# The villager art a guest is repainted from. Степан got a grey coverall and a moustache of his
# own (his word 2026-12-24); his old shirt and apron stay frozen as the base of his build.
BASE_ART = {"stepan": Path("art/drawn/bases"), "odarka": HEROES_ART}
VIEWS = ("front", "side", "back")
SUFFIX = {"front": "", "side": "-side", "back": "-back"}
KEY = re.compile(r"^[a-z][a-z0-9_]{1,23}$")
HEADER = (
    "# The jar of guest heroes (T81, spec F36, his word 2026-12-21: every guest is kept for\n"
    "# reuse). Written by the build when a script brings a guest in; a later script brings\n"
    "# one back by its key. Art: art/drawn/guests/<key>[-side|-back].svg, drawn from `build`'s\n"
    "# villager; `voice` is checked like every voice of characters/cast.yaml.\n"
)

# The villager each build is drawn from and moves like (its rig in characters/rig.drawn.yaml).
BUILDS = {"man": "stepan", "woman": "odarka"}
HATS = ("none", "straw", "cap", "kuchma", "kerchief")
BEARDS = ("none", "moustache", "beard")
# The face of a guest (his word 2026-12-21: guests must not share their villager's face).
# `plain` keeps the villager's own part; a jar guest from before faces wears all `plain`.
NOSES = ("plain", "button", "potato", "long", "hooked")
BROWS = ("plain", "bushy", "arched", "frown", "raised", "none")
EYES = ("plain", "small", "big", "sly")
MARKS = ("none", "freckles", "rosy", "wrinkles", "glasses", "mole")
# name -> (skin, its shade: the nose, the lines in the skin)
SKIN: dict[str, tuple[str, str]] = {
    "light": ("#e8b88a", "#c98e63"),  # the villagers' own
    "pale": ("#f3d3b4", "#d9a982"),
    "ruddy": ("#eca487", "#c9775c"),
    "tan": ("#c98f5e", "#a46c40"),
    "dark": ("#9a6640", "#74482a"),
}
FACE = ("skin", "nose", "brows", "eyes", "mark")
FACE_DEFAULT = {"skin": "light", "nose": "plain", "brows": "plain", "eyes": "plain", "mark": "none"}
# name -> (fill, shade)
COLOURS: dict[str, tuple[str, str]] = {
    "white": ("#f7f4ee", "#e6e2da"),
    "red": ("#b8343a", "#8e2329"),
    "blue": ("#3f63a8", "#2e4b82"),
    "navy": ("#2a3557", "#1d2540"),
    "green": ("#4f8a4a", "#3a6a37"),
    "yellow": ("#e0b83c", "#b8932a"),
    "orange": ("#d9792f", "#b05f22"),
    "brown": ("#7a4a2e", "#5c3720"),
    "black": ("#2b2b30", "#1e1e22"),
    "grey": ("#8d8f93", "#6e7074"),
    "purple": ("#7a4b8f", "#5c376c"),
    "pink": ("#e58aa6", "#c96e8a"),
}
HAIR: dict[str, tuple[str, str]] = {
    "black": ("#2a2420", "#1a1512"),
    "brown": ("#7a4f35", "#5c3a26"),
    "fair": ("#c9a865", "#a8884c"),
    "red": ("#b5552b", "#8c3f1e"),
    "grey": ("#b8b8b4", "#94948f"),
    "white": ("#ecebe6", "#c9c8c2"),
}
# What each part of a villager's art is painted with: colour -> (slot, shade). A guest paints
# every slot anew; the small things (tools, earrings) stay.
SLOTS: dict[str, dict[str, tuple[str, bool]]] = {
    "stepan": {
        "#e8b88a": ("skin", False),
        "#c98e63": ("skin", True),
        "#7a6548": ("hair", False),
        "#5c4c34": ("hair", True),
        "#f7f4ee": ("shirt", False),
        "#e6e2da": ("shirt", True),
        "#6f82a0": ("trim", False),
        "#8a5a3a": ("over", False),
        "#6e4528": ("over", True),
        "#2e3b3b": ("trousers", False),
        "#222c2c": ("trousers", True),
        "#273232": ("trousers", True),
        "#7a4a2e": ("boots", False),
        "#5c3720": ("boots", True),
        "#6a3f27": ("boots", True),
    },
    "odarka": {
        "#e8b88a": ("skin", False),
        "#c98e63": ("skin", True),
        "#7b4f35": ("hair", False),
        "#5e3a26": ("hair", True),
        "#f7f4ee": ("shirt", False),
        "#e6e2da": ("shirt", True),
        "#e58aa6": ("trim", False),
        "#d98aa0": ("trim", False),
        "#a07a56": ("over", False),
        "#7a5a3c": ("over", True),
        "#2b2b30": ("trousers", False),
        "#1e1e22": ("trousers", True),
        "#1f1f24": ("boots", False),
        "#3a3a40": ("boots", True),
    },
}
CLOTHES = ("shirt", "over", "trousers", "boots", "trim")
# A voice hint -> (audition register, speed, fx). The register picks the presets by their pitch.
VOICES: dict[str, tuple[str, float, dict[str, float]]] = {
    "low": ("low", 0.95, {"pitch": -1}),
    "male": ("male", 1.0, {}),
    "old_man": ("low", 0.9, {"hoarse": 0.3}),
    "female": ("female", 1.0, {}),
    "old_woman": ("female", 0.9, {"pitch": -1, "hoarse": 0.25}),
    "high": ("female", 1.05, {"pitch": 2}),
}
NEW_FIELDS = (
    "key",
    "name",
    "who",
    "look",
    "build",
    "hair",
    "hat",
    "beard",
    *FACE,
    *CLOTHES,
    "voice",
)
CHOICES: dict[str, tuple[str, ...]] = {
    "build": tuple(BUILDS),
    "hair": tuple(HAIR),
    "hat": HATS,
    "beard": BEARDS,
    "skin": tuple(SKIN),
    "nose": NOSES,
    "brows": BROWS,
    "eyes": EYES,
    "mark": MARKS,
    **{part: tuple(COLOURS) for part in CLOTHES},
    "voice": tuple(VOICES),
}


class GuestError(Exception):
    pass


@dataclass(frozen=True)
class Guest:
    key: str
    name: str
    who: str
    look: str
    build: str
    hair: str
    hat: str
    beard: str
    shirt: str
    over: str
    trousers: str
    boots: str
    trim: str
    hint: str
    voice: dict[str, Any]  # as in cast.yaml: {base: {presets: [...]}, speed, fx}
    since: str = ""  # the episode it came in with
    skin: str = "light"
    nose: str = "plain"
    brows: str = "plain"
    eyes: str = "plain"
    mark: str = "none"

    @property
    def base(self) -> str:
        """The villager the guest is drawn from and moves like."""
        return BUILDS[self.build]

    def svg(self, view: str = "front") -> str:
        return (ART / f"{self.key}{SUFFIX[view]}.svg").as_posix()

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"name": self.name, "who": self.who, "look": self.look}
        out |= {"since": self.since} if self.since else {}
        out |= {f: getattr(self, f) for f in ("build", "hair", "hat", "beard", *FACE, *CLOTHES)}
        return out | {"hint": self.hint, "voice": self.voice}


# --- the jar ---------------------------------------------------------------------------------


def load(root: Path) -> dict[str, Guest]:
    """Every guest in the jar, checked; an empty jar when the file is missing."""
    path = root / JAR
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise GuestError(f"{JAR}: not valid YAML ({e})") from e
    raw = data.get("guests") if isinstance(data, dict) else None
    if not raw:
        return {}
    if not isinstance(raw, dict):
        raise GuestError(f"{JAR}: guests must be a mapping of key -> guest")
    out = {}
    for key, entry in raw.items():
        spec = FACE_DEFAULT | dict(entry or {}) | {"key": key, "voice": (entry or {}).get("hint")}
        problems = spec_problems(spec)
        if problems:
            raise GuestError(f"{JAR}: guest {key}: " + "; ".join(problems))
        voice = (entry or {}).get("voice")
        if not isinstance(voice, dict) or not isinstance(voice.get("base"), dict):
            raise GuestError(f"{JAR}: guest {key}: voice.base must be a mapping (inline base)")
        out[key] = _guest(spec, voice, str(entry.get("since") or ""))
    return out


def _guest(spec: Mapping[str, Any], voice: dict[str, Any], since: str = "") -> Guest:
    return Guest(
        key=str(spec["key"]),
        name=str(spec["name"]).strip(),
        who=str(spec["who"]).strip(),
        look=str(spec["look"]).strip(),
        build=spec["build"],
        hair=spec["hair"],
        hat=spec["hat"],
        beard=spec["beard"],
        shirt=spec["shirt"],
        over=spec["over"],
        trousers=spec["trousers"],
        boots=spec["boots"],
        trim=spec["trim"],
        hint=spec["voice"],
        voice=voice,
        since=since,
        **{part: spec[part] for part in FACE},
    )


def save(root: Path, jar: dict[str, Guest]) -> Path:
    path = root / JAR
    path.parent.mkdir(parents=True, exist_ok=True)
    body = yaml.safe_dump(
        {"guests": {key: g.to_dict() for key, g in jar.items()}},
        allow_unicode=True,
        sort_keys=False,
        width=100,
    )
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def paths(root: Path) -> list[Path]:
    """The jar's files that exist, to commit with the episode that filled it."""
    jar = root / JAR
    art = sorted((root / ART).glob("*.svg")) if (root / ART).is_dir() else []
    return ([jar] if jar.is_file() else []) + art


# --- an episode's guest ----------------------------------------------------------------------


def spec_problems(spec: Any) -> list[str]:
    """What a new guest of a script lacks or has wrong; empty when it can be built."""
    if not isinstance(spec, dict):
        return ["a guest is one mapping (one guest per reel)"]
    out = []
    missing = [f for f in NEW_FIELDS if f not in spec or spec[f] in (None, "")]
    if missing:
        out.append(f"missing {', '.join(missing)}")
    key = spec.get("key")
    if key and (not isinstance(key, str) or not KEY.match(key)):
        out.append(f"key {key!r} must be a short latin slug like baba_paraska")
    for field_, allowed in CHOICES.items():
        value = spec.get(field_)
        if value not in (None, "") and value not in allowed:
            out.append(f"{field_} {value!r} is not one of {', '.join(allowed)}")
    return out


def episode_problems(
    episode: dict[str, Any], heroes: frozenset[str], jar: frozenset[str]
) -> tuple[list[str], str | None]:
    """The problems of an episode's `guest` and its lines' guests, and the key of a guest that
    is not in the jar yet (to be checked as a hero of this episode). Heroes of the cast are not
    guests; a jar guest comes back by its key (its look and voice are the jar's)."""
    errors: list[str] = []
    new = None
    guest = episode.get("guest")
    if guest is not None:
        key = guest.get("key") if isinstance(guest, dict) else None
        if isinstance(key, str) and key in jar:
            pass  # back from the jar
        elif isinstance(key, str) and (key in heroes or key == "narrator"):
            errors.append(f"guest: {key!r} is a hero of the cast, not a guest")
        else:
            errors += [f"guest: {p}" for p in spec_problems(guest)]
            if not errors:
                new = str(key)
    said = [
        ln["who"]
        for ln in episode.get("lines") or ()
        if isinstance(ln, dict) and isinstance(ln.get("who"), str)
    ]
    came = list(dict.fromkeys(w for w in said if w in jar or (new and w == new)))
    # the Sunday episode retells the week's reels as released (T68): their guests all come
    if len(came) > 1 and episode.get("format") != "long":
        errors.append(f"lines: guests {', '.join(came)}: at most one guest per reel (F36)")
    if isinstance(guest, dict) and not errors and guest.get("key") not in said:
        errors.append(f"guest: {guest.get('key')!r} never speaks; a guest has lines of its own")
    return errors, new


def collect(
    root: Path, episode: dict[str, Any], pitch: dict[str, float] | None = None
) -> Guest | None:
    """Put the episode's new guest into the jar: its art drawn, its voice mixed. A guest
    already in the jar is left as it is. Returns the guest, or None when there is none."""
    spec = episode.get("guest")
    if not isinstance(spec, dict):
        return None
    jar = load(root)
    key = spec.get("key")
    if key in jar:
        return jar[key]
    problems = spec_problems(spec)
    if problems:
        raise GuestError(f"guest: {'; '.join(problems)}")
    voice = mix_voice(root, str(spec["voice"]), pitch)
    guest = _guest(spec, voice, str(episode.get("id") or ""))
    draw(root, guest)
    jar[guest.key] = guest
    save(root, jar)
    from hivewood import voices

    try:
        voices.load_voices(root)  # no two voices on one base, checked with the cast
    except voices.CastError as e:
        del jar[guest.key]
        save(root, jar)
        raise GuestError(str(e)) from e
    return guest


# --- the voice -------------------------------------------------------------------------------


def mix_voice(root: Path, hint: str, pitch: dict[str, float] | None = None) -> dict[str, Any]:
    """A HolosTTS mix of two anonymous presets for a guest: never a preset of a hero's own base,
    never a pair some role or guest already has; the presets least used by them go first."""
    from hivewood import audition

    if hint not in VOICES:
        raise GuestError(f"voice hint {hint!r} is not one of {', '.join(VOICES)}")
    register, speed, fx = VOICES[hint]
    if pitch is None:
        file = root / audition.PITCH_FILE
        if not file.is_file():
            raise GuestError(f"{audition.PITCH_FILE} missing: run `hivewood audition` once")
        import json

        pitch = json.loads(file.read_text(encoding="utf-8"))
    cast = audition.cast_data(root)
    own = {
        p for raw in (cast.get("bases") or {}).values() for p in (raw or {}).get("presets") or ()
    }
    pairs = [
        ((r or {}).get("voice") or {}).get("base") or {} for r in (cast.get("roles") or {}).values()
    ]
    pairs += [g.voice.get("base") or {} for g in load(root).values()]
    spent, count = set(audition.offered_all(root)), {}  # never a pair offered to a role
    for base in pairs:
        presets = base.get("presets") or ()
        if presets:
            spent.add(audition.pair_key(presets))
        for p in presets:
            count[p] = count.get(p, 0) + 1
    free = {
        p: f for p, f in pitch.items() if audition.ANONYMOUS.fullmatch(p) and p not in own and f > 0
    }
    pair = audition._pair(free, register, spent, {p: count.get(p, 0) for p in free})
    if pair is None:
        raise GuestError(f"no unused {register} voice mix left for a guest")
    voice: dict[str, Any] = {"base": {"presets": list(pair)}, "speed": speed}
    return voice | ({"fx": dict(fx)} if fx else {})


def draw(root: Path, guest: Guest) -> list[Path]:
    """Write the guest's three views into `art/drawn/guests/`."""
    folder = root / ART
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for view in VIEWS:
        path = root / guest.svg(view)
        path.write_text(guest_art.art(root, guest, view), encoding="utf-8")
        out.append(path)
    return out


def prompt_block(root: Path) -> str:
    """What a script writer is told of guests: how to bring one in and who is in the jar."""
    jar = load(root)
    rows = [
        f"- `{g.key}`: {g.name}, {g.who} ({g.look}; came in {g.since or 'by hand'})"
        for g in jar.values()
    ]
    listed = "\n".join(rows) if rows else "(the jar is empty)"
    choices = "; ".join(f"`{k}`: {', '.join(v)}" for k, v in CHOICES.items())
    return (
        "Guests (spec F36): when the story needs someone outside the cast (a neighbour, a "
        "tax man, a granny from the next village), give the episode one `guest` and let it "
        "speak under its key; at most one guest per reel, and only when the story needs one. "
        "A guest is a villager drawn anew, never a real person. A guest of the jar below comes "
        "back with `guest: {key: <its key>}` and keeps its look and voice; a new one gives "
        "every field: `key` (short latin slug), `name` (how the show calls it), `who` (one "
        "line: who it is), `look` (its look in words), and the parts it is drawn with — "
        f"{choices}. Bring a guest of the jar back before inventing a new one when it fits.\n"
        f"The jar of guests:\n{listed}\n"
    )
