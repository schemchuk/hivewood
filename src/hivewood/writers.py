"""Brain jobs: ideas, script, review, rework (ADR 003 decision 2, task T06).

Each job is one `claude -p` run through `hivewood.brain.Brain`. The code, not the model,
gives every job the parts of the docs it needs (spec section 3 and the content rules, the
virality model, the cast), so a job never has to read files, and the code checks every
answer:

- `ideas`: 3 ideas from a research snapshot, each naming its snapshot item and its heroes,
  picked by the story from the whole cast (spec F37, his word 2026-12-23), at most
  `cast.max_on_stage` of `growth.yaml` (the stage); a script and a rework hold the same limit;
- `script` and `rework`: an episode that passes `hivewood validate` and the flavour rules
  (his words and the folk library, never мат, no strong word in the first seconds);
- `review`: one verdict per content rule C1-C6 and per virality item V1-V7. The total and
  pass or fail are counted here from the weights and the bar in `growth.yaml`, and the local
  word checks overrule the model on C2.

The levers in `growth.yaml` (T26) reach the jobs too: the virality model is shown with its
weights and bar filled in from there, and the producer's briefs, hero lean, length and
hashtag count go into the ideas, script and rework tasks only when set.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

import yaml
from brain import flavour
from brain.flavour import FOLK, Line

from hivewood import growth, guests, melodies, new_place, places, short, week
from hivewood.brain import Brain, Job
from hivewood.episode import EPISODE_FILE, NARRATOR, World, narration, validate

SPEC = Path("docs/01-spec.md")
MODEL = Path("docs/virality-model.md")
CAST = Path("characters/cast.yaml")
EPISODES = Path("episodes")
REVIEW_FILE = "review.yaml"

IDEAS = Job("ideas", timeout=5 * 60)
SCRIPT = Job("script", voice=True)
REWORK = Job("rework", voice=True)
NOTE = Job("note", timeout=5 * 60)
REVIEW = Job("review", timeout=5 * 60)

RULES = ("C1", "C2", "C3", "C4", "C5", "C6")
# The versioned flow criterion of the review prompt (T50, spec F30): connected speech, marked
# 0-2 beside the virality items. It does not change the total, the bar or a single line.
FLOW_RUBRIC = "flow/2"  # flow/2 (T79, F33): also whether a viewer with no context follows
# Folk in heroes' lines (brain T17, the code is `brain.flavour` since T18). Heroes improvise
# (T79, spec F33): no his/folk shares, only his hero's few lines on his words, the edge limit
# and мат; the numbers come from `characters/flavour.yaml`, these are defaults.
FLAVOUR_FILE = Path("characters/flavour.yaml")


@dataclass(frozen=True)
class Rules(flavour.Rules):
    """`brain.flavour.Rules` with Hivewood's seasoning: the shares are not counted, his hero
    says at least `hero_his_min` lines built on his words when he speaks in a reel."""

    hero_his_min: int = 1


FLAVOUR = Rules(hero="opanas", edge_max=2)
FLAVOUR_KEYS = ("hero", "hero_his_min", "edge_max")
PICK = flavour.Pick()  # ~80 folk items per script or rework run, not the whole library
# Folk words on the edge of a foul (spec C2): allowed in a scene, never in its first seconds.
STRONG = re.compile(
    r"\b(?:с|в|по|за|об)?(?:срак|сра[влт]|срач|пісят|пісял|сц[яиу]|цюн|пуц|"
    r"цицьк|курв|вкурв|скурв)|\bдуп(?:а|у|і|ою|ці|ка)\b",
    re.IGNORECASE,
)


# --- what every job is told -----------------------------------------------------------


def section(text: str, start: str, end: str) -> str:
    """The lines from the heading `start` up to (not including) the heading `end`."""
    at = text.index(start)
    stop = text.index(end, at)
    return text[at:stop].strip()


def show(root: Path) -> str:
    """Spec section 3 (format, heroes, world, mix) and section 6 (content rules)."""
    spec = (root / SPEC).read_text(encoding="utf-8")
    return (
        section(spec, "## 3. The show", "## 4.")
        + "\n\n"
        + section(spec, "## 6. Content rules", "## 7.")
    )


ROW = re.compile(r"^(\| (V\d) \| [^|]+\| )(\d+)( \|)", re.M)
BAR = re.compile(r"(scores \*\*)(\d+)( or more\*\*)")


def model(root: Path) -> str:
    """Sections 1-3 of the virality model, its weights and bar as `growth.yaml` sets them."""
    text = section((root / MODEL).read_text(encoding="utf-8"), "## 1.", "## 4.")
    weight, bar = weights(root)
    if len(ROW.findall(text)) != len(weight) or BAR.search(text) is None:
        raise ValueError(f"{MODEL}: no weights table or no bar")
    text = ROW.sub(lambda m: f"{m[1]}{weight[m[2]]}{m[4]}", text)
    return BAR.sub(lambda m: f"{m[1]}{bar}{m[3]}", text)


def weights(root: Path) -> tuple[dict[str, int], int]:
    """(weight of each item V1..V7, the bar) from `growth.yaml` (T26)."""
    levers = growth.load(root)
    return dict(levers.weights), levers.bar


# T76: any sound at all; ElevenLabs makes it for the reel (no list to pick from).
SFX_NOTE = (
    'Sound effects (`sfx`): any sound at all, a few words in English, e.g. "door slams",\n'
    '"a rooster crows", "a crayfish whistles on a hill"; it is made for the reel.\n'
)


def world_block(root: Path) -> str:
    cast = (root / CAST).read_text(encoding="utf-8")
    # Only the scene keys and names: the image rights (T33) are no business of the writer.
    from hivewood import scenes as scenes_mod
    from hivewood import style as style_mod

    scenes_map = scenes_mod.scene_names(root, style_mod.load(root).scenes == "drawn")
    scenes = yaml.safe_dump({"scenes": scenes_map}, allow_unicode=True, sort_keys=False)
    return (
        f"Cast (`who` keys, poses):\n{cast}\n{hero_poses_block(root)}"
        f"Scenes (`scene` keys):\n{scenes}\n"
        f"{SFX_NOTE}"
    )


def hero_poses_block(root: Path) -> str:
    """The poses each hero's rig can take (T64): a line's `action` is one of its own hero's.
    The cast lists every pose, but a drawn hero may lack some (Гнідко cannot shrug)."""
    from hivewood import episode as episode_mod

    cast_poses = (yaml.safe_load((root / CAST).read_text(encoding="utf-8")) or {}).get("poses")
    rig = episode_mod.rig_poses(root)
    if not rig or not cast_poses:
        return ""
    rows = [f"- {key}: {', '.join(p for p in cast_poses if p in can)}" for key, can in rig.items()]
    return (
        "Poses each hero can take (a line's `action` is one of its own hero's, nothing else):\n"
        + "\n".join(rows)
        + "\n\n"
    )


def recent_titles(root: Path, limit: int = 30) -> list[str]:
    titles = []
    for path in sorted((root / EPISODES).glob(f"*/{EPISODE_FILE}"))[-limit:]:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        titles.append(f"{data.get('id')}: {data.get('title')}")
    return titles


def _task(*parts: str) -> str:
    return "\n\n---\n\n".join(p.strip() for p in parts if p.strip())


# --- ideas ------------------------------------------------------------------------------


def ideas(brain: Brain, snapshot: Path, moment: week.Today | None = None) -> list[dict[str, Any]]:
    """Three ideas from one research snapshot, each naming its item and its heroes; with the
    day's `moment` of the week's plan (T67) each tells it and carries its `week`, `moment`."""
    root = brain.root.resolve()
    snapshot = (snapshot if snapshot.is_absolute() else root / snapshot).resolve()
    snap = yaml.safe_load(snapshot.read_text(encoding="utf-8")) or {}
    items = {str(i.get("id")) for i in snap.get("items") or () if isinstance(i, dict)}
    heroes = World.load(root).heroes
    recent = "\n".join(recent_titles(root)) or "(none yet)"
    levers = growth.load(root, set(heroes))
    stage = levers.stage

    def check(answer: dict[str, Any]) -> list[str]:
        problems = []
        for n, idea in enumerate(answer["ideas"], start=1):
            if idea["source"] not in items:
                problems.append(f"idea {n}: source {idea['source']!r} is not a snapshot item id")
            for who in idea["heroes"]:
                if who not in heroes:
                    problems.append(f"idea {n}: unknown hero {who!r}")
            problems += stage.problems(idea["heroes"], f"idea {n}")
        return problems

    task = _task(
        show(root),
        model(root),
        world_block(root),
        f"Episodes already made (do not repeat their situations):\n{recent}",
        stage.note(),
        levers.ideas_note(),
        moment.note() if moment else "",
        f"Research snapshot `{snapshot.name}`:\n{snapshot.read_text(encoding='utf-8')}",
    )
    found = brain.ask_valid(IDEAS, task, check)["ideas"]
    tag = moment.tag() if moment else {}
    return [idea | {"snapshot": snapshot.relative_to(root).as_posix()} | tag for idea in found]


# --- script and rework ------------------------------------------------------------------


def rules(root: Path) -> Rules:
    """The seasoning of this repo (`characters/flavour.yaml`); unknown keys refused."""
    path = root / FLAVOUR_FILE
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        return FLAVOUR
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping")
    unknown = sorted(set(data) - set(FLAVOUR_KEYS))
    if unknown:
        raise ValueError(f"{path}: unknown keys {unknown} (shares are gone since T79)")
    got = Rules(**{f.name: getattr(FLAVOUR, f.name) for f in fields(Rules)} | data)
    if got.hero_his_min < 0 or got.edge_max < 0:
        raise ValueError(f"{path}: hero_his_min and edge_max must not be negative")
    return got


def shares_note(rules: Rules) -> str:
    """The prompt part with the seasoning, so the model aims at what the code counts."""
    return (
        "Seasoning (counted in code): the story comes first, every line serves it; a saying "
        f"goes in only where it fits. {rules.hero} speaks for Volodymyr: when he is in the "
        f"episode, at least {rules.hero_his_min} of his lines is built on his words "
        "(`flavour: his`). Every other hero speaks freely: plain lines, or a flavoured one "
        f"where it fits, with no share to meet. At most {rules.edge_max} lines of edge лайка "
        "(rude: edge) per episode."
    )


def flavour_problems(
    episode: dict[str, Any],
    items: flavour.Folk | None,
    rules: Rules = FLAVOUR,
    hero_his: bool = True,
) -> list[str]:
    """His words and the folk library in heroes' lines (`brain.flavour`: sources, мат, the
    edge limit) and his hero's lines on his words (T79, unless `hero_his` is off: the new
    lines of a Sunday episode, whose moments keep his), plus spec C2: no strong word in the
    hook or the first line."""
    lines = episode.get("lines") or []
    marks = [Line(str(ln.get("who", "")), _mark(ln.get("flavour"))) for ln in lines]
    texts = [("title", str(episode.get("title", ""))), ("hook", str(episode.get("hook", "")))]
    texts += [(f"lines[{n}].ua", str(ln.get("ua", ""))) for n, ln in enumerate(lines, 1)]
    problems = flavour.check(marks, texts, items, rules, shares=False)
    hero = [m for m in marks if m.who == rules.hero]
    his = sum(1 for m in hero if m.flavour == flavour.HIS)
    if hero_his and hero and his < rules.hero_his_min:
        problems.append(
            f"flavour: {rules.hero} (his hero) has {his} lines built on his words, needs at "
            f"least {rules.hero_his_min} (`flavour: his`)"
        )
    first = [str(episode.get("hook", ""))] + [str(line.get("ua", "")) for line in lines[:1]]
    if any(STRONG.search(t) for t in first):
        problems.append("no strong words in the hook or the first line (C2)")
    return problems


# Who is whose (spec 3.2, his word 2026-12-15): Опанас is Одарка's husband, Степан their кум.
# Nobody else is anybody's кум, so no other hero says "куме", "кумо" or "куми".
# A кум who calls someone "куме" / "кумо" names him in the same line (his word 2026-12-18:
# in 019 Одарка's bare "куме" read as said to the чорт): Опанас and Одарка name Степан only,
# Степан names Опанас ("куме") or Одарка ("кумо").
KUMY = frozenset({"opanas", "stepan", "odarka"})
KUM = re.compile(r"\bкум(?:е|о|а|и|у|ів|ові|ом|ою|ам|ами|ах|онько|асю|цю)?\b", re.IGNORECASE)
CALL_HIM = re.compile(r"\bкум(?:е|очку)\b", re.IGNORECASE)
CALL_HER = re.compile(r"\bкум(?:о|асю|цю)\b", re.IGNORECASE)
CALL_ANY = re.compile(r"\bкумонько\b", re.IGNORECASE)
NAME = {
    "opanas": re.compile(r"\bОпанас", re.IGNORECASE),
    "stepan": re.compile(r"\bСтепан", re.IGNORECASE),
    "odarka": re.compile(r"\bОдар", re.IGNORECASE),
}
# whom each кум may call кум / кума: (his кум, his кума)
KUM_OF = {"opanas": ("stepan", None), "odarka": ("stepan", None), "stepan": ("opanas", "odarka")}


def _kum_call(who: str, ua: str) -> str | None:
    """What is wrong with how a кум calls someone кум in one line, or None."""
    him, her = KUM_OF[who]
    calls = []
    if CALL_HIM.search(ua):
        calls.append(him)
    if CALL_HER.search(ua):
        calls.append(her)
    if CALL_ANY.search(ua):
        calls.append(him if not her or not NAME[her].search(ua) else her)
    for kum in calls:
        if kum is None:
            return f"{who} has no кума, so never says кумо; only Степан is their кум"
        if not NAME[kum].search(ua):
            return (
                f"{who} calls someone кум without the name: say «{_vocative(kum)}» "
                "in the same line, so no one takes it as said to the чорт or another hero"
            )
    return None


def _vocative(who: str) -> str:
    return {"opanas": "куме Опанасе", "stepan": "куме Степане", "odarka": "кумо Одарко"}[who]


def kin_problems(episode: dict[str, Any]) -> list[str]:
    """Lines where someone is called кум who is not (spec 3.2)."""
    out = []
    for n, line in enumerate(episode.get("lines") or (), 1):
        if not isinstance(line, dict):
            continue
        who, ua = str(line.get("who", "")), str(line.get("ua", ""))
        if who == NARRATOR:
            continue  # he tells of them ("кум Степан"), he calls nobody (T78)
        if who not in KUMY:
            if KUM.search(ua):
                out.append(
                    f"lines[{n}].ua: {who} is nobody's кум, so never says кум/куме/кумо; "
                    "use the hero's name (spec 3.2)"
                )
        elif wrong := _kum_call(who, ua):
            out.append(f"lines[{n}].ua: {wrong} (spec 3.2)")
    return out


def _mark(value: Any) -> str | None:
    return None if value is None else str(value)


# The moment of the week's plan an episode tells (T67): carried from the idea, kept by a rework.
MOMENT_KEYS = ("week", "moment")


def _episode(
    answer: dict[str, Any],
    ep_id: str,
    date: dt.date,
    source: str,
    tag: dict[str, Any] | None = None,
    two: bool = True,
) -> dict[str, Any]:
    """`two`: the reel has a short version (T100); reels short themselves need none, though
    the prompt always asks the writer to mark one."""
    head = {"id": ep_id, "title": answer["title"], "date": date, "source": source} | (tag or {})
    marked = short.numbered(answer)  # T100: its lines for YouTube, by number
    drop = {"title", *MOMENT_KEYS} | (set() if two else {short.KEY})
    rest = {k: v for k, v in marked.items() if k not in drop}
    return head | rest


def _write(root: Path, episode: dict[str, Any]) -> Path:
    path = root / EPISODES / episode["id"] / EPISODE_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(episode, allow_unicode=True, sort_keys=False), "utf-8")
    return path


def _write_job(
    brain: Brain,
    job: Job,
    task: str,
    ep_id: str,
    date: dt.date,
    source: str,
    keep: tuple[str, ...] = (),
    tag: dict[str, Any] | None = None,
) -> Path:
    root = brain.root
    world = World.load(root)
    items = flavour.load(brain.data)  # every answer is checked against the whole library
    sent = flavour.pick(items or {}, task, ep_id, keep, PICK)
    numbers = rules(root)
    levers = growth.load(root, set(world.heroes))
    two = short.needed(levers.min_s)

    def check(answer: dict[str, Any]) -> list[str]:
        episode = _episode(answer, ep_id, date, source, tag, two)
        return (
            validate(episode, world)
            + (narration(episode.get("lines")) if world.narrator else [])
            + flavour_problems(episode, items, numbers)
            + kin_problems(episode)
            + growth.hashtag_problems(str(episode.get("post", "")), levers.hashtags)
            + levers.stage.problems(_who(episode), "lines")
            + places.problems(root, episode)
            + _instead(root, episode)
            + _guest_voice(root, episode, world)
            + _length(episode, levers)
            + (short.script_problems(episode) if two else [])
        )

    folk = flavour.block(sent) + "\n\n" + shares_note(numbers)
    notes = (levers.stage.note(), places.note(root, ep_id), levers.script_note())
    aims = "\n\n".join(a for a in notes if a)
    world_text = world_block(root) + "\n" + guests.prompt_block(root)
    if world.drawn:  # a new place is drawn only in the drawn style (T85)
        world_text += "\n" + new_place.prompt_block()
    world_text += "\n" + melodies.prompt_block(root)  # T103: once there is more than one mood
    answer = brain.ask_valid(job, _task(show(root), world_text, folk, task, aims), check)
    episode = _episode(answer, ep_id, date, source, tag, two)
    guests.collect(root, episode)  # a new guest goes into the jar for good (T81, his word)
    return _write(root, episode)


def _length(episode: dict[str, Any], levers: growth.Growth) -> list[str]:
    """A script is written to length from the start (T90), so nothing is cut after."""
    from hivewood import outro
    from hivewood.timing import SHOT_ROOM, estimate

    seconds, top = estimate(episode.get("lines") or []), levers.max_s - SHOT_ROOM - outro.SECONDS
    if levers.min_s <= seconds <= top:
        return []
    return [f"length: the lines take about {seconds:.0f} s, need {levers.min_s:g}-{top:g} s"]


def _instead(root: Path, episode: dict[str, Any]) -> list[str]:
    """The place a new place falls back to (T85) rotates like any scene (T84)."""
    spec = episode.get("new_place")
    if not isinstance(spec, dict) or not isinstance(spec.get("instead"), str):
        return []
    found = places.problems(root, episode | {"scene": spec["instead"]})
    return [f"new_place: instead: {p}" for p in found]


def _guest_voice(root: Path, episode: dict[str, Any], world: World) -> list[str]:
    """A new guest (T81) is asked for its voice before the script is taken: no voice mix left
    goes back to the model (bring a guest of the jar back, or none), not into a lost day."""
    spec = episode.get("guest")
    if not isinstance(spec, dict) or spec.get("key") in world.guests or guests.spec_problems(spec):
        return []
    try:
        guests.mix_voice(root, str(spec["voice"]))
    except guests.GuestError as e:
        return [f"guest: {e}; bring back a guest of the jar or none"]
    return []


def _who(episode: dict[str, Any]) -> list[str]:
    """The heroes who speak; the off-screen narrator (T78) is nobody on stage."""
    said = [str(ln.get("who", "")) for ln in episode.get("lines") or () if isinstance(ln, dict)]
    return [who for who in said if who != NARRATOR]


def script(brain: Brain, idea: dict[str, Any], ep_id: str, date: dt.date) -> Path:
    """One idea into `episodes/<id>/episode.yaml`, valid and with checked flavour; the
    heroes are the story's, at most the stage's (spec F37)."""
    source = f"{idea.get('snapshot', 'research')}#{idea['source']}"
    task = f"The idea to write:\n{json.dumps(idea, ensure_ascii=False, indent=2)}"
    return _write_job(brain, SCRIPT, task, ep_id, date, source, tag=_tag(idea))


def about_picture(brain: Brain, note: str) -> bool:
    """His reject note asks nothing of the script, only of the picture (T98)."""
    answer = brain.ask_valid(NOTE, f"His note:\n{note}", lambda _: [])
    return bool(answer["picture_only"])


def rework(brain: Brain, episode_path: Path, note: str) -> Path:
    """The episode rewritten after a reject note or a failed review; same id and source."""
    old = yaml.safe_load(episode_path.read_text(encoding="utf-8"))
    task = _task(
        f"The episode to rework:\n{yaml.safe_dump(old, allow_unicode=True, sort_keys=False)}",
        f"What to change:\n{note}",
    )
    date = old["date"] if isinstance(old.get("date"), dt.date) else dt.date.today()
    used = tuple(
        str(line["flavour"]).removeprefix(FOLK)
        for line in old.get("lines") or ()
        if str(line.get("flavour", "")).startswith(FOLK)
    )
    return _write_job(brain, REWORK, task, old["id"], date, str(old["source"]), used, _tag(old))


def _tag(data: dict[str, Any]) -> dict[str, Any]:
    return {k: data[k] for k in MOMENT_KEYS if data.get(k) is not None}


# --- review -----------------------------------------------------------------------------


def review(brain: Brain, episode_path: Path) -> dict[str, Any]:
    """The verdict on one episode, also saved as `review.yaml` next to it."""
    root = brain.root
    weight, bar = weights(root)
    text = episode_path.read_text(encoding="utf-8")

    def check(answer: dict[str, Any]) -> list[str]:
        got = [r["id"] for r in answer["rules"]], [i["id"] for i in answer["items"]]
        want = list(RULES), sorted(weight)
        found = [] if got == want else [f"give rules {want[0]} and items {want[1]} in order"]
        if cut and "short" not in answer:
            found.append("give `short`, the mark of the short version")
        return found

    episode = yaml.safe_load(text)
    cut = short.text(episode)
    task = _task(
        show(root),
        model(root),
        f"The episode:\n{text}",
        f"Its short version for YouTube, as it is heard:\n{cut}" if cut else "",
    )
    answer = brain.ask_valid(REVIEW, task, check)
    if not cut:  # a mark for a version that is not there must not fail the script
        answer.pop("short", None)
    local = flavour_problems(episode, flavour.load(brain.data), rules(root))
    verdict = score(answer, weight, bar, local)
    (episode_path.parent / REVIEW_FILE).write_text(
        yaml.safe_dump(verdict, allow_unicode=True, sort_keys=False), "utf-8"
    )
    return verdict


def score(
    answer: dict[str, Any], weight: dict[str, int], bar: int, local: list[str]
) -> dict[str, Any]:
    """Total, pass or fail and the weakest items, counted here, never by the model."""
    rules = [dict(r) for r in answer["rules"]]
    if local:  # the word checks overrule the model on C2
        c2 = next(r for r in rules if r["id"] == "C2")
        c2["ok"], c2["why"] = False, "; ".join(local)
    items = [dict(i) for i in answer["items"]]
    for item in items:
        item["points"] = item["mark"] * weight[item["id"]] / 2
    total = round(sum(i["points"] for i in items))
    marks = {i["id"]: i["mark"] for i in items}
    broken = [r["id"] for r in rules if not r["ok"]]
    passed = not broken and total >= bar and marks["V1"] > 0 and marks["V3"] > 0
    cut = answer.get("short")  # T100: a short version nobody can follow is no reel
    passed = passed and (cut is None or cut["mark"] > 0)
    lost = sorted(items, key=lambda i: weight[i["id"]] - i["points"], reverse=True)
    return {
        "pass": passed,
        "total": None if broken else total,  # a script that breaks a rule is not scored
        "bar": bar,
        "broken": broken,
        "weakest": [i["id"] for i in lost if i["mark"] < 2][:3],
        "rubric": FLOW_RUBRIC,
        "flow": dict(answer["flow"]),  # F30: reported next to the total, never part of it
        **({"short": dict(cut)} if cut else {}),
        "rules": rules,
        "items": items,
    }
