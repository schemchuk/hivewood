"""The wait for a video assembly did not make, and the buttons over it (T96, spec F39).

An episode in the queue state `building` has no video he may approve or release. Its job,
`work/build/<id>.json` (local, so the wait survives a restart), says what to do with it:
`want` is the build he asked for and the clock's thread has not finished (`assembly` or
`own`); with none, assembly tries again by itself at `retry_at`. Our own render runs only for
`want: own`, which nothing but his tap writes.

He is asked at the first failure and again after every `REMIND_AFTER` further ones. A tap
starts the count anew, so he hears how the build he asked for went.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from hivewood import locks
from hivewood.telegram import TelegramError, question

if TYPE_CHECKING:
    from hivewood.bot import BotController

__all__ = ["OWN", "REBUILD", "REBUILD_BUTTON", "Job", "button", "failed", "finished", "load"]

log = logging.getLogger("hivewood.builds")

DIR = Path("work/build")
RETRY_AFTER = dt.timedelta(hours=1)  # no tap for this long: assembly tries again by itself
REMIND_AFTER = 3  # silent failures before he is asked again (his word 2026-12-25)
REBUILD = "rebuild"
OWN = "own"
REBUILD_BUTTON = "🔁 Перезібрати"
AGAIN_BUTTON = "🔁 Зібрати ще раз"
OWN_BUTTON = "🧩 Запасна збірка"


@dataclass
class Job:
    want: str = ""  # "assembly" or "own" until that build ends
    retry_at: str = ""  # when assembly tries again by itself (ISO, with offset)
    failures: int = 0  # since his last tap
    asked: int = 0  # the message with the two buttons; 0: none is live
    asked_at: int = 0  # `failures` when it was sent
    reason: str = ""  # why assembly failed last, for the preview of our render
    anew: bool = False  # his rebuild of finished videos: the old ones go first (T100)

    def due(self, now: dt.datetime) -> bool:
        if self.want or not self.retry_at:
            return True
        return now >= dt.datetime.fromisoformat(self.retry_at)


def _path(root: Path, episode_id: str) -> Path:
    return root / DIR / f"{episode_id}.json"


def load(root: Path, episode_id: str) -> Job:
    """The episode's job; an empty one when there is none or it cannot be read (due now)."""
    try:
        return Job(**json.loads(_path(root, episode_id).read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return Job()


def save(root: Path, episode_id: str, job: Job) -> None:
    path = _path(root, episode_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(asdict(job), ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def _unask(bot: BotController, message_id: int) -> None:
    """Take the buttons off an old message; a failure only leaves dead buttons."""
    if not message_id:
        return
    try:
        bot.telegram.remove_buttons(bot.owner_id, message_id)
    except TelegramError as exc:
        log.warning("buttons not removed: %s", exc)


def failed(
    bot: BotController, episode_id: str, reason: str, blocked: str, now: dt.datetime
) -> None:
    """One more try made no video: hold the episode, set the next try, ask him if it is time."""
    with locks.DECISION:
        item = bot.store.get(episode_id) or {}
        job = load(bot.root, episode_id) if item.get("state") == "building" else Job()
        job.want = ""
        job.failures += 1
        job.retry_at = (now + RETRY_AFTER).isoformat()
        job.reason = reason
        bot.store.building(episode_id)
        save(bot.root, episode_id, job)
        if job.asked_at and job.failures - job.asked_at < REMIND_AFTER:
            return
        lines = [f"⚠️ {episode_id}: відео не зібрано (спроб: {job.failures})."]
        if blocked:
            lines.append(blocked)
        lines += [
            f"Причина: {reason[:300]}",
            "Без твоєї згоди іншого відео не буде й нічого не випущу. Раз на годину пробую "
            "assembly сам.",
        ]
        buttons = [
            [(AGAIN_BUTTON, f"{REBUILD}:{episode_id}")],
            [(OWN_BUTTON, f"{OWN}:{episode_id}")],
        ]
        text = question("\n".join(lines), f"Що робити з {episode_id}?")
        old = job.asked
        job.asked = bot.telegram.send_message(bot.owner_id, text, buttons=buttons)
        job.asked_at = job.failures
        save(bot.root, episode_id, job)
        _unask(bot, old)


def finished(bot: BotController, episode_id: str) -> None:
    """The video is made: the question's buttons go, the job is gone."""
    _unask(bot, load(bot.root, episode_id).asked)
    _path(bot.root, episode_id).unlink(missing_ok=True)


def button(bot: BotController, action: str, episode_id: str, message_id: int | None) -> str | None:
    """His tap on a rebuild or own-render button: the notice to show, or None when the tap is
    not ours. The build itself is left to the clock's thread."""
    if action not in (REBUILD, OWN):
        return None
    item = bot.store.get(episode_id)
    state = (item or {}).get("state")
    if state == "released" or (item or {}).keys() & {"release_tag", "short_tag"}:
        return "Уже випущено, не перезбираю."
    if item is None or state not in {"pending", "approved", "building"}:
        return "Ця кнопка вже не активна."
    job = load(bot.root, episode_id) if state == "building" else Job()
    if job.want:
        return "Уже збираю."
    if message_id is None or message_id not in (item.get("message_id"), job.asked):
        return "Ця кнопка вже не активна."
    if action == OWN and state != "building":
        return "Ця кнопка вже не активна."
    job.want = "own" if action == OWN else "assembly"
    job.anew = state != "building"  # after a failure only the missing version is built
    job.retry_at, job.failures, job.asked, job.asked_at = "", 0, 0, 0
    save(bot.root, episode_id, job)  # before the state: the worker never sees one without it
    bot.store.building(episode_id)  # the old preview's approval and buttons are void
    _unask(bot, message_id)
    bot.wake()
    return "Збираю нашим рендером." if action == OWN else "Збираю через assembly."
