"""Telegram approval flow and two-thread runtime (T16, T95, ADR 007)."""

from __future__ import annotations

import logging
import os
import subprocess
import threading
import time
from collections.abc import Callable
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import yaml

from hivewood import builds, locks, new_place, short, week
from hivewood.build import fallback_note, sounds_note
from hivewood.episode import episode_file, validate_path
from hivewood.stats import AnalyticsError, WrongChannelError
from hivewood.telegram import MAX_CAPTION, Telegram, TelegramError, Update, question

log = logging.getLogger("hivewood.bot")
QUEUE_FILE = Path("queue.yaml")
OFFSET_FILE = Path("work/telegram/offset")
NOTE_DIR = Path("work/queue-notes")
LOOSE_NOTES = "loose.txt"  # his messages that answer no video
LOOSE_ANSWER = (
    "Записав, але з роликом нічого не роблю. Щоб відхилити ролик, відповідай прямо на його відео."
)
REPORT_DATE = Path("work/telegram/daily-report-date")
WEEKLY_NOTE_WEEK = Path("work/telegram/weekly-note-week")
CHANNEL_ALERT_DATE = Path("work/telegram/channel-alert-date")
# The note is also kept for the producer's weekly plan (T25); stats/ stays local.
WEEKLY_NOTES = Path("stats/notes")
REPORT_TIMEZONE = ZoneInfo("Europe/Berlin")
APPROVALS = [[("✅ Погодити", "approve"), ("↩️ Відхилити", "reject")]]
# The usual reasons to reject a reel, each a ready note for the rework (T71), and his own words.
REASONS = {
    "why1": ("😐 Не смішно", "Не смішно: жарт не спрацював, потрібен сильніший поворот і фінал."),
    "why2": ("🐢 Затягнуто", "Затягнуто: коротше, швидше до суті, без зайвих реплік і пауз."),
    "why3": ("🎭 Герої не такі", "Герої не такі: поверни кожному його характер, мову й манеру."),
}
OWN_WORDS = ("✍️ Своїми словами", "whyown")
FREE_PREVIEW = "Або відповідай на це відео своїми словами: це відхилення з такою приміткою."


class BotError(RuntimeError):
    """The bot could not safely process an episode or decision."""


class QueueStore:
    """Versioned episode decisions; free-form rejection notes stay local and ignored."""

    def __init__(self, root: Path, *, commit: bool = True) -> None:
        self.root = root
        self.path = root / QUEUE_FILE
        self.commit_changes = commit

    def all(self) -> list[dict[str, Any]]:
        data = yaml.safe_load(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        items = (data or {}).get("items", [])
        if not isinstance(items, list):
            raise BotError(f"{QUEUE_FILE}: items must be a list")
        return items

    def get(self, episode_id: str) -> dict[str, Any] | None:
        return next((item for item in self.all() if item.get("episode") == episode_id), None)

    def youtube_tag(self, episode_id: str) -> str:
        """The release whose video is on YouTube: the short version's of two (T100)."""
        return str((self.get(episode_id) or {}).get("short_tag") or f"reel/{episode_id}")

    def ensure_pending(self, episode_id: str) -> dict[str, Any]:
        with locks.REPO:
            items = self.all()
            item = next((entry for entry in items if entry.get("episode") == episode_id), None)
            if item is None:
                item = {"episode": episode_id, "state": "pending"}
                items.append(item)
                self._save(items, f"queue {episode_id}")
        if item.get("state") != "pending":
            raise BotError(f"{episode_id}: state is {item.get('state')}, not pending")
        return item

    def set_preview(self, episode_id: str, message_id: int) -> None:
        self._change(episode_id, f"preview {episode_id}", message_id=message_id)

    def await_note(self, episode_id: str) -> None:
        self._change(episode_id, f"reject {episode_id}", state="awaiting_note", note_prompt_id=None)

    def set_note_prompt(self, episode_id: str, message_id: int) -> None:
        self._change(episode_id, f"note request {episode_id}", note_prompt_id=message_id)

    def approve(self, episode_id: str) -> None:
        self._change(episode_id, f"approve {episode_id}", state="approved")

    def reject(self, episode_id: str, note_file: str) -> None:
        self._change(episode_id, f"reject {episode_id}", state="rejected", note_file=note_file)

    def building(self, episode_id: str) -> None:
        """No video to approve or release until a build succeeds (T96)."""
        with locks.REPO:
            items = self.all()
            item = next((entry for entry in items if entry.get("episode") == episode_id), None)
            if item is None:
                item = {"episode": episode_id}
                items.append(item)
            fields = {"state": "building", "message_id": None, "note_prompt_id": None}
            if {**item, **fields} == item:
                return
            item.update(fields)
            self._save(items, f"build {episode_id}")

    def rebuilt(self, episode_id: str, day: str) -> None:
        """A held episode has its video: it waits for a new approval."""
        self._change(episode_id, f"built {episode_id}", state="pending", built_on=day)

    def count_rework(self, episode_id: str) -> None:
        self._change(episode_id, f"rework {episode_id}", rework_count=1)

    def reopen_for_rework(self, episode_id: str) -> None:
        self._change(
            episode_id,
            f"rework {episode_id}",
            state="pending",
            message_id=None,
            note_prompt_id=None,
            rework_count=1,
        )

    def begin_rework(self, episode_id: str) -> None:
        self._change(episode_id, f"begin rework {episode_id}", state="reworking")

    def drop(self, episode_id: str) -> None:
        self._change(episode_id, f"drop {episode_id}", state="dropped")

    def released(self, episode_id: str, tag: str, short_tag: str = "") -> None:
        """`short_tag`: the release of the short version, the one on YouTube (T100)."""
        tags = {"release_tag": tag} | ({"short_tag": short_tag} if short_tag else {})
        self._change(episode_id, f"release {episode_id}", state="released", **tags)

    def half_released(self, episode_id: str, tag: str) -> None:
        """One version of the pair is out (T100): the other must follow as he approved it."""
        key = "short_tag" if tag == f"reel/{short.version_id(episode_id)}" else "release_tag"
        self._change(episode_id, f"release one version of {episode_id}", **{key: tag})

    def record_dropped(self, episode_id: str) -> None:
        with locks.REPO:
            items = self.all()
            item = next((entry for entry in items if entry.get("episode") == episode_id), None)
            if item is None:
                items.append({"episode": episode_id, "state": "dropped"})
            else:
                item["state"] = "dropped"
            self._save(items, f"drop {episode_id}")

    def _change(self, episode_id: str, message: str, **fields: Any) -> None:
        with locks.REPO:
            items = self.all()
            item = next((entry for entry in items if entry.get("episode") == episode_id), None)
            if item is None:
                raise BotError(f"{episode_id}: not found in the queue")
            if {**item, **fields} == item:
                return
            item.update(fields)
            self._save(items, message)

    def _save(self, items: list[dict[str, Any]], message: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".yaml.tmp")
        temp.write_text(
            yaml.safe_dump({"items": items}, allow_unicode=True, sort_keys=False), "utf-8"
        )
        temp.replace(self.path)
        if not self.commit_changes:
            return
        relative = self.path.relative_to(self.root).as_posix()
        try:
            subprocess.run(
                ["git", "add", "--", relative], cwd=self.root, check=True, capture_output=True
            )
            subprocess.run(
                ["git", "commit", "--only", "-m", f"content: {message}", "--", relative],
                cwd=self.root,
                check=True,
                capture_output=True,
            )
        except subprocess.CalledProcessError as exc:
            raise BotError("could not commit queue state; check local git configuration") from exc


class OffsetStore:
    """Telegram update offset is local runtime state, never part of the public repository."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> int | None:
        try:
            return int(self.path.read_text(encoding="utf-8").strip())
        except (OSError, ValueError):
            return None

    def save(self, offset: int) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix(".tmp")
        temp.write_text(f"{offset}\n", encoding="utf-8")
        temp.replace(self.path)


PREVIEW_BYTES = 48_000_000  # a Telegram bot sends a video of at most 50 MB
PREVIEW = "preview.mp4"
BOTH = "both.mp4"


def _seconds(video: Path) -> float:
    """The video's length; 0 when ffprobe cannot tell."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0"]
        + [str(video)],
        capture_output=True,
        text=True,
        check=False,
    )
    return float(probe.stdout.strip() or 0)


def both_versions(root: Path, episode_id: str) -> tuple[Path, str]:
    """The short version and then the long one as one video for his look (T100: one message,
    one decision), never released; and the caption's line that says which is which. Nothing is
    encoded again: the build gives both one shape (`outro.append`)."""
    names = (short.version_id(episode_id), episode_id)
    first, second = (root / "out" / name / "video.mp4" for name in names)
    for video in (first, second):
        if not video.is_file():
            raise BotError(f"{video.relative_to(root)}: this version has no video")
    both = second.with_name(BOTH)
    newest = max(first.stat().st_mtime, second.stat().st_mtime)
    if not both.is_file() or both.stat().st_mtime < newest:
        parts = both.with_suffix(".txt")
        parts.write_text(f"file '../{names[0]}/video.mp4'\nfile 'video.mp4'\n", "utf-8")
        temp = both.with_name("both.tmp.mp4")
        done = subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(parts)]
            + ["-c", "copy", "-movflags", "+faststart", str(temp)],
            capture_output=True,
            text=True,
            check=False,
        )
        parts.unlink()
        if done.returncode != 0 or not temp.is_file():
            temp.unlink(missing_ok=True)
            raise BotError(f"preview of both versions failed: {done.stderr.strip()[-200:]}")
        temp.replace(both)
    minutes, rest = divmod(round(_seconds(first)), 60)
    return both, (
        "🎬 Дві версії в одному відео.\n0:00 коротка, для YouTube.\n"
        f"{minutes}:{rest:02d} довга, для TikTok, Facebook та Instagram."
    )


def preview_copy(video: Path, limit: int = PREVIEW_BYTES) -> Path:
    """The video itself when Telegram takes it, else a smaller copy next to it (half the
    size, the bitrate that fits `limit`): only for his look, never released."""
    if not video.is_file() or video.stat().st_size <= limit:
        return video
    small = video.with_name(PREVIEW)
    if small.is_file() and small.stat().st_mtime >= video.stat().st_mtime:
        return small
    seconds = _seconds(video) or 360.0
    kbits = int(limit * 8 * 0.9 / seconds / 1000) - 96  # the audio's 96 kbit/s left out
    done = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", "scale=540:960"]
        + ["-c:v", "libx264", "-b:v", f"{max(kbits, 200)}k", "-maxrate", f"{max(kbits, 200)}k"]
        + ["-bufsize", f"{2 * max(kbits, 200)}k", "-c:a", "aac", "-b:a", "96k", str(small)],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0 or not small.is_file():
        raise BotError(f"preview copy failed: {done.stderr.strip()[-200:]}")
    return small


def _rebuild_row(episode_id: str) -> list[tuple[str, str]]:
    return [(builds.REBUILD_BUTTON, f"{builds.REBUILD}:{episode_id}")]


class BotController:
    def __init__(
        self, root: Path, telegram: Telegram, owner_id: int, store: QueueStore | None = None
    ):
        self.root = root
        self.telegram = telegram
        self.owner_id = owner_id
        self.store = store or QueueStore(root)
        self.wake: Callable[[], None] = lambda: None  # a tap that asks the clock for work

    def preview(self, episode_path: Path) -> int:
        if not episode_path.is_absolute():
            episode_path = self.root / episode_path
        errors = validate_path(episode_path, self.root)
        if errors:
            raise BotError("episode is not valid: " + "; ".join(errors))
        path = episode_file(episode_path)
        episode = yaml.safe_load(path.read_text(encoding="utf-8"))
        episode_id = str(episode["id"])
        item = self.store.ensure_pending(episode_id)
        if item.get("message_id"):
            return int(item["message_id"])
        video = self.root / "out" / episode_id / "video.mp4"
        caption = f"{episode['title']}\n\n{episode['post']}"
        if episode.get("format") == "long":  # the Sunday episode (T68)
            video = preview_copy(video)
            caption = f"🎬 Недільна серія тижня, на YouTube як звичайне відео.\n\n{caption}"
        # T36: our render stepped in, and why; T89: else, the shots left without their sound
        note = fallback_note(self.root, episode_id) or sounds_note(self.root, episode_id)
        two = bool(episode.get(short.KEY))
        if two:  # T100: one message carries both versions, one "так" approves both
            video, which = both_versions(self.root, episode_id)
            video, caption = preview_copy(video), f"{which}\n\n{caption}"
            muted = sounds_note(self.root, short.version_id(episode_id))
            note = "\n".join(n for n in (note, muted and f"Коротка версія: {muted}") if n)
        if note:
            caption = f"{note}\n\n{caption}"
        place = new_place.note(self.root, episode_id)  # T85: he sees a new place first
        if place:
            caption = f"{place}\n\n{caption}"
        what = "недільну серію" if episode.get("format") == "long" else "ролик"
        what = "обидві версії ролика" if two else what
        caption = question(
            caption, f"{FREE_PREVIEW}\nПогоджуєш {what} {episode_id} до випуску?", MAX_CAPTION
        )
        buttons = [[(label, f"{action}:{episode_id}") for label, action in APPROVALS[0]]]
        buttons.append(_rebuild_row(episode_id))
        message_id = self.telegram.send_video(self.owner_id, video, caption, buttons)
        self.store.set_preview(episode_id, message_id)
        return message_id

    def handle(self, update: Update) -> None:
        # Owner ID and private chat are both checked; strangers receive no response.
        if update.user_id != self.owner_id or update.chat_id != self.owner_id:
            return
        if update.kind == "button":
            self._button(update)
        elif update.kind == "text":
            self._text(update)

    def recover(self) -> None:
        """Retry previews or note prompts that were interrupted before their message id saved."""
        for item in self.store.all():
            if item.get("state") == "pending" and not item.get("message_id"):
                self.preview(self.root / "episodes" / item["episode"])
            elif item.get("state") == "awaiting_note" and not item.get("note_prompt_id"):
                with locks.DECISION:  # a tap may be asking for this note right now
                    fresh = self.store.get(item["episode"]) or {}
                    if fresh.get("state") == "awaiting_note" and not fresh.get("note_prompt_id"):
                        self._ask_for_note(item["episode"])

    def tick(self, now: datetime | None = None) -> None:
        """Recover approvals, send the report, and advance the daily cycle."""
        self.recover()
        current = now or datetime.now(REPORT_TIMEZONE)
        current = current.astimezone(REPORT_TIMEZONE)
        if current.hour >= 8:
            marker = self.root / REPORT_DATE
            day = current.date().isoformat()
            if not marker.is_file() or marker.read_text(encoding="utf-8").strip() != day:
                from hivewood import verdict
                from hivewood.stats import YouTubeAnalytics

                api = YouTubeAnalytics(self.root)
                try:
                    api.verify_channel()
                    self._export_stats(api, current)  # the conclusions are read from it (T101)
                except AnalyticsError as exc:
                    log.warning("daily report failed: %s", exc)
                    if isinstance(exc, WrongChannelError):
                        self._channel_alert(day, str(exc))
                else:
                    story = week.report_line(self.root, current.date())
                    report = verdict.text(self.root, verdict.titles(self.root), story)
                    if report is not None:
                        self.telegram.send_message(self.owner_id, report)
                    marker.parent.mkdir(parents=True, exist_ok=True)
                    temp = marker.with_suffix(".tmp")
                    temp.write_text(day + "\n", encoding="utf-8")
                    temp.replace(marker)
                finally:
                    api.client.close()

        if current.weekday() == 6 and current.hour >= 8:
            self._weekly_note(current)

        self._edits(current)
        self._replies(current)

        from hivewood.cycle import DailyCycle

        if not (self.root / "research/queries.yaml").is_file():
            return
        DailyCycle(self).tick(current)

    def _channel_alert(self, day: str, reason: str) -> None:
        """Tell him once a day that the numbers stopped because the token is not the channel's."""
        marker = self.root / CHANNEL_ALERT_DATE
        if marker.is_file() and marker.read_text(encoding="utf-8").strip() == day:
            return
        self.telegram.send_message(
            self.owner_id, f"📊 Звіт і експорт цифр зупинено: {reason}. Нулі не пишу."
        )
        marker.parent.mkdir(parents=True, exist_ok=True)
        temp = marker.with_suffix(".tmp")
        temp.write_text(day + "\n", encoding="utf-8")
        temp.replace(marker)

    def _edits(self, current: datetime) -> None:
        """The producer's title and description edits (T27); never stops the day."""
        from hivewood import repack

        try:
            repack.tick(self, current)
        except (OSError, ValueError, TelegramError, yaml.YAMLError) as exc:
            log.warning("edits failed: %s", type(exc).__name__)

    def _replies(self, current: datetime) -> None:
        """His replies to comments the producer picked (T28); never stops the day."""
        from hivewood import reply

        try:
            reply.tick(self, current)
        except (OSError, ValueError, TelegramError, yaml.YAMLError) as exc:
            log.warning("replies failed: %s", type(exc).__name__)

    def _export_stats(self, api: Any, current: datetime) -> None:
        """Numbers for the producer and the director (T23); a failure never stops the day."""
        from hivewood.export import export

        try:
            export(api, self.root, current)
        except (AnalyticsError, OSError, ValueError, KeyError) as exc:
            log.warning("stats export failed: %s", type(exc).__name__)

    def _weekly_note(self, current: datetime) -> None:
        marker = self.root / WEEKLY_NOTE_WEEK
        week = current.strftime("%G-W%V")
        if marker.is_file() and marker.read_text(encoding="utf-8").strip() == week:
            return
        from hivewood.stats import YouTubeAnalytics
        from hivewood.weekly import build_note

        api = YouTubeAnalytics(self.root)
        try:
            note = build_note(api, self.root, current)
            # Kept for the producer, not sent: he asked for conclusions, not numbers (T101).
            _keep_note(self.root / WEEKLY_NOTES / f"{week}.md", note)
        except AnalyticsError as exc:
            log.warning("weekly note failed: %s", exc)
            return
        finally:
            api.client.close()
        marker.parent.mkdir(parents=True, exist_ok=True)
        temp = marker.with_suffix(".tmp")
        temp.write_text(week + "\n", encoding="utf-8")
        temp.replace(marker)

    def _answer(self, callback_id: str, text: str) -> None:
        """The small notice over a tapped button. Telegram refuses a late one; the decision
        still counts, and a failure here must not replay the tap for ever (T95)."""
        try:
            self.telegram.answer_callback(callback_id, text)
        except TelegramError as exc:
            log.warning("button not answered: %s", exc)

    def _button(self, update: Update) -> None:
        action, separator, episode_id = update.data.partition(":")
        from hivewood import audition, repack, reply

        if separator and (action in REASONS or action == OWN_WORDS[1]):
            self._reason(update, action, episode_id)
            return
        said = None
        if separator:
            said = builds.button(self, action, episode_id, update.message_id)
        if separator and said is None:
            said = repack.button(self, action, episode_id, update.message_id)
            if said is None:
                said = audition.button(self, action, episode_id, update.message_id)
            if said is None:
                said = reply.button(self, action, episode_id, update.message_id)
        if said is not None:
            self._answer(update.callback_id, said)
            return
        item = self.store.get(episode_id) if separator else None
        if (
            item is None
            or item.get("state") != "pending"
            or item.get("message_id") != update.message_id
            or action not in {"approve", "reject"}
        ):
            self._answer(update.callback_id, "Ця кнопка вже не активна.")
            return
        if action == "approve":
            self.store.approve(episode_id)
            self._answer(update.callback_id, "Епізод погоджено.")
            # he may still have assembly build it again, until it is released (F39)
            self.telegram.set_buttons(
                self.owner_id, int(update.message_id), [_rebuild_row(episode_id)]
            )
            self.telegram.send_message(self.owner_id, f"✅ {episode_id}: погоджено.")
            return
        self.store.await_note(episode_id)
        self._answer(update.callback_id, "Обери причину нижче.")
        self.telegram.remove_buttons(self.owner_id, int(update.message_id))
        self._ask_for_note(episode_id)

    def _ask_for_note(self, episode_id: str) -> None:
        """The reasons as buttons, his own words as the next message (T71)."""
        text = question(
            f"↩️ {episode_id} відхилено. Примітка піде сценаристу на переробку.",
            f"Своїми словами: напиши наступним повідомленням.\nЩо не так з {episode_id}?",
        )
        options = [*((label, key) for key, (label, _) in REASONS.items()), OWN_WORDS]
        buttons = [[(label, f"{key}:{episode_id}")] for label, key in options]
        message_id = self.telegram.send_message(self.owner_id, text, buttons=buttons)
        self.store.set_note_prompt(episode_id, message_id)

    def _reason(self, update: Update, action: str, episode_id: str) -> None:
        item = self.store.get(episode_id)
        if (
            item is None
            or item.get("state") != "awaiting_note"
            or item.get("note_prompt_id") != update.message_id
        ):
            self._answer(update.callback_id, "Ця кнопка вже не активна.")
            return
        if action == OWN_WORDS[1]:
            self._answer(update.callback_id, "Пиши наступним повідомленням.")
            return
        self._answer(update.callback_id, "Відхилено.")
        self._reject(item, REASONS[action][1])

    def _text(self, update: Update) -> None:
        """His own words: the note to a rejection, or a reply to a preview that rejects it."""
        note = update.text.strip()
        if not note:
            return
        items = self.store.all()
        awaiting = [entry for entry in items if entry.get("state") == "awaiting_note"]
        item = next(
            (entry for entry in awaiting if entry.get("note_prompt_id") == update.reply_to), None
        )
        if item is None and update.reply_to is not None:
            item = next(
                (
                    entry
                    for entry in items
                    if entry.get("state") == "pending"
                    and entry.get("message_id") == update.reply_to
                ),
                None,
            )
        if item is None and update.reply_to is None and len(awaiting) == 1:
            item = awaiting[0]  # the note as the next message, not only as a reply
        if item is not None:
            self._reject(item, note)
            return
        # T92: words that answer no video were dropped in silence; kept locally, and he is told
        path = self.root / NOTE_DIR / LOOSE_NOTES
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with path.open("a", encoding="utf-8") as notes:
            notes.write(f"{datetime.now(REPORT_TIMEZONE):%Y-%m-%d %H:%M} {note}\n")
        os.chmod(path, 0o600)
        self.telegram.send_message(self.owner_id, LOOSE_ANSWER)

    def _reject(self, item: dict[str, Any], note: str) -> None:
        """Keep the note locally, mark the episode rejected and take the buttons away."""
        episode_id = item["episode"]
        shown = item.get("note_prompt_id") or item.get("message_id")
        if shown:
            try:
                self.telegram.remove_buttons(self.owner_id, int(shown))
            except TelegramError as exc:
                log.warning("buttons not removed: %s", exc)
        path = self.root / NOTE_DIR / f"{episode_id}.txt"
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(path.parent, 0o700)
        path.write_text(note + "\n", encoding="utf-8")
        os.chmod(path, 0o600)
        note_ref = path.relative_to(self.root).as_posix()
        self.store.reject(episode_id, note_ref)
        self.telegram.send_message(
            self.owner_id, f"↩️ {episode_id}: відхилено, нотатку збережено локально."
        )


def run_service(root: Path, telegram: Telegram, owner_id: int) -> None:
    """One systemd service: the poller handles his taps at once, a second thread does the
    clock's long work (build, release), so the bot hears him while it works (T95)."""
    controller = BotController(root, telegram, owner_id)
    offsets = OffsetStore(root / OFFSET_FILE)
    stop = threading.Event()
    due = threading.Event()  # a tick is waiting; ticks do not pile up behind a long one
    controller.wake = due.set
    ticking = threading.Event()
    handling = threading.Event()
    code = code_fingerprint(root)

    def guarded(work: Callable[[], None]) -> bool:
        try:
            work()
            return True
        except (BotError, TelegramError, AnalyticsError, OSError) as exc:
            log.warning("bot work failed: %s", exc)
        except Exception as exc:
            # Keep the threads alive without logging potentially private payloads.
            log.error("bot work failed (%s)", type(exc).__name__)
        return False

    def worker() -> None:
        while not stop.is_set():
            if not due.wait(1):
                continue
            ticking.set()
            due.clear()
            try:
                guarded(controller.tick)
            finally:
                ticking.clear()

    def decide(update: Update) -> None:
        with locks.DECISION:
            controller.handle(update)
        offsets.save(update.update_id + 1)

    def poller() -> None:
        offset = offsets.load()
        while not stop.is_set():
            try:
                updates, next_offset = telegram.get_updates(offset)
                for update in updates:
                    handling.set()
                    try:
                        done = guarded(partial(decide, update))
                    finally:
                        handling.clear()
                    if not done:
                        break
                    offset = update.update_id + 1
                else:
                    # Skip unsupported update kinds only after all recognized events completed.
                    if next_offset is not None and (offset is None or next_offset > offset):
                        offset = next_offset
                        offsets.save(offset)
                    continue
            except (TelegramError, OSError) as exc:
                log.warning("Telegram polling failed: %s", exc)
            stop.wait(5)

    worker_thread = threading.Thread(target=worker, name="hivewood-worker", daemon=True)
    poll_thread = threading.Thread(target=poller, name="hivewood-poller", daemon=True)
    due.set()  # catch up once at startup or after sleep
    worker_thread.start()
    poll_thread.start()
    next_tick = time.time() + 900
    next_look = time.time() + 60
    try:
        while not stop.wait(1):
            now = time.time()
            if now >= next_tick:
                due.set()
                next_tick = now + 900
            if now < next_look or due.is_set() or ticking.is_set() or handling.is_set():
                continue
            next_look = now + 60
            if code_fingerprint(root) != code:
                # New code was pulled under a running bot: old code would misread the new
                # files (2026-12-04, growth.yaml). Exit idle; systemd starts the new code (T31).
                log.warning("code changed, exiting for systemd to restart the bot")
                raise SystemExit(CODE_CHANGED_EXIT)
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        worker_thread.join(timeout=2)
        poll_thread.join(timeout=2)


CODE_CHANGED_EXIT = 3


def code_fingerprint(root: Path) -> tuple[tuple[str, int, int], ...]:
    """Path, size and mtime of the bot's own code and project file."""
    files = sorted((root / "src" / "hivewood").rglob("*.py")) + [root / "pyproject.toml"]
    marks = []
    for path in files:
        try:
            info = path.stat()
        except OSError:
            continue
        marks.append((path.relative_to(root).as_posix(), info.st_size, info.st_mtime_ns))
    return tuple(marks)


def _keep_note(path: Path, note: str) -> None:
    """Write the weekly note atomically, so a reader never sees half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(note.rstrip("\n") + "\n", encoding="utf-8")
    temp.replace(path)
