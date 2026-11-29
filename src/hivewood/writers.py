"""Brain jobs: ideas, script, review, rework (ADR 003 decision 2, task T06).

Each job is one `claude -p` run through `hivewood.brain.Brain`. The code, not the model,
gives every job the parts of the docs it needs (spec section 3 and the content rules, the
virality model, the cast), so a job never has to read files, and the code checks every
answer:

- `ideas`: 3 ideas from a research snapshot, each naming its snapshot item and its heroes;
- `script` and `rework`: an episode that passes `hivewood validate` and the flavour rules
  (his words and the folk library, never мат, no strong word in the first seconds);
- `review`: one verdict per content rule C1-C6 and per virality item V1-V7. The total and
  pass or fail are counted here from the weights in `docs/virality-model.md`, and the local
  word checks overrule the model on C2.
"""

from __future__ import annotations

import datetime as dt
import json
import random
import re
from pathlib import Path
from typing import Any

import yaml
from brain.extract import fold, swears

from hivewood.brain import Brain, Job, data_path
from hivewood.episode import EPISODE_FILE, World, validate

SPEC = Path("docs/01-spec.md")
MODEL = Path("docs/virality-model.md")
CAST = Path("characters/cast.yaml")
SCENES = Path("scenes/scenes.yaml")
EPISODES = Path("episodes")
REVIEW_FILE = "review.yaml"

IDEAS = Job("ideas", timeout=5 * 60)
SCRIPT = Job("script", voice=True)
REWORK = Job("rework", voice=True)
REVIEW = Job("review", timeout=5 * 60)

RULES = ("C1", "C2", "C3", "C4", "C5", "C6")
EDGE_MAX = 2  # folk лайка on the edge of a foul per episode, as in the factory
HIS, FOLK = "his", "folk:"
FOLK_KINDS = ("word", "saying", "humour")
HUMOUR_LIMIT = 300  # characters of a folk anecdote in the prompt; the manner shows in the start
FOLK_PICK = 80  # folk items per script or rework run, not the whole library (tokens)
MANNER_PICK = 3  # quoted samples of manner per run
HUMOUR_PICK = 4  # folk anecdotes per run: long, and they win on stems by length alone
STEM = 5  # letters of a word compared when picking items for a topic
WORDS = re.compile(r"[^\W\d_]{4,}")
# Common words that say nothing about a topic.
STOP = {
    "тільк",
    "якщо",
    "коли",
    "його",
    "вона",
    "вони",
    "воно",
    "мене",
    "тебе",
    "себе",
    "нема",
    "немає",
    "буде",
    "було",
    "була",
    "були",
    "щоби",
    "тому",
    "тоді",
    "також",
    "свого",
    "своє",
    "свій",
    "всіх",
    "цього",
    "того",
    "який",
    "яка",
    "яке",
    "які",
    "бо",
    "дуже",
    "треба",
    "можн",
    "хоча",
    "через",
    "після",
    "перед",
    "навіт",
    "вже",
    "щось",
}
# Folk words on the edge of a foul (spec C2): allowed in a scene, never in its first seconds.
STRONG = re.compile(
    r"\b(?:с|в|по|за|об)?(?:срак|сра[влт]|срач|пісят|пісял|сцят|сцял|"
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


def model(root: Path) -> str:
    return section((root / MODEL).read_text(encoding="utf-8"), "## 1.", "## 4.")


def weights(root: Path) -> tuple[dict[str, int], int]:
    """(weight of each item V1..V7, the bar) from `docs/virality-model.md`."""
    text = (root / MODEL).read_text(encoding="utf-8")
    found = {m[1]: int(m[2]) for m in re.finditer(r"^\| (V\d) \| [^|]+\| (\d+) \|", text, re.M)}
    bar = re.search(r"scores \*\*(\d+) or more\*\*", text)
    if not found or bar is None:
        raise ValueError(f"{MODEL}: no weights table or no bar")
    return found, int(bar[1])


def world_block(root: Path) -> str:
    cast = (root / CAST).read_text(encoding="utf-8")
    scenes = (root / SCENES).read_text(encoding="utf-8")
    return f"Cast (`who` keys, poses):\n{cast}\nScenes (`scene` keys):\n{scenes}"


def _front(path: Path) -> dict[str, Any] | None:
    try:
        _, head, _ = path.read_text(encoding="utf-8").split("---", 2)
        meta = yaml.safe_load(head)
    except (OSError, ValueError, yaml.YAMLError):
        return None
    return meta if isinstance(meta, dict) and isinstance(meta.get("text"), str) else None


def folk(data: Path | None = None) -> dict[str, dict[str, Any]]:
    """The brain's folk library by id (`folk/<kind>/<id>.md`); empty if not on this machine.

    Read straight from the files, like his words: the installed `brain` package carries
    no schema, so its `folk.Library` works only inside the brain repo.
    """
    root = (data if data is not None else data_path()) / "folk"
    items = {}
    for kind in FOLK_KINDS:
        for path in sorted((root / kind).glob("*.md")):
            meta = _front(path)
            if meta is not None:
                items[str(meta.get("id", path.stem))] = meta
    return items


def _stems(text: str) -> set[str]:
    return {w[:STEM] for w in WORDS.findall(fold(text))} - STOP


def pick(
    items: dict[str, dict[str, Any]], topic: str, seed: str, keep: tuple[str, ...] = ()
) -> dict[str, dict[str, Any]]:
    """The folk items worth sending for one episode, instead of the whole library.

    Always: folk words (few and short) and the items in `keep` (used by the episode being
    reworked). Then the items sharing the most word stems with `topic` (text, meaning,
    tags), then a sample seeded by `seed` (the episode id), so runs differ between episodes
    but repeat for one episode. Мат never goes; quoted items go as a few samples of manner.
    """
    free = {k: v for k, v in items.items() if v.get("rude") != "mat"}
    quoted = sorted(k for k, v in free.items() if v.get("rights") == "quoted")
    free = {k: v for k, v in free.items() if v.get("rights") != "quoted"}
    chosen = [k for k in keep if k in free]
    chosen += [k for k, v in free.items() if v.get("kind") == "word" and k not in chosen]
    want = _stems(topic)

    def hits(key: str) -> int:
        item = free[key]
        about = " ".join([item["text"], str(item.get("meaning") or "")])
        return len(want & (_stems(about) | {fold(str(t))[:STEM] for t in item.get("tags") or ()}))

    rest = [k for k in free if k not in chosen]
    scored = sorted((k for k in rest if hits(k)), key=lambda k: (-hits(k), k))
    humour = [k for k in scored if free[k].get("kind") == "humour"][:HUMOUR_PICK]
    scored = [k for k in scored if free[k].get("kind") != "humour" or k in humour]
    chosen += scored[: max(0, FOLK_PICK - len(chosen))]
    rng = random.Random(seed)
    others = [k for k in rest if k not in chosen and free[k].get("kind") != "humour"]
    chosen += rng.sample(others, min(len(others), max(0, FOLK_PICK - len(chosen))))
    chosen += rng.sample(quoted, min(len(quoted), MANNER_PICK))
    return {k: items[k] for k in chosen}


def folk_block(items: dict[str, dict[str, Any]]) -> str:
    if not items:
        return "(the folk library is not on this machine: flavour lines with his words only)"
    free, manner = [], []
    for key, item in items.items():
        text = item["text"].strip().replace("\n", " / ")
        if item.get("kind") == "humour" and len(text) > HUMOUR_LIMIT:
            text = text[:HUMOUR_LIMIT].rstrip() + " …"
        if item.get("rude") == "mat":
            continue  # never in a script, so never in the prompt
        if item.get("rights") == "quoted":
            manner.append(f"- «{text}»")
        else:
            free.append(f"- {key} | {item.get('kind')} | {item.get('rude', 'none')} | {text}")
    return "\n".join(
        [
            "Folk library (`id | kind | rude | text`); a line built on one item is marked "
            "`flavour: folk:<id>`:",
            *free,
            "",
            "Samples of manner only (rights: quoted): learn the manner, never use the words:",
            *manner,
        ]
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


def ideas(brain: Brain, snapshot: Path) -> list[dict[str, Any]]:
    """Three ideas from one research snapshot, each naming its item and its heroes."""
    root = brain.root
    snap = yaml.safe_load(snapshot.read_text(encoding="utf-8")) or {}
    items = {str(i.get("id")) for i in snap.get("items") or () if isinstance(i, dict)}
    heroes = World.load(root).heroes
    recent = "\n".join(recent_titles(root)) or "(none yet)"

    def check(answer: dict[str, Any]) -> list[str]:
        problems = []
        for n, idea in enumerate(answer["ideas"], start=1):
            if idea["source"] not in items:
                problems.append(f"idea {n}: source {idea['source']!r} is not a snapshot item id")
            for who in idea["heroes"]:
                if who not in heroes:
                    problems.append(f"idea {n}: unknown hero {who!r}")
        return problems

    task = _task(
        show(root),
        model(root),
        world_block(root),
        f"Episodes already made (do not repeat their situations):\n{recent}",
        f"Research snapshot `{snapshot.name}`:\n{snapshot.read_text(encoding='utf-8')}",
    )
    found = brain.ask_valid(IDEAS, task, check)["ideas"]
    return [idea | {"snapshot": snapshot.as_posix()} for idea in found]


# --- script and rework ------------------------------------------------------------------


def flavour_problems(episode: dict[str, Any], items: dict[str, dict[str, Any]]) -> list[str]:
    """His words and the folk library in heroes' lines: sources, мат, strong words."""
    problems = []
    edge = 0
    lines = episode.get("lines") or []
    for n, line in enumerate(lines, start=1):
        text = str(line.get("ua", ""))
        if swears(text):
            problems.append(f"line {n}: мат is never allowed (C2)")
        mark = line.get("flavour")
        if mark is None or mark == HIS:
            continue
        key = str(mark).removeprefix(FOLK)
        item = items.get(key) if str(mark).startswith(FOLK) else None
        if item is None:
            problems.append(f"line {n}: flavour {mark!r} is neither 'his' nor a folk item id")
        elif item.get("rude") == "mat" or item.get("rights") == "quoted":
            problems.append(f"line {n}: folk item {key} may not be used in a line")
        elif item.get("rude") == "edge":
            edge += 1
    if edge > EDGE_MAX:
        problems.append(f"{edge} lines of лайка on the edge of a foul; at most {EDGE_MAX}")
    first = [str(episode.get("hook", ""))] + [str(line.get("ua", "")) for line in lines[:1]]
    if any(STRONG.search(t) or swears(t) for t in first):
        problems.append("no strong words in the hook or the first line (C2)")
    return problems


def _episode(answer: dict[str, Any], ep_id: str, date: dt.date, source: str) -> dict[str, Any]:
    head = {"id": ep_id, "title": answer["title"], "date": date, "source": source}
    rest = {k: v for k, v in answer.items() if k != "title"}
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
) -> Path:
    root = brain.root
    world = World.load(root)
    items = folk(brain.data)  # every answer is checked against the whole library
    sent = pick(items, task, ep_id, keep)

    def check(answer: dict[str, Any]) -> list[str]:
        episode = _episode(answer, ep_id, date, source)
        return validate(episode, world) + flavour_problems(episode, items)

    answer = brain.ask_valid(
        job, _task(show(root), world_block(root), folk_block(sent), task), check
    )
    return _write(root, _episode(answer, ep_id, date, source))


def script(brain: Brain, idea: dict[str, Any], ep_id: str, date: dt.date) -> Path:
    """One idea into `episodes/<id>/episode.yaml`, valid and with checked flavour."""
    source = f"{idea.get('snapshot', 'research')}#{idea['source']}"
    task = f"The idea to write:\n{json.dumps(idea, ensure_ascii=False, indent=2)}"
    return _write_job(brain, SCRIPT, task, ep_id, date, source)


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
    return _write_job(brain, REWORK, task, old["id"], date, str(old["source"]), used)


# --- review -----------------------------------------------------------------------------


def review(brain: Brain, episode_path: Path) -> dict[str, Any]:
    """The verdict on one episode, also saved as `review.yaml` next to it."""
    root = brain.root
    weight, bar = weights(root)
    text = episode_path.read_text(encoding="utf-8")

    def check(answer: dict[str, Any]) -> list[str]:
        got = [r["id"] for r in answer["rules"]], [i["id"] for i in answer["items"]]
        want = list(RULES), sorted(weight)
        return [] if got == want else [f"give rules {want[0]} and items {want[1]} in order"]

    answer = brain.ask_valid(REVIEW, _task(show(root), model(root), f"The episode:\n{text}"), check)
    episode = yaml.safe_load(text)
    verdict = score(answer, weight, bar, flavour_problems(episode, folk(brain.data)))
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
    lost = sorted(items, key=lambda i: weight[i["id"]] - i["points"], reverse=True)
    return {
        "pass": passed,
        "total": None if broken else total,  # a script that breaks a rule is not scored
        "bar": bar,
        "broken": broken,
        "weakest": [i["id"] for i in lost if i["mark"] < 2][:3],
        "rules": rules,
        "items": items,
    }
