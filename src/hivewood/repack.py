"""A new YouTube title and description for a released episode (T27, producer T25, ADR 007).

The producer orders the change with a brief (an aim, never words); everything else happens
here, in the service's one worker:

1. `hivewood repack <episode> --brief ...` only writes a request to `work/edits/` (local).
2. The worker runs the `repack` brain job: a new title and post in his manner, checked like a
   script (validate, мат and quoted folk, hashtags, YouTube limits).
3. Volodymyr sees old and new in the bot and approves or rejects, as with every episode.
4. On approval the worker publishes the postpilot release `edit/<episode>-<n>` (contract
   "Edit a published YouTube video"); postpilot changes the video on YouTube.

`--undo <n>` (the producer's undo) releases the values edit n replaced, kept with it,
without a new job and without a tap: these are words he already approved. The GitHub
releases are the record of every edit.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import tempfile
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml
from brain import flavour

from hivewood import growth, short, writers
from hivewood.brain import Brain, Job
from hivewood.episode import EPISODE_FILE, World, validate
from hivewood.release import REPOSITORY, TAG_ID_RE, UA_VIDEO_LABEL, VIDEO_LABEL, Runner, log_failure
from hivewood.telegram import question

if TYPE_CHECKING:
    from hivewood.bot import BotController

EDITS = Path("work/edits")
REPACK = Job("repack", voice=True, timeout=10 * 60)
MAX_BRIEF = 300
MAX_TITLE = 100
MAX_DESCRIPTION_BYTES = 5000  # YouTube, with the AI label line postpilot adds
# Postpilot's default YouTube title of a reel (channels/youtube.py `fitting_title`).
SENTENCE_END = re.compile(r"""[.!?…]+["'”’»“‘)\]]*(?=\s|$)""")
EDIT_BUTTONS = (("✅ Погодити", "eok"), ("↩️ Відхилити", "eno"))
STATES = ("asked", "pending", "approved", "released", "rejected", "failed")


class RepackError(RuntimeError):
    """The edit cannot be asked for, written or released safely."""


@dataclass
class Edit:
    episode: str
    n: int
    reason: str
    brief: str = ""
    undoes: int = 0
    state: str = "asked"
    title: str = ""
    post: str = ""
    old_title: str = ""
    old_post: str = ""
    message_id: int | None = None
    tag: str = ""
    problem: str = ""

    @property
    def key(self) -> str:
        return f"{self.episode}-{self.n}"

    @property
    def release_tag(self) -> str:
        return f"edit/{self.key}"


def default_title(post: str) -> str:
    """The title postpilot gave the reel: the post's first line, else its first sentence."""
    text = post.strip()
    line = text.splitlines()[0].strip() if text else ""
    if len(line) > MAX_TITLE:
        end = SENTENCE_END.search(text)
        line = text[: end.end()] if end else text
    return line if len(line) <= MAX_TITLE else ""


# --- the request files ------------------------------------------------------------------


def _path(root: Path, key: str) -> Path:
    return root / EDITS / f"{key}.yaml"


def load(path: Path) -> Edit:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    known = {f.name for f in fields(Edit)}
    return Edit(**{k: v for k, v in data.items() if k in known})


def save(root: Path, edit: Edit) -> Path:
    path = _path(root, edit.key)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(yaml.safe_dump(asdict(edit), allow_unicode=True, sort_keys=False), "utf-8")
    temp.replace(path)
    return path


def all_edits(root: Path) -> list[Edit]:
    found = [load(p) for p in sorted((root / EDITS).glob("*.yaml"))]
    return sorted(found, key=lambda e: (e.episode, e.n))


def _episode(root: Path, episode_id: str) -> dict[str, Any]:
    path = root / "episodes" / episode_id / EPISODE_FILE
    if not path.is_file():
        raise RepackError(f"{episode_id}: no such episode")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise RepackError(f"{episode_id}: episode.yaml is not a mapping")
    return data


def _released(root: Path, episode_id: str) -> None:
    from hivewood.bot import QueueStore

    item = QueueStore(root, commit=False).get(episode_id)
    if item is None or item.get("state") != "released":
        raise RepackError(f"{episode_id}: not released yet; only a released reel is edited")


def current(root: Path, episode_id: str) -> tuple[str, str]:
    """(title, post) on YouTube now: the newest released edit, else the episode's own post
    and the title postpilot made of it."""
    released = [e for e in all_edits(root) if e.episode == episode_id and e.state == "released"]
    if released:
        return released[-1].title, released[-1].post
    post = str(_episode(root, episode_id).get("post", "")).strip()
    return default_title(post) or episode_id, post


def ask(root: Path, episode_id: str, *, brief: str, reason: str) -> Edit:
    """Write the request; the worker does the rest. Returns the edit with its future tag."""
    brief = " ".join(brief.split())
    if not brief:
        raise RepackError("a brief is needed: what the new title and post should aim at")
    if len(brief) > MAX_BRIEF:
        raise RepackError(f"the brief is {len(brief)} characters, at most {MAX_BRIEF}")
    return _new(root, episode_id, reason, brief=brief)


def undo(root: Path, episode_id: str, n: int, *, reason: str) -> Edit:
    """Ask to put back what released edit `n` replaced (the producer's undo)."""
    return _new(root, episode_id, reason, undoes=n)


def _new(root: Path, episode_id: str, reason: str, *, brief: str = "", undoes: int = 0) -> Edit:
    _episode(root, episode_id)
    _released(root, episode_id)
    if not reason.strip():
        raise RepackError("a reason is needed: the numbers the change rests on")
    mine = [e for e in all_edits(root) if e.episode == episode_id]
    if any(e.state in ("asked", "pending", "approved") for e in mine):
        raise RepackError(f"{episode_id}: an edit is still open; wait for it first")
    if undoes and not any(e.n == undoes and e.state == "released" for e in mine):
        raise RepackError(f"{episode_id}-{undoes}: no such released edit to undo")
    n = max((e.n for e in mine), default=0) + 1
    edit = Edit(episode_id, n, " ".join(reason.split()), brief=brief, undoes=undoes)
    if not TAG_ID_RE.fullmatch(edit.key) or len(edit.key) > 80:
        raise RepackError(f"{edit.key}: not a valid postpilot release id")
    save(root, edit)
    return edit


# --- the job ----------------------------------------------------------------------------


def problems(
    title: str, post: str, episode: dict[str, Any], world: World, folk: Any, root: Path
) -> list[str]:
    """Everything wrong with a new title and post, counted in code."""
    found = []
    if not title.strip() or "\n" in title.strip() or "\0" in title:
        found.append("title: one line of text")
    elif len(title.strip()) > MAX_TITLE:
        found.append(f"title: {len(title.strip())} characters, at most {MAX_TITLE}")
    if not post.strip() or "\0" in post:
        found.append("post: some text, no NUL")
    label = max(VIDEO_LABEL, UA_VIDEO_LABEL, key=lambda s: len(s.encode("utf-8")))
    size = len((post.strip() + label).encode("utf-8"))
    if size > MAX_DESCRIPTION_BYTES:
        found.append(f"post: {size} bytes with the AI label, at most {MAX_DESCRIPTION_BYTES}")
    found += validate(episode | {"title": title, "post": post}, world)
    texts = [("title", title), ("post", post)]
    found += flavour.check((), texts, folk, writers.rules(root), shares=False)
    if writers.STRONG.search(title):
        found.append("title: no strong words in the title (C2)")
    levers = growth.load(root, set(world.heroes))
    found += growth.hashtag_problems(post, levers.hashtags)
    return found


def write(brain: Brain, edit: Edit) -> Edit:
    """Run the `repack` job for an asked edit; it becomes pending (his tap)."""
    root = brain.root
    episode = _episode(root, edit.episode)
    world = World.load(root)
    folk = flavour.load(brain.data)
    old_title, old_post = current(root, edit.episode)

    def check(answer: dict[str, Any]) -> list[str]:
        return problems(str(answer["title"]), str(answer["post"]), episode, world, folk, root)

    seen = short.on_youtube(episode)
    shown = {k: v for k, v in seen.items() if k not in ("date", "source")}
    task = writers._task(
        writers.show(root),
        f"The released episode:\n{yaml.safe_dump(shown, allow_unicode=True, sort_keys=False)}",
        f"On YouTube now:\ntitle: {old_title}\ndescription: {old_post}",
        f"What the new title and description should aim at (the producer's brief):\n{edit.brief}",
    )
    answer = brain.ask_valid(REPACK, task, check)
    edit.title, edit.post = str(answer["title"]).strip(), str(answer["post"]).strip()
    edit.old_title, edit.old_post = old_title, old_post
    edit.state = "pending"
    save(root, edit)
    return edit


# --- the release ------------------------------------------------------------------------


def publish(
    edit: Edit, *, now: dt.datetime, target: str = "", runner: Runner = subprocess.run
) -> str:
    """Create the `edit/<episode>-<n>` release; an existing tag counts as done. `target`: the
    release of the video on YouTube, `reel/<episode>` when not given."""
    target = target or f"reel/{edit.episode}"
    tag = edit.release_tag
    view = runner(
        ["gh", "release", "view", tag, "--repo", REPOSITORY],
        capture_output=True,
        text=True,
        check=False,
    )
    if view.returncode == 0:
        return tag
    manifest = {
        "v": 2,
        "kind": "edit",
        "id": edit.key,
        "release_at": now.astimezone(dt.UTC).replace(microsecond=0).isoformat(),
        "ai": True,
        "target": target,
    }
    with tempfile.TemporaryDirectory(prefix="hivewood-edit-") as temp_name:
        assets = Path(temp_name)
        files = {
            "manifest.json": json.dumps(manifest, ensure_ascii=False, separators=(",", ":")),
            "title.txt": edit.title,
            "description.txt": edit.post,
        }
        for name, text in files.items():
            (assets / name).write_text(text, encoding="utf-8")
        what = f"undo of edit {edit.undoes}" if edit.undoes else f"brief: {edit.brief}"
        create = runner(
            [
                "gh",
                "release",
                "create",
                tag,
                *(str(assets / name) for name in files),
                "--repo",
                REPOSITORY,
                "--title",
                f"Edit {edit.key}",
                "--notes",
                f"New YouTube title and description for {target} ({what}). Why: {edit.reason}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    if create.returncode != 0:
        log_failure("create", tag, create)
        raise RepackError(f"GitHub release creation failed (gh exit {create.returncode})")
    return tag


# --- the worker -------------------------------------------------------------------------


def _preview(bot: BotController, edit: Edit) -> None:
    text = question(
        f"✏️ Продюсер хоче оновити назву й опис {edit.episode} на YouTube.\n"
        f"Чому: {edit.reason}\nБриф: {edit.brief}\n\n"
        f"Було:\n{edit.old_title}\n{edit.old_post}\n\nСтане:\n{edit.title}\n{edit.post}",
        f"Міняємо назву й опис {edit.episode} на YouTube?",
        4000,
    )
    buttons = [[(label, f"{action}:{edit.key}") for label, action in EDIT_BUTTONS]]
    edit.message_id = bot.telegram.send_message(bot.owner_id, text, buttons=buttons)
    save(bot.root, edit)


def _release(bot: BotController, edit: Edit, now: dt.datetime) -> None:
    try:
        edit.tag = publish(edit, now=now, target=bot.store.youtube_tag(edit.episode))
    except (OSError, RepackError) as exc:
        edit.state, edit.problem = "failed", str(exc)
        save(bot.root, edit)
        bot.telegram.send_message(bot.owner_id, f"⚠️ {edit.key}: правку не випущено ({exc}).")
        return
    edit.state = "released"
    save(bot.root, edit)
    bot.telegram.send_message(bot.owner_id, f"🚀 {edit.key}: правку передано у postpilot.")


def tick(bot: BotController, now: dt.datetime, brain: Brain | None = None) -> None:
    """Advance every open edit by one step; a failure stays with that edit."""
    for edit in all_edits(bot.root):
        if edit.state == "asked" and edit.undoes:
            undone = load(_path(bot.root, f"{edit.episode}-{edit.undoes}"))
            edit.title, edit.post = undone.old_title, undone.old_post
            edit.old_title, edit.old_post = current(bot.root, edit.episode)
            _release(bot, edit, now)
        elif edit.state == "asked":
            try:
                write(brain or Brain(bot.root), edit)
            except Exception as exc:  # noqa: BLE001 - one edit must not stop the day
                edit.state, edit.problem = "failed", type(exc).__name__
                save(bot.root, edit)
                bot.telegram.send_message(
                    bot.owner_id, f"⚠️ {edit.key}: нову назву не написано ({edit.problem})."
                )
                continue
            _preview(bot, edit)
        elif edit.state == "pending" and not edit.message_id:
            _preview(bot, edit)
        elif edit.state == "approved":
            _release(bot, edit, now)


def button(bot: BotController, action: str, key: str, message_id: int | None) -> str | None:
    """His tap on an edit preview: the answer for the button, None if it is not an edit."""
    if action not in {a for _, a in EDIT_BUTTONS}:
        return None
    path = _path(bot.root, key)
    edit = load(path) if path.is_file() else None
    if edit is None or edit.state != "pending" or edit.message_id != message_id:
        return "Ця кнопка вже не активна."
    edit.state = "approved" if action == "eok" else "rejected"
    save(bot.root, edit)
    if message_id is not None:
        bot.telegram.remove_buttons(bot.owner_id, message_id)
    if action == "eok":
        bot.telegram.send_message(bot.owner_id, f"✅ {edit.key}: погоджено, випускаю.")
        return "Правку погоджено."
    bot.telegram.send_message(bot.owner_id, f"↩️ {edit.key}: відхилено, на YouTube без змін.")
    return "Правку відхилено."
