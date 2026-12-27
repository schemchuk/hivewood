"""The video of a voiced and timed episode: through assembly; our own render when he says (T96).

The shared path (assembly ADR 010, `docs/consumers.md` part 5):

1. `hivewood beats` writes `out/<id>/script.v1.json` (script/v1.1, the brain's `beats` job);
2. the director's `direct` turns it into `out/<id>/shotplan.json`, keeping out what
   what assembly cannot render (`--avoid`, the director's vocabulary minus `assembly
   capabilities --json`, T52), planning any sound (T76), for a short version only those made
   for the long one (`--sounds`, T100), and, with the drawn style, only our
   movements (`--moves`: the rig file's, as far as assembly renders them, director T17);
3. `assembly sfx` makes the reel's sounds not made yet (T73, T75: all from ElevenLabs);
4. `hivewood assets` writes `out/<id>/assets.yaml` for that plan, and `melodies` adds its
   music bed of melodies made before (T103): no bed, no music, the build goes on; a plan sound
   that spells no id or was not made is taken out of its shot and named in the preview (T89);
5. `assembly render` writes `out/<id>/video.mp4` and its record `video.mp4.render.json`.

Any failure on that path is a `StageError` naming the stage; `make` tries the path once more
(T89; not when Claude itself is blocked), then returns it with no video: nothing else is
rendered without his consent (spec F39; the cycle asks him, `builds`). Our own
`hivewood render` runs only for `renderer="own"`: his tap, `--renderer own` typed by hand, or
`growth.yaml` `render: own`. The preview of a render he tapped for says why
(`out/<id>/render.fallback.txt`).
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

import yaml

from hivewood import outro

if TYPE_CHECKING:
    from hivewood.assembly import Capabilities

__all__ = [
    "AVOID_FIELDS",
    "FALLBACK",
    "StageError",
    "fallback_note",
    "make",
    "sounds_note",
    "through_assembly",
    "write_fallback_note",
]

log = logging.getLogger("hivewood.build")

OUT = Path("out")
PLAN = "shotplan.json"
VIDEO = "video.mp4"
RECORD = "video.mp4.render.json"  # assembly's record, next to the video
STAMP = "video.mp4.hash"  # our own render's cache stamp
FALLBACK = "render.fallback.txt"
MUTED = "sounds.note.txt"  # the plan's sounds the reel goes without (T89), for the preview
ASSEMBLY_TRIES = 2  # T89: a chance failure (a plan, the network) does not cost the reel assembly
# A shot field of the director's plan and the capabilities list that says what assembly renders.
AVOID_FIELDS = {
    "size": "sizes",
    "angle": "angles",
    "move": "moves",
    "transition": "transitions",
}
VOCABULARY = Path("schema/shotplan.v1.json")  # the director's: the values a shot may carry
DIRECT_TIMEOUT = 900  # seconds; `direct` asks the model up to three times
WAIT = 600  # seconds assembly waits for another render to finish
RENDER_TIMEOUT = 1500  # seconds for the whole `assembly render` call, wait included
LONG_DIRECT_TIMEOUT = 3600  # the Sunday episode (T68): a plan of 4-6 minutes in parts
LONG_RENDER_TIMEOUT = 7200
TAIL = 400  # characters of a reason kept
SOUNDS_ROOM = 280  # characters of the muted sounds' names in the preview (T82)


class StageError(Exception):
    """One stage of the assembly path failed: `stage` is beats, director, sounds, assets or
    assembly."""

    def __init__(self, stage: str, reason: str, blocked: str = "") -> None:
        self.stage = stage
        self.reason = " ".join(reason.split())[-TAIL:] or "no reason given"
        # T57: Claude is logged out or out of its limit: the line for Volodymyr, else empty
        self.blocked = blocked
        super().__init__(f"{stage}: {self.reason}")


def vocabulary(home: Path) -> dict[str, list[str]]:
    """The values the director's plan schema allows for each field of `AVOID_FIELDS`."""
    path = home / VOCABULARY
    try:
        shot = json.loads(path.read_text(encoding="utf-8"))["$defs"]["shot"]["properties"]
        return {field: list(shot[field]["enum"]) for field in AVOID_FIELDS}
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise StageError("director", f"{path}: no shot vocabulary ({type(e).__name__}: {e})") from e


def avoid_args(caps: Capabilities, vocab: dict[str, list[str]]) -> list[str]:
    """`field:v1,v2` for every field where the director knows values assembly does not render."""
    found = []
    for field, listing in AVOID_FIELDS.items():
        rendered = getattr(caps, listing)
        banned = [v for v in vocab[field] if v not in rendered]
        if banned:
            found.append(f"{field}:{','.join(banned)}")
    return found


def movement_ids(root: Path, style: str | None, caps: Capabilities) -> list[str]:
    """The movement ids to tell the director: with the drawn style, every move of a drawn hero
    in the rig file that assembly renders; with classic, none (`[]`). A drawn style that ends
    with no movement is a stage error naming what is missing."""
    from hivewood import heroes
    from hivewood import style as style_mod

    try:
        if style_mod.load(root, style).heroes != "drawn":
            return []
        rig = heroes.load(root, drawn=True)
    except (style_mod.StyleError, heroes.HeroError) as e:
        raise StageError("director", f"movements: {e}") from None
    owned = dict.fromkeys(m for hero in rig.heroes.values() for m in hero.poses)
    ids = [m for m in owned if m in caps.movements]
    if not ids:
        have = ", ".join(caps.movements) or "none (assembly older than its T13?)"
        raise StageError(
            "assembly",
            f"the drawn rig moves ({', '.join(owned)}) meet none of assembly's movements: {have}",
        )
    return ids


def director_command(
    home: Path,
    uv: str,
    script: Path,
    plan: Path,
    avoid: list[str],
    moves: list[str],
    style: str | None = None,
    reuse: list[tuple[Path, Path]] = (),  # type: ignore[assignment]
    sounds: Sequence[str] = (),
) -> list[str]:
    cmd = [uv, "run", "--quiet", "--project", str(home), "director", "direct", str(script)]
    if style:
        cmd += ["--style", style]
    for item in avoid:
        cmd += ["--avoid", item]
    if moves:
        cmd += ["--moves", ",".join(moves)]
    if sounds:
        cmd += ["--sounds", ",".join(sounds)]
    for reel_plan, reel_script in reuse:  # director T27: a moment keeps its reel's shots
        cmd += ["--reuse", str(reel_plan), str(reel_script)]
    return cmd + ["--out", str(plan)]


def direct(
    root: Path,
    script: Path,
    plan: Path,
    caps: Capabilities,
    style: str | None = None,
    director_style: str | None = None,
    reuse: list[tuple[Path, Path]] = (),  # type: ignore[assignment]
    sounds: Sequence[str] = (),
) -> None:
    """The director's `direct` from its live clone; StageError("director", ...) on failure.
    `sounds`: the only ones it may plan; none given, any."""
    from hivewood.beats import director_home

    home, uv = director_home(), shutil.which("uv")
    if uv is None:
        raise StageError("director", "uv is not on PATH")
    if not (home / "pyproject.toml").exists():
        raise StageError("director", f"no director clone at {home}")
    avoid = avoid_args(caps, vocabulary(home))
    moves = movement_ids(root, style, caps)
    plan.unlink(missing_ok=True)
    cmd = director_command(
        home,
        uv,
        script.resolve(),
        plan.resolve(),
        avoid,
        moves,
        director_style,
        [(p.resolve(), s.resolve()) for p, s in reuse],
        sounds,
    )
    wait = LONG_DIRECT_TIMEOUT if director_style else DIRECT_TIMEOUT
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=wait, check=False)
    except subprocess.TimeoutExpired:
        raise StageError("director", f"direct: no answer in {wait} s") from None
    except OSError as e:
        raise StageError("director", f"direct: {e}") from None
    if done.returncode != 0:
        said = done.stderr.strip() or done.stdout.strip()
        raise StageError("director", f"direct: exit {done.returncode}: {said}")
    if not plan.is_file():
        raise StageError("director", f"direct wrote no plan to {plan.name}")


def off_screen(plan: Path) -> None:
    """Rewrite the director's plan with the narrator never drawn (`beats.voice_over`)."""
    from hivewood.beats import voice_over

    doc = json.loads(plan.read_text(encoding="utf-8"))
    plan.write_text(json.dumps(voice_over(doc), ensure_ascii=False, indent=2) + "\n", "utf-8")


def watchable(plan: Path, script: Path) -> None:
    """Rewrite the director's plan so that the viewer sees who speaks (`staging.for_viewer`)."""
    from hivewood import staging

    doc = json.loads(plan.read_text(encoding="utf-8"))
    told = json.loads(script.read_text(encoding="utf-8"))
    fixed = staging.for_viewer(doc, told)
    plan.write_text(json.dumps(fixed, ensure_ascii=False, indent=2) + "\n", "utf-8")


def through_assembly(
    root: Path,
    episode_path: Path,
    brain: Callable[[], object] | None = None,
    assembly: Callable[[], object] | None = None,
    style: str | None = None,
) -> Path:
    """beats -> director -> assets -> assembly render; the video, or StageError. `style` is a
    pilot build's override of `characters/style.yaml` (T39)."""
    from hivewood import assets as assets_mod
    from hivewood import beats, eleven, leftover, melodies
    from hivewood.assembly import Assembly, AssemblyError

    episode_path = _episode_file(episode_path)  # beats reads the file, not the folder
    episode = yaml.safe_load(episode_path.read_text(encoding="utf-8"))
    out = root / OUT / str(episode["id"])
    video = out / VIDEO
    long = episode.get("format") == "long"  # the Sunday episode (T68)
    reuse: list[tuple[Path, Path]] = []

    try:
        if brain is None:
            from hivewood.brain import Brain

            made = Brain(root)
        else:
            made = brain()
        if long:
            script, reuse = beats.write_long(made, episode_path, style)  # type: ignore[arg-type]
        else:
            script = beats.write(made, episode_path, style)  # type: ignore[arg-type]
    except Exception as e:
        from brain.claude import ClaudeAuthError, ClaudeLimitError

        blocked = str(e) if isinstance(e, (ClaudeAuthError, ClaudeLimitError)) else ""
        raise StageError("beats", f"{type(e).__name__}: {e}", blocked) from None

    try:  # assembly first: its capabilities decide what the director may plan
        engine = (assembly or Assembly)()
        caps = engine.capabilities()  # type: ignore[attr-defined]
    except AssemblyError as e:
        raise StageError("assembly", str(e)) from None
    plan = out / PLAN
    if long:
        direct(root, script, plan, caps, style, beats.STYLE_LONG, reuse)
        place_shots(plan, script, episode)
    else:
        # T100: a short version plays the long one's sounds, already paid for
        of = episode.get("short_of")
        sounds = eleven.made_for(root, root / OUT / str(of) / PLAN) if of else []
        direct(root, script, plan, caps, style, sounds=sounds)
    off_screen(plan)  # the narrator is heard, never drawn (T78)
    watchable(plan, script)  # T98: no cropped bodies, no empty frames, the speaker is seen
    if not episode.get("short_of"):  # T100: a short version never buys a sound
        # T73, T75: every sound of the reel from ElevenLabs by its quota
        eleven_sounds(engine, root, plan, episode)
    muted = mute_unplayable(root, plan)  # T89: one lost sound never costs the reel assembly
    if muted:
        (out / MUTED).write_text(f"{muted}\n", encoding="utf-8")

    try:
        yaml_path, _ = assets_mod.write(root, episode_path, plan, style)
    except assets_mod.AssetsError as e:
        raise StageError("assets", "; ".join(e.problems)) from None
    except Exception as e:
        raise StageError("assets", f"{type(e).__name__}: {e}") from None
    if movement_ids(root, style, caps):  # the drawn style walks who comes and goes (T55, T58)
        movers = [
            ln["who"] for ln in episode.get("lines") or () if ln.get("enter") or ln.get("exit")
        ]
        plan_doc = json.loads(plan.read_text(encoding="utf-8"))
        unwalked = assets_mod.unwalked(plan_doc, list(dict.fromkeys(movers)))
        if unwalked:
            log.warning("%s: the plan never walks %s", episode["id"], ", ".join(unwalked))

    if episode.get("short_of"):  # T100: the long version's bed, never a second one
        melodies.share(root / OUT / str(episode["short_of"]), yaml_path)
    else:
        melodies.add(engine, root, plan, yaml_path, episode)  # T103: made melodies, or no music
        if not long:
            leftover.top_up(engine, root, plan, yaml_path)  # from what the month's end leaves

    # Our render's stamp must never vouch for assembly's video (or a half-written one).
    (out / STAMP).unlink(missing_ok=True)
    try:
        engine.run(  # type: ignore[attr-defined]
            "render",
            str(plan.resolve()),
            str(yaml_path.resolve()),
            "-o",
            str(video.resolve()),
            "--wait",
            str(WAIT),
            "--json",
            timeout=LONG_RENDER_TIMEOUT if long else RENDER_TIMEOUT,
        )
    except AssemblyError as e:
        raise StageError("assembly", failures(str(e)) or str(e)) from None
    if not video.is_file():
        raise StageError("assembly", f"render exited 0 but wrote no {VIDEO}")
    return video


def eleven_sounds(engine: object, root: Path, plan: Path, episode: dict) -> None:
    """Make every sound of the reel not made yet, by ElevenLabs (T73, T75); never raises."""
    from hivewood import eleven

    try:
        doc = json.loads(plan.read_text(encoding="utf-8"))
        sounds = list(eleven.needed(root, episode.get("lines") or [], doc).values())
    except (OSError, ValueError, KeyError, TypeError) as e:
        log.warning("ElevenLabs sounds skipped: %s", e)
        return
    eleven.make_sounds(engine, root, sounds)


def mute_unplayable(root: Path, plan: Path) -> str:
    """Take the shot sounds assembly could not play out of the plan (T89): assembly's check
    refuses a shot whose sound is missing, and one sound is not worth the reel's render. A text
    spells no id when it has no a-z or 0-9 (assembly's `sound_id`: Ukrainian words give ''), or
    ElevenLabs did not make it into `generated/sfx/`. Returns them by name; empty: all play."""
    from hivewood import eleven
    from hivewood.assets import sound_id

    try:
        doc = json.loads(plan.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise StageError("sounds", f"plan unreadable ({type(e).__name__}: {e})") from None
    no_id: dict[str, None] = {}
    unmade: dict[str, None] = {}
    for shot in doc.get("shots") or ():
        text = shot.get("sound")
        key = sound_id(text) if text else ""
        if not text or (key and eleven.made(root, key) is not None):
            continue
        if key:
            unmade[key] = None
        else:
            no_id[repr(text)] = None
        del shot["sound"]
    parts = [
        (head, list(names))
        for head, names in (
            ("not English words: ", no_id),
            ("ElevenLabs did not make: ", unmade),
        )
        if names
    ]
    if not parts:
        return ""
    plan.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for head, names in parts:  # the whole list in the log; the note must fit the preview
        log.warning("plan sounds left out, %s%s", head, ", ".join(names))
    room = SOUNDS_ROOM // len(parts)
    return "; ".join(_named(head, names, room) for head, names in parts)


def _named(head: str, names: list[str], room: int) -> str:
    """`head` and as many `names` as fit in `room` characters, then "+N more"."""
    said = head + names[0]
    for i, name in enumerate(names[1:], 1):
        if len(said) + len(name) + 2 > room:
            return f"{said} +{len(names) - i} more"
        said += ", " + name
    return said


def place_shots(plan: Path, script: Path, episode: dict) -> None:
    """Every shot of a long plan drawn in its part's scene (`place`, assembly T21): the
    reels' shots are kept as they were shot, so the code, not the director, says where."""
    from hivewood import beats

    doc = json.loads(plan.read_text(encoding="utf-8"))
    where = beats.places(json.loads(script.read_text(encoding="utf-8")), episode)
    for shot in doc.get("shots") or ():
        if shot.get("beat_id") in where:
            shot["place"] = where[shot["beat_id"]]
    plan.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


FAILURE = re.compile(r'"stage": "([^"]*)", "shot_id": "([^"]*)", "reason": "((?:[^"\\]|\\.)*)"')


def failures(said: str) -> str:
    """The failures of assembly's record in a failing run's output, short; empty if none."""
    found = [f"{stage}, shot {shot}: {reason}" for stage, shot, reason in FAILURE.findall(said)]
    return "; ".join(found)


def make(root: Path, episode_path: Path, *args, **kwargs) -> tuple[Path | None, StageError | None]:
    """The rendered video (`_render`) with the call to action after it (`outro`)."""
    video, failed = _render(root, episode_path, *args, **kwargs)
    if video is not None:
        outro.append(video, root / outro.CLIP)
    return video, failed


def _render(
    root: Path,
    episode_path: Path,
    renderer: str = "assembly",
    brain: Callable[[], object] | None = None,
    assembly: Callable[[], object] | None = None,
    own: Callable[[Path, Path], object] | None = None,
    style: str | None = None,
    place_engine: Callable[[str, list[Path], Path], Path] | None = None,
) -> tuple[Path | None, StageError | None]:
    """The episode's video, or no video and why assembly failed. `style` is a pilot build's
    `--style` (T39); it is never set by the daily cycle. A new place of the script is drawn
    first, alone (T85); a failed drawing gives the script its listed place."""
    from hivewood import new_place

    new_place.draw(root, episode_path, place_engine)
    episode = yaml.safe_load(_episode_file(episode_path).read_text(encoding="utf-8"))
    out = root / OUT / str(episode["id"])
    (out / FALLBACK).unlink(missing_ok=True)
    if renderer == "assembly":
        for left in reversed(range(ASSEMBLY_TRIES)):
            (out / MUTED).unlink(missing_ok=True)
            try:
                video = through_assembly(root, episode_path, brain, assembly, style)
                log.info("%s: rendered by assembly", episode["id"])
                return video, None
            except StageError as e:
                if left and not e.blocked:  # a blocked Claude answers the same a minute later
                    log.warning("%s: assembly path failed, one more try: %s", episode["id"], e)
                    continue
                log.warning("%s: assembly path failed, no video: %s", episode["id"], e)
                # A half-written or older video must not pass for this build.
                for name in (VIDEO, RECORD, STAMP):
                    (out / name).unlink(missing_ok=True)
                return None, e
    # Assembly's record would describe a video that is not this one.
    (out / RECORD).unlink(missing_ok=True)
    if own is None:
        from hivewood.render import run as own_render

        # its stamp is gone whenever assembly wrote the video
        own_render(episode_path, root, style_override=style)
    else:
        own(episode_path, root)
    return out / VIDEO, None


def write_fallback_note(root: Path, episode_id: str, reason: str) -> None:
    """Why the preview's video is our render: assembly's failure he answered with a tap."""
    out = root / OUT / episode_id
    out.mkdir(parents=True, exist_ok=True)
    (out / FALLBACK).write_text(f"{reason}\n", encoding="utf-8")


def fallback_note(root: Path, episode_id: str) -> str:
    """The line for the preview of our own render he asked for; empty otherwise."""
    path = root / OUT / episode_id / FALLBACK
    if not path.is_file():
        return ""
    reason = path.read_text(encoding="utf-8").strip()
    return f"⚠️ Запасна збірка за твоєю кнопкою: assembly не зібрав відео ({reason[:300]})."


def sounds_note(root: Path, episode_id: str) -> str:
    """The preview's line about plan sounds the reel goes without (T89); empty when all play."""
    path = root / OUT / episode_id / MUTED
    if not path.is_file():
        return ""
    return f"🔇 Частина кадрів без звуку ({path.read_text(encoding='utf-8').strip()})."


def _episode_file(episode_path: Path) -> Path:
    from hivewood.episode import episode_file

    return episode_file(episode_path)
