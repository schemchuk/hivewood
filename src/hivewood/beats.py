"""The episode as the director's `script/v1` (task T29).

The director (`schemchuk/director`) plans the shots of a reel from a `script/v1`: beats in
order, each with spoken lines and actions seen without words, the silent payoff marked.
The brain job `beats` answers only the shape: which lines go in which beat and what is seen
between them, taken from `hook`, `situation` and `loop`. The code builds the file:

- the text of every line is copied from `episode.yaml` word for word, never from the
  answer; line ids are `l<index>` from 0, the same as in `stats/v1`;
- every line is used once and in order, every hero is in the cast, the first beat is the
  hook and at least one action is the payoff; otherwise the answer goes back to the job
  (`Brain.ask_valid`, at most 2 rewrites).

The words of the world stay here: the director keeps nothing it is sent. When the
director's live clone is on this machine, `director_validate` checks the file with it.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import yaml

from hivewood.brain import Brain, Job
from hivewood.episode import NARRATOR, World, validate

CONTRACT = "script/v1"
CONTRACT_TIMED = "script/v1.1"  # lines carry `length_s` (director T15b)
TIMELINE = "timeline.json"
FILE = "script.v1.json"
OUT = Path("out")
CAST = Path("characters/cast.yaml")
STYLE = "lively-comedy"  # the director's style for the show (its `director styles`)
ASPECT = "9:16"
LANGUAGE = "uk"
CONTEXT_MAX = 2000

BEATS = Job("beats", timeout=5 * 60)

DIRECTOR_HOME = Path("~/.local/share/director")  # the live clone (director docs/consumers.md)


def _yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def names(root: Path) -> dict[str, str]:
    """Hero key -> the name the show uses (`characters/cast.yaml`)."""
    cast = _yaml(root / CAST)
    heroes = cast.get("heroes") or {}
    out = {key: str((hero or {}).get("name") or key) for key, hero in heroes.items()}
    from hivewood import guests

    for key, guest in guests.load(root).items():  # T81: the director sees how a guest looks
        out[key] = f"{guest.name} (гість: {guest.who}; {guest.look})"
    if NARRATOR in (cast.get("roles") or {}):
        out[NARRATOR] = NARRATOR_NOTE  # T78: heard, never drawn
    return out


# What the director is told of the narrator (T78): a voice over the picture, never in a frame;
# `off_screen` keeps him out of the picture all the same (`voice_over`).
NARRATOR_NOTE = (
    "Оповідач: голос за кадром, його ніколи не видно; у кадрі тим часом те, про що він каже"
    " (місце, герої)"
)


def voice_over(plan: dict[str, Any]) -> dict[str, Any]:
    """The plan with the narrator never drawn (T78): his frame entries `off_screen`, his moves
    dropped. The director is told so; this makes sure of it."""
    for shot in plan.get("shots") or ():
        for member in shot.get("frame") or ():
            if member.get("who") == NARRATOR:
                member["where"] = "off_screen"
        if shot.get("moves"):
            shot["moves"] = [m for m in shot["moves"] if m.get("who") != NARRATOR]
            if not shot["moves"]:
                del shot["moves"]
    return plan


def _lines(episode: dict[str, Any]) -> list[dict[str, Any]]:
    return list(episode.get("lines") or [])


def _marks(line: dict[str, Any]) -> str:
    """` [walks in first]`, ` [walks out after]`: the comings and goings (T58), so the job
    does not stage them again; the studio writes them as actions itself."""
    marks = [
        m for key, m in (("enter", "walks in first"), ("exit", "walks out after")) if line.get(key)
    ]
    return "".join(f" [{m}]" for m in marks)


def task(episode: dict[str, Any], cast: dict[str, str]) -> str:
    """What the job is told: the cast and the episode, lines numbered from 0."""
    heroes = "\n".join(f"- {key}: {name}" for key, name in cast.items())
    lines = "\n".join(
        f"{i}. {line['who']} ({line.get('action', 'talking')}){_marks(line)}:"
        f" {str(line['ua']).strip()}"
        for i, line in enumerate(_lines(episode))
    )
    parts = {
        "title": episode.get("title"),
        "scene": episode.get("scene"),
        "hook": episode.get("hook"),
        "situation": episode.get("situation"),
        "loop": episode.get("loop"),
    }
    body = yaml.safe_dump(parts, allow_unicode=True, sort_keys=False, width=100)
    note = f"\n\n{SHORT_NOTE}" if episode.get("short_of") else ""
    return f"Cast (keys):\n{heroes}\n\n---\n\nThe episode:\n{body}\nLines:\n{lines}{note}"


# A short version (T100) keeps the long one's `situation`: what its lines leave out stays out.
SHORT_NOTE = (
    "This is the short version of a longer episode, 20-30 s: only these lines are heard."
    " Take from `situation` only what these lines tell; at most two silent actions, the payoff"
    " among them, and nothing of the scenes left out."
)


def problems(answer: dict[str, Any], episode: dict[str, Any], heroes: set[str]) -> list[str]:
    """Everything wrong with the job's answer; empty when the file can be built."""
    found: list[str] = []
    beats = answer.get("beats") or []
    if not beats:
        return ["give at least one beat"]
    if beats[0].get("role") != "hook":
        found.append("the first beat must have role hook")
    used: list[int] = []
    payoffs = 0
    for n, beat in enumerate(beats, start=1):
        for event in beat.get("events") or ():
            if event.get("kind") == "line":
                if not isinstance(event.get("line"), int):
                    found.append(f"beat {n}: a line event needs `line`, the line's index")
                    continue
                used.append(event["line"])
                if "text" in event or "who" in event or event.get("payoff"):
                    found.append(f"beat {n}: a line event has only `line` and `delivery`")
            else:
                if not str(event.get("text") or "").strip():
                    found.append(f"beat {n}: an action needs `text`, what is seen")
                if "line" in event:
                    found.append(f"beat {n}: an action has no `line`")
                unknown = [w for w in event.get("who") or () if w not in heroes]
                if unknown:
                    found.append(f"beat {n}: unknown hero {', '.join(map(repr, unknown))}")
                payoffs += bool(event.get("payoff"))
    want = list(range(len(_lines(episode))))
    if used != want:
        missing = sorted(set(want) - set(used))
        repeated = sorted({i for i in used if used.count(i) > 1})
        extra = sorted(set(used) - set(want))
        why = []
        if missing:
            why.append(f"missing {missing}")
        if repeated:
            why.append(f"repeated {repeated}")
        if extra:
            why.append(f"no such line {extra}")
        if not why:
            why.append(f"out of order {used}")
        found.append(f"use every line once, in order {want}: {'; '.join(why)}")
    if not payoffs:
        found.append("mark the silent payoff action with payoff: true")
    return found


def timed(
    episode: dict[str, Any], timeline: dict[str, Any] | None
) -> tuple[dict[int, float], float] | None:
    """(seconds of each voiced line by index, the reel's seconds) from `timeline.json`, or
    None when there is none or it is stale (another number of lines or other words)."""
    if not timeline:
        return None
    lines, fps = timeline.get("lines") or [], timeline.get("fps")
    want = [str(line["ua"]).strip() for line in _lines(episode)]
    if not fps or [str(t.get("text", "")).strip() for t in lines] != want:
        return None
    lengths = {int(t["index"]): round((t["end"] - t["start"]) / fps, 2) for t in lines}
    return lengths, float(timeline["seconds"])


def build(
    answer: dict[str, Any],
    episode: dict[str, Any],
    cast: dict[str, str],
    place: str = "",
    timeline: dict[str, Any] | None = None,
    walking: bool = False,
) -> dict[str, Any]:
    """The `script/v1` document; line text from the episode, never from the answer.
    `place`: the scene's name in the show (`scenes/scenes.yaml`). With a fresh `timeline`
    (`out/<id>/timeline.json`), every line gets its voiced `length_s` and the target the
    voiced reel's length (`script/v1.1`)."""
    lines = _lines(episode)
    timing = timed(episode, timeline)
    beats, actions, seen = [], 0, []
    for n, beat in enumerate(answer["beats"], start=1):
        events: list[dict[str, Any]] = []
        for event in beat["events"]:
            if event["kind"] == "line":
                i = event["line"]
                line = lines[i]
                if line.get("enter") and line["who"] != NARRATOR:
                    actions += 1
                    events.append(_coming(actions, line["who"], cast, "enter"))
                    seen.append(line["who"])
                out: dict[str, Any] = {
                    "kind": "line",
                    "id": f"l{i}",
                    "speaker": line["who"],
                    "text": str(line["ua"]).strip(),
                }
                if str(event.get("delivery") or "").strip():
                    out["delivery"] = event["delivery"].strip()
                if timing is not None:
                    out["length_s"] = timing[0][i]
                seen.append(line["who"])
            else:
                actions += 1
                out = {"kind": "action", "id": f"a{actions}"}
                if event.get("who"):
                    out["who"] = list(event["who"])
                    seen += event["who"]
                out["text"] = event["text"].strip()
                if event.get("payoff"):
                    out["payoff"] = True
            events.append(out)
            ending = lines[event["line"]] if event["kind"] == "line" else {}
            if ending.get("exit") and ending["who"] != NARRATOR:
                actions += 1
                events.append(_coming(actions, lines[event["line"]]["who"], cast, "exit"))
        beats.append(
            {
                "id": f"b{n}",
                "role": beat["role"],
                "summary": beat["summary"].strip(),
                "events": events,
            }
        )
    order = list(dict.fromkeys(seen))
    length = timing[1] if timing is not None else float(episode["estimate_s"])
    return {
        "contract": CONTRACT if timing is None else CONTRACT_TIMED,
        "id": str(episode["id"]),
        "title": str(episode["title"]),
        "language": LANGUAGE,
        "style": STYLE,
        "target": {"length_s": length, "format": {"aspect": ASPECT}},
        "context": context(place or str(episode.get("scene", "")), walking),
        "cast": [{"id": key, "description": cast[key]} for key in order],
        "beats": beats,
    }


# What the director is asked for when the heroes walk (T55, T58): only the heroes the script
# brings in or sends off walk (`moves` walk with `from` and `to` for assets' `acts`), in the
# shot of that action; the others stand on their marks from the first frame. Never in step.
STAGING = (
    " Мізансцена як в ігровому кіно: хто є на місці від початку, той стоїть там з першого кадру"
    " і не ходить. Ходою (walk з from і to) рухаються лише ті, хто за сценарієм заходить чи йде"
    " геть (дії «заходить», «іде геть»), у кадрі цієї дії, кожен своїм боком. Ніколи всі разом."
)

COMING = {"enter": "{name} заходить.", "exit": "{name} іде геть."}


def _coming(n: int, who: str, cast: dict[str, str], kind: str) -> dict[str, Any]:
    """The seen action of a hero coming in or going off (T58), from the episode's marks."""
    return {
        "kind": "action",
        "id": f"a{n}",
        "who": [who],
        "text": COMING[kind].format(name=cast.get(who, who)),
    }


def context(place: str, walking: bool = False) -> str:
    """The world in a few words: the village, the place, a flat 2D cartoon; with `walking`
    (the drawn style) also that only the heroes the script brings in or sends off walk."""
    text = f"Плітківці, українське село. Місце: {place}. Мультфільм 2D, вертикальне відео."
    return (text + (STAGING if walking else ""))[:CONTEXT_MAX]


def write(brain: Brain, episode_path: Path, style: str | None = None) -> Path:
    """`out/<id>/script.v1.json` for one episode; raises ValueError on a bad episode. `style`
    is a pilot build's override of `characters/style.yaml`: the drawn heroes are asked to walk."""
    root = brain.root
    episode = yaml.safe_load(episode_path.read_text(encoding="utf-8"))
    world = World.load(root)
    bad = validate(episode, world)
    if bad:
        raise ValueError(f"{episode_path}: " + "; ".join(bad))
    cast = names(root)
    answer = brain.ask_valid(
        BEATS, task(episode, cast), lambda a: problems(a, episode, set(world.heroes))
    )
    from hivewood import scenes as scenes_mod
    from hivewood import style as style_mod

    chosen = style_mod.load(root, style)
    place = scenes_mod.scene_names(root, chosen.scenes == "drawn").get(episode.get("scene"))
    out = root / OUT / str(episode["id"])
    timeline = None
    if (out / TIMELINE).exists():
        timeline = json.loads((out / TIMELINE).read_text(encoding="utf-8"))
    doc = build(answer, episode, cast, str(place or ""), timeline, chosen.heroes == "drawn")
    path = out / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def director_home() -> Path:
    return Path(os.environ.get("DIRECTOR_HOME") or DIRECTOR_HOME).expanduser()


def director_validate(path: Path) -> tuple[bool, str] | None:
    """`director validate script <path>` from the live clone; None when it is not here."""
    home, uv = director_home(), shutil.which("uv")
    if uv is None or not (home / "pyproject.toml").exists():
        return None
    run = subprocess.run(
        [
            uv,
            "run",
            "--quiet",
            "--project",
            str(home),
            "director",
            "validate",
            "script",
            str(path.resolve()),
        ],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    return run.returncode == 0, (run.stdout + run.stderr).strip()


# --- the Sunday episode (T68) -----------------------------------------------------------

CONTRACT_LONG = "script/v1.3"  # `parts` (director T27)
STYLE_LONG = "lively-comedy-long"
REEL_PLAN = "shotplan.json"


def _readdress(
    beats: list[dict[str, Any]], k: int, start: int, lengths: dict[int, float] | None
) -> list[dict[str, Any]]:
    """A part's beats with ids unique in the long script: beats `p<k>b<n>`, actions
    `p<k>a<n>`, lines `l<start + their order>` (the long episode's indexes)."""
    out, line_n, action_n = [], 0, 0
    for n, beat in enumerate(beats, start=1):
        events = []
        for event in beat["events"]:
            event = dict(event)
            if event["kind"] == "line":
                i = start + line_n
                line_n += 1
                event["id"] = f"l{i}"
                event.pop("length_s", None)
                if lengths is not None and i in lengths:
                    event["length_s"] = lengths[i]
            else:
                action_n += 1
                event["id"] = f"p{k}a{action_n}"
            events.append(event)
        out.append({**beat, "id": f"p{k}b{n}", "events": events})
    return out


def _reel_files(root: Path, reel: str) -> tuple[Path, Path] | None:
    """The released reel's plan and script, when both are kept (`out/<reel>/`)."""
    out = root / OUT / reel
    plan, script = out / REEL_PLAN, out / FILE
    return (plan, script) if plan.is_file() and script.is_file() else None


def write_long(
    brain: Brain, episode_path: Path, style: str | None = None
) -> tuple[Path, list[tuple[Path, Path]]]:
    """`out/<id>/script.v1.json` of a long episode (`script/v1.3` with `parts`) and the reels'
    (plan, script) pairs for the director's `--reuse`. A moment keeps its reel's beats when its
    plan and script are kept; every other part gets the `beats` job on its own lines."""
    from hivewood import scenes as scenes_mod
    from hivewood import style as style_mod
    from hivewood import sunday

    root = brain.root
    episode = yaml.safe_load(episode_path.read_text(encoding="utf-8"))
    world = World.load(root)
    bad = validate(episode, world)
    if bad:
        raise ValueError(f"{episode_path}: " + "; ".join(bad))
    cast = names(root)
    chosen = style_mod.load(root, style)
    places = scenes_mod.scene_names(root, chosen.scenes == "drawn")
    out = root / OUT / str(episode["id"])
    timeline = None
    if (out / TIMELINE).exists():
        timeline = json.loads((out / TIMELINE).read_text(encoding="utf-8"))
    timing = timed(episode, timeline)
    lengths = timing[0] if timing else None
    all_beats: list[dict[str, Any]] = []
    doc_parts, reuse, seen = [], [], []
    for k, (part, lines) in enumerate(sunday.parts(episode), start=1):
        files = _reel_files(root, part["reel"]) if part.get("reel") else None
        if files is not None:
            reel_doc = json.loads(files[1].read_text(encoding="utf-8"))
            got = [e for b in reel_doc["beats"] for e in b["events"] if e["kind"] == "line"]
            if [(e["speaker"], e["text"]) for e in got] != [
                (ln["who"], str(ln["ua"]).strip()) for ln in lines
            ]:
                files = None  # the reel's script no longer matches its released lines
        if files is not None:
            beats = reel_doc["beats"]
            reuse.append(files)
        else:
            sub = {
                "id": episode["id"],
                "title": part["title"],
                "scene": part["scene"],
                "hook": part["title"],
                "situation": part.get("what", part["title"]),
                "loop": "",
                "estimate_s": 1,
                "lines": [
                    {k2: v for k2, v in ln.items() if k2 not in ("enter", "exit")} for ln in lines
                ],
            }
            answer = brain.ask_valid(
                BEATS, task(sub, cast), lambda a, s=sub: problems(a, s, set(world.heroes))
            )
            beats = build(answer, sub, cast)["beats"]
        part_beats = _readdress(beats, k, part["start"], lengths)
        all_beats += part_beats
        entry: dict[str, Any] = {
            "id": f"p{k}",
            "kind": part["kind"],
            "title": part["title"],
            "beats": [b["id"] for b in part_beats],
        }
        if files is not None:
            entry["reel"] = part["reel"]
        doc_parts.append(entry)
        for b in part_beats:
            for e in b["events"]:
                seen += [e["speaker"]] if e["kind"] == "line" else list(e.get("who") or ())
    used = list(dict.fromkeys(p["scene"] for p, _ in sunday.parts(episode)))
    where = ", ".join(str(places.get(s) or s) for s in used)
    length = timing[1] if timing else sunday.estimate(root, episode, {})
    doc = {
        "contract": CONTRACT_LONG,
        "id": str(episode["id"]),
        "title": str(episode["title"]),
        "language": LANGUAGE,
        "style": STYLE_LONG,
        "target": {"length_s": length, "format": {"aspect": ASPECT}},
        "context": context(where, chosen.heroes == "drawn"),
        "cast": [{"id": key, "description": cast[key]} for key in dict.fromkeys(seen)],
        "beats": all_beats,
        "parts": doc_parts,
    }
    path = out / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path, reuse


def places(script: dict[str, Any], episode: dict[str, Any]) -> dict[str, str]:
    """Beat id -> the scene id of its part (each shot is drawn in its part's place)."""
    from hivewood import sunday

    scenes = [p["scene"] for p, _ in sunday.parts(episode)]
    return {b: scenes[n] for n, part in enumerate(script["parts"]) for b in part["beats"]}
