"""Scheduled daily production and approval cycle (T19, architecture section 3)."""

from __future__ import annotations

import datetime as dt
import logging
import re
import subprocess
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import yaml

from hivewood import builds, locks, short
from hivewood.bot import BotController
from hivewood.episode import EPISODE_FILE, fit_poses
from hivewood.telegram import TelegramError

BERLIN = ZoneInfo("Europe/Berlin")
RELEASE_ALERT_AFTER = 3  # failed ticks, about half an hour
IDEAS_DIR = Path("ideas")
EPISODES_DIR = Path("episodes")
RESEARCH_DIR = Path("research")
log = logging.getLogger("hivewood.cycle")
AUTO_REWORKS = 2  # rewrites from a failed review before the day's slot is given up


class CycleError(RuntimeError):
    """A daily stage failed; messages avoid model output, notes, and secrets."""


class DailyCycle:
    def __init__(self, bot: BotController):
        self.bot = bot
        self.root = bot.root.resolve()

    def tick(self, now: dt.datetime) -> None:
        current = now.astimezone(BERLIN)
        try:
            release = self._release_time()
            self._rejections(current)
            # Every tick: today's reel from its slot on, yesterday's unreleased one at once (T94).
            self._release(current, release)
            self._builds(current)  # held episodes: his tap, or the hourly try (T96)
            if current.time() >= dt.time(6):
                self._monitor(current)
            if current.time() >= dt.time(6, 30):
                episode = self._write_episode(current)
            else:
                episode = self._episode_for(current.date())
            if episode is not None and current.time() >= dt.time(7):
                queued = self.bot.store.get(episode.parent.name)
                if queued is None or queued.get("state") not in {"dropped", "released", "building"}:
                    ready = True
                    if self._needs_build(episode):
                        ready = self._build(episode, current)
                    if ready and current.time() >= dt.time(8):
                        self._preview(episode)
            if current.time() >= release and current.weekday() == 5:
                self._sunday(current)  # Saturday: the Sunday episode (T68)
        except CycleError as exc:
            # The alert names only the stage; the cause and its traceback go to the local
            # journal, so the next stop is read there instead of being re-run by hand (T31).
            cause = exc.__context__ or exc
            log.error(
                "daily cycle stopped: %s", exc, exc_info=(type(cause), cause, cause.__traceback__)
            )
            self._alert_once(current.date(), str(exc))

    def _release_time(self) -> dt.time:
        """The daily release time, Berlin, from growth.yaml (T26)."""
        from hivewood import growth

        try:
            return growth.load(self.root).release
        except growth.GrowthError:
            raise CycleError("growth.yaml is not valid, run `hivewood validate`") from None

    def _monitor(self, now: dt.datetime) -> Path:
        path = self.root / RESEARCH_DIR / f"{now.date().isoformat()}.yaml"
        if not path.is_file():
            from hivewood.monitor import run

            try:
                run(self.root, now=now)
            except Exception as exc:
                raise CycleError(f"monitor failed ({type(exc).__name__})") from None
        self._commit([path], f"research {now.date().isoformat()}")
        return path

    def _write_episode(self, now: dt.datetime) -> Path | None:
        from hivewood import writers
        from hivewood.brain import Brain

        day = now.date()
        path = self._episode_for(day)  # the live one: dropped episodes are skipped
        if path is not None and self._long(path):
            return path  # the Sunday episode was written and checked on Saturday (T68)
        if path is not None:
            kept = self._assess_episode(path)
            if kept is not None:
                return kept
        snapshot = self.root / RESEARCH_DIR / f"{day.isoformat()}.yaml"
        if not snapshot.is_file():
            raise CycleError("today's research snapshot is missing")
        ideas_path = self.root / IDEAS_DIR / f"{day.isoformat()}.yaml"
        if ideas_path.is_file():
            ideas = yaml.safe_load(ideas_path.read_text(encoding="utf-8")) or []
        else:
            moment = self._moment(day, snapshot)
            try:
                ideas = writers.ideas(Brain(self.root), snapshot, moment)
            except Exception as exc:
                raise CycleError(f"ideas failed ({type(exc).__name__})") from None
            ideas_path.parent.mkdir(parents=True, exist_ok=True)
            ideas_path.write_text(
                yaml.safe_dump(ideas, allow_unicode=True, sort_keys=False), encoding="utf-8"
            )
        if not isinstance(ideas, list) or not ideas:
            raise CycleError("ideas file has no usable ideas")

        # The day's slot is always filled: an idea that fails review (after its reworks)
        # is dropped and the next idea of the day is written, until one passes.
        brain = Brain(self.root)
        for idea in ideas[self._tried_today(day) :]:
            episode_id = self._next_id(day)
            try:
                episode_path = writers.script(brain, idea, episode_id, day)
            except Exception as exc:
                raise CycleError(f"script failed ({type(exc).__name__})") from None
            if isinstance(idea, dict) and idea.get("moment"):
                self._told(day, int(idea["moment"]), episode_id)
            kept = self._assess_episode(episode_path, ideas_path)
            if kept is not None:
                return kept
        raise CycleError("no idea of today passed the script review; the slot is empty")

    def _moment(self, day: dt.date, snapshot: Path):
        """The day's moment of the week's story (T67). On Monday the week is planned first,
        or on Tuesday or Wednesday when that failed (T99): without a plan Sunday has no long
        episode. On later days the past moments whose reel left the plan are noted. A plan
        that cannot be made or read leaves the day's reel alone, never stops the cycle."""
        from hivewood import week
        from hivewood.brain import Brain

        try:
            if week.load(self.root, day) is None:
                if day.weekday() > week.LAST_PLAN_DAY:
                    return None
                plan = self._plan_week(Brain(self.root), snapshot, day)
                self._commit([week.save(self.root, plan)], f"week {plan['week']}")
            states = {str(i.get("episode")): str(i.get("state")) for i in self.bot.store.all()}
            changed = week.settle(self.root, day, states)
            if changed is not None:
                self._commit([changed], f"week {week.week_id(day)} left")
            return week.today(self.root, day)
        except CycleError:
            raise
        except Exception as exc:
            log.warning(
                "week plan: %s: %s; today's reel stands alone",
                type(exc).__name__,
                exc,
                exc_info=True,
            )
            return None

    def _plan_week(self, brain: Any, snapshot: Path, day: dt.date) -> dict[str, Any]:
        """The week's plan, asked twice. After the last day it may be made he is told that
        this Sunday has no long episode (T99)."""
        from hivewood import week

        try:
            return week.plan(brain, snapshot, day)
        except Exception as exc:
            log.warning("week plan: %s: %s; asked once more", type(exc).__name__, exc)
        try:
            return week.plan(brain, snapshot, day)
        except Exception:
            if day.weekday() == week.LAST_PLAN_DAY:
                self.bot.telegram.send_message(
                    self.bot.owner_id,
                    f"ℹ️ План тижня {week.week_id(day)} не склався за три дні: цієї неділі "
                    "довгої серії не буде, вийде звичайний ролик. Робити нічого не треба.",
                )
            raise

    def _told(self, day: dt.date, n: int, episode_id: str) -> None:
        from hivewood import week

        try:
            changed = week.told(self.root, day, n, episode_id)
        except week.WeekError as exc:
            log.warning("week plan: %s", exc)
            return
        if changed is not None:
            self._commit([changed], f"week {week.week_id(day)} moment {n}")

    @staticmethod
    def _long(path: Path) -> bool:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            return False
        return isinstance(data, dict) and data.get("format") == "long"

    def _sunday(self, now: dt.datetime) -> None:
        """Saturday after the release: the week's Sunday episode written, built and sent for
        his look (T68). One try a week: a failure is told once, and Sunday takes a reel."""
        from brain.claude import ClaudeAuthError, ClaudeLimitError

        from hivewood import sunday, week
        from hivewood.brain import Brain

        day = now.date()
        try:
            plan = week.load(self.root, day)
        except week.WeekError:
            return
        if plan is None:
            return
        marker = self.root / "work/sunday" / f"{plan['week']}.failed"
        if marker.is_file():
            return
        path = sunday.existing(self.root, day + dt.timedelta(days=1))
        try:
            if path is None:
                states = {str(i.get("episode")): str(i.get("state")) for i in self.bot.store.all()}
                path = sunday.write(Brain(self.root), day, states)
                self._commit([path], f"episode {path.parent.name} (week {plan['week']})")
            queued = self.bot.store.get(path.parent.name)
            if queued is not None and queued.get("state") in {"dropped", "released", "building"}:
                return
            if self._needs_build(path) and not self._build(path, now):
                return
            self._preview(path)
        except (ClaudeAuthError, ClaudeLimitError):
            log.warning("sunday episode: Claude is blocked; next tick tries again")
        except Exception as exc:
            why = str(exc) if isinstance(exc, CycleError) else type(exc).__name__
            log.error("sunday episode failed: %s", why, exc_info=True)
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text(why, encoding="utf-8")
            if path is not None:
                self.bot.store.record_dropped(path.parent.name)
            self.bot.telegram.send_message(
                self.bot.owner_id,
                f"⚠️ Недільну серію {plan['week']} не зроблено ({why[:200]}); "
                "у неділю вийде звичайний ролик.",
            )

    def _tried_today(self, day: dt.date) -> int:
        """How many episodes of the day were already written (each took one idea)."""
        count = 0
        for path in (self.root / EPISODES_DIR).glob(f"*/{EPISODE_FILE}"):
            try:
                data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                continue
            count += data.get("date") == day and data.get("format") != "long"
        return count

    def _assess_episode(self, episode_path: Path, ideas_path: Path | None = None) -> Path | None:
        from hivewood import writers
        from hivewood.brain import Brain

        brain = Brain(self.root)
        review_path = episode_path.parent / "review.yaml"
        try:
            verdict = (
                yaml.safe_load(review_path.read_text(encoding="utf-8"))
                if review_path.is_file()
                else writers.review(brain, episode_path)
            )
            if not isinstance(verdict, dict):
                raise ValueError("review must be a mapping")
        except Exception as exc:
            raise CycleError(f"script review failed ({type(exc).__name__})") from None
        paths = [episode_path, review_path]
        if ideas_path is not None:
            paths.insert(0, ideas_path)
        for _ in range(AUTO_REWORKS):
            if verdict.get("pass"):
                break
            # A failed review is not the end of the slot: the script is rewritten from the
            # review's own findings and judged again, before anything is dropped.
            try:
                writers.rework(brain, episode_path, self._review_note(verdict))
                verdict = writers.review(brain, episode_path)
            except Exception as exc:
                raise CycleError(f"script rework failed ({type(exc).__name__})") from None
        if not verdict.get("pass"):
            episode_id = episode_path.parent.name
            self._commit(paths, f"episode {episode_id}")
            self.bot.store.record_dropped(episode_id)
            self.bot.telegram.send_message(
                self.bot.owner_id,
                f"⛔ {episode_id}: перевірка сценарію не пройдена; беру наступну ідею.",
            )
            return None
        self._commit(paths, f"episode {episode_path.parent.name}")
        return episode_path

    @staticmethod
    def _review_note(verdict: dict) -> str:
        """The rework note from a failed review: what broke, and the weakest items' reasons."""
        lines = [
            f"The review failed the script: {verdict.get('total')} of {verdict.get('bar')} needed."
        ]
        for rule in verdict.get("rules") or ():
            if not rule.get("ok"):
                lines.append(f"Broken rule {rule.get('id')}: {rule.get('why')}")
        weakest = set(verdict.get("weakest") or ())
        for item in verdict.get("items") or ():
            if item.get("id") in weakest:
                lines.append(f"Weak {item.get('id')}: {item.get('why')}")
        flow = (verdict.get("flow") or {}).get("why")
        if flow:
            lines.append(f"Flow: {flow}")
        cut = verdict.get("short") or {}
        if cut.get("mark", 2) < 2:
            lines.append(f"The short version (the lines marked `short`): {cut.get('why')}")
        lines.append("Fix exactly these, keep what already works, keep the same source.")
        return "\n".join(lines)

    def _preview(self, episode_path: Path) -> None:
        item = self.bot.store.get(episode_path.parent.name)
        if item is None or (item.get("state") == "pending" and not item.get("message_id")):
            try:
                self.bot.preview(episode_path)
            except Exception as exc:
                raise CycleError(f"Telegram preview failed ({type(exc).__name__})") from None

    def _needs_build(self, episode_path: Path) -> bool:
        """T59: a reel is built once, not every tick; the video he saw is the one released.
        Every build runs beats and the director on Claude. Both versions count (T100)."""
        videos = self._videos(episode_path)
        return not all(v.is_file() for v in (videos if short.marked(episode_path) else videos[:1]))

    def _videos(self, episode_path: Path) -> list[Path]:
        """Where the long version's video goes, and the short one's (T100)."""
        from hivewood.build import OUT, VIDEO

        name = episode_path.parent.name
        return [self.root / OUT / n / VIDEO for n in (name, short.version_id(name))]

    def _clear(self, episode_path: Path) -> None:
        """The next build makes every version anew."""
        for video in self._videos(episode_path):
            video.unlink(missing_ok=True)

    def _build(
        self, episode_path: Path, now: dt.datetime | None = None, renderer: str | None = None
    ) -> bool:
        """Voice and render each version of the episode that has no video: the long one, then
        the short one for YouTube (T100), one at a time. False when one got no video and the
        episode now waits for him or for the next try (T96), which makes only what is missing.
        `renderer` defaults to growth.yaml's."""
        from hivewood import growth, new_place

        if renderer is None:
            try:
                renderer = growth.load(self.root).render
            except growth.GrowthError:
                raise CycleError("growth.yaml is not valid, run `hivewood validate`") from None
        # T85: a new place is drawn first, alone, and committed with the episode at once
        try:
            drew = new_place.draw(self.root, episode_path)
        except Exception as exc:
            raise CycleError(f"new place failed ({type(exc).__name__})") from None
        if drew:
            self._commit([episode_path], f"place of {episode_path.parent.name}")
        from hivewood.timing import LengthError

        now, episode_id = now or dt.datetime.now(BERLIN), episode_path.parent.name
        long_video, short_video = self._videos(episode_path)
        if not long_video.is_file():
            try:
                if self._fit(episode_path):  # T90: its tempo goes in with the episode at once
                    self._commit([episode_path], f"tempo of {episode_id}")
            except LengthError as exc:
                raise CycleError(f"{episode_id}: {exc}") from None
            why, blocked = self._render(episode_path, renderer)
            if why:
                builds.failed(self.bot, episode_id, why, blocked, now)
                return False
        # Written after the long version's tempo is known: both share the voice clips.
        cut = None if short_video.is_file() else short.write(self.root, episode_path)
        if cut is not None:
            try:
                self._fit(cut)
            except LengthError as exc:
                self._no_short(episode_path, exc)
                return True
            why, blocked = self._render(cut, renderer)
            if why:
                builds.failed(self.bot, episode_id, f"коротка версія, {why}", blocked, now)
                return False
        return True

    def _fit(self, path: Path) -> bool:
        """Voice one version to its length; True when its tempo changed."""
        from hivewood.timing import LengthError, fit
        from hivewood.voices import run_apart as voices

        try:
            return fit(path, self.root, voices)
        except LengthError:
            raise
        except Exception as exc:
            raise CycleError(f"build failed ({type(exc).__name__})") from None

    def _render(self, path: Path, renderer: str) -> tuple[str, str]:
        """Render and check one voiced version: why it has no video (empty: it has one) and
        the line for him when Claude is blocked. A video that is there has passed its check."""
        from hivewood.build import OUT, VIDEO, make
        from hivewood.check import run as check

        made = self.root / OUT / path.parent.name / VIDEO
        try:
            video, failed = make(self.root, path, renderer)
            if video is None:
                return str(failed), failed.blocked
            failures = [item.name for item in check(path, self.root) if not item.ok]
        except Exception as exc:
            made.unlink(missing_ok=True)
            raise CycleError(f"build failed ({type(exc).__name__})") from None
        if failures:
            made.unlink(missing_ok=True)
            return "output checks failed: " + ", ".join(failures), ""
        return "", ""

    def _no_short(self, episode_path: Path, why: Exception) -> None:
        """No tempo makes the voiced short version 20-30 s long: the finished long one goes to
        every platform, as before T100, rather than the day stopping."""
        episode_id = episode_path.parent.name
        log.warning("%s: no short version: %s", episode_id, why)
        episode = yaml.safe_load(episode_path.read_text(encoding="utf-8"))
        episode.pop(short.KEY, None)
        text = yaml.safe_dump(episode, allow_unicode=True, sort_keys=False)
        episode_path.write_text(text, encoding="utf-8")
        self._commit([episode_path], f"no short version of {episode_id}")
        said = "її рядки не вкладаються у 20-30 секунд. Довга піде на всі платформи"
        try:
            self.bot.telegram.send_message(
                self.bot.owner_id, f"ℹ️ {episode_id}: короткої версії не буде, {said}."
            )
        except TelegramError as exc:
            log.warning("no short version of %s, not told: %s", episode_id, exc)

    def _builds(self, now: dt.datetime) -> None:
        """Every held episode that is due, one at a time: what he tapped for, or assembly again
        an hour after the last failure (T96). Success sends the usual preview."""
        for item in self.bot.store.all():
            if item.get("state") != "building":
                continue
            episode_id = str(item.get("episode", ""))
            with locks.DECISION:  # from here on a tap hears "already building"
                job = builds.load(self.root, episode_id)
                if not job.due(now):
                    continue
                job.want = job.want or "assembly"
                builds.save(self.root, episode_id, job)
            self._held(episode_id, job, now)

    def _held(self, episode_id: str, job: builds.Job, now: dt.datetime) -> None:
        from hivewood.build import write_fallback_note

        path = self.root / EPISODES_DIR / episode_id / EPISODE_FILE
        if job.anew:
            self._clear(path)
            job.anew = False
            builds.save(self.root, episode_id, job)
        try:
            # our render only for his tap; else assembly, whatever growth.yaml says by now
            if not self._build(path, now, job.want):
                return
        except CycleError as exc:
            log.error("%s: %s", episode_id, exc)
            builds.failed(self.bot, episode_id, str(exc), "", now)
            return
        if job.want == "own":
            write_fallback_note(self.root, episode_id, job.reason)
        builds.finished(self.bot, episode_id)
        self.bot.store.rebuilt(episode_id, now.date().isoformat())
        self._preview(path)

    def _rejections(self, now: dt.datetime) -> None:
        for item in self.bot.store.all():
            state = item.get("state")
            if state == "reworking":  # a restart cut it: build what the episode now says
                episode_id = str(item.get("episode", ""))
                self.bot.store.count_rework(episode_id)
                self._clear(self.root / EPISODES_DIR / episode_id / EPISODE_FILE)
                builds.failed(self.bot, episode_id, "переробка перервалася", "", now)
                continue
            if state != "rejected":
                continue
            episode_id = str(item.get("episode", ""))
            episode_path = self.root / EPISODES_DIR / episode_id / EPISODE_FILE
            if self._long(episode_path):  # no rework of the Sunday episode: a reel takes Sunday
                self.bot.store.drop(episode_id)
                self.bot.telegram.send_message(
                    self.bot.owner_id,
                    f"⏭️ {episode_id}: недільну серію знято; у неділю вийде звичайний ролик.",
                )
                continue
            try:
                episode = yaml.safe_load(episode_path.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                episode = {}
            if episode.get("date") != now.date():
                self.bot.store.drop(episode_id)
                self.bot.telegram.send_message(
                    self.bot.owner_id,
                    f"⏭️ {episode_id}: день завершився, переробку не запускаю.",
                )
                continue
            if int(item.get("rework_count", 0)) >= 1:
                self.bot.store.drop(episode_id)
                self.bot.telegram.send_message(
                    self.bot.owner_id,
                    f"⏭️ {episode_id}: друге відхилення, знімаю; напишу іншу серію.",
                )
                continue
            note_path = self.root / str(item.get("note_file", ""))
            if not note_path.is_file() or not episode_path.is_file():
                self.bot.store.drop(episode_id)
                raise CycleError(f"rework inputs missing for {episode_id}")
            self._rework(episode_path, note_path.read_text("utf-8"), now)

    def _rework(self, episode_path: Path, note: str, now: dt.datetime) -> None:
        """His note on one reel. A note on the picture keeps every word (T98). A rework that
        fails never throws his reel away: the old one comes back, or the new one waits."""
        from hivewood import writers
        from hivewood.brain import Brain

        episode_id = episode_path.parent.name
        review_path = episode_path.parent / "review.yaml"
        old = {p: p.read_bytes() for p in (episode_path, review_path) if p.is_file()}
        self.bot.store.begin_rework(episode_id)
        try:
            picture = writers.about_picture(Brain(self.root), note)
            why = ""
            if not picture:
                writers.rework(Brain(self.root), episode_path, note)
                if not writers.review(Brain(self.root), episode_path).get("pass"):
                    why = "новий текст не пройшов перевірку"
        except Exception as exc:
            log.error("%s: rework failed", episode_id, exc_info=True)
            why = f"сценарист не впорався ({type(exc).__name__})"
        if why:
            for path, content in old.items():
                path.write_bytes(content)
            self.bot.store.reopen_for_rework(episode_id)
            self.bot.telegram.send_message(
                self.bot.owner_id,
                f"⚠️ {episode_id}: {why}. Повертаю попередню версію: погодь її, "
                "або відхили, тоді напишу іншу серію.",
            )
            self.bot.preview(episode_path)
            return
        self._clear(episode_path)  # both versions follow the note
        try:
            built = self._build(episode_path, now)
            self._commit([episode_path, review_path], f"rework {episode_id}")
        except CycleError as exc:
            log.error("%s: %s", episode_id, exc)
            self.bot.store.count_rework(episode_id)
            builds.failed(self.bot, episode_id, str(exc), "", now)
            return
        if not built:  # held: he has the question, the preview comes later
            self.bot.store.count_rework(episode_id)
            return
        self.bot.store.reopen_for_rework(episode_id)
        self.bot.preview(episode_path)
        kept = " Текст не змінював, зібрав картинку наново." if picture else ""
        self.bot.telegram.send_message(
            self.bot.owner_id, f"🔁 {episode_id}: перероблений епізод надіслано на перегляд.{kept}"
        )

    def _release(self, now: dt.datetime, at: dt.time) -> None:
        from hivewood.release import HalfReleased, ReleaseError, hand_over

        for item in self.bot.store.all():
            if item.get("state") != "approved":
                continue
            episode_id = str(item.get("episode", ""))
            path = self.root / EPISODES_DIR / episode_id / EPISODE_FILE
            try:
                episode = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                continue
            day = episode.get("date")
            # An episode held for its video (T96) is as fresh as the day it was built.
            built = item.get("built_on")
            fresh = max(day, dt.date.fromisoformat(built)) if built else day
            due = day == now.date() and now.time() >= at
            late = day < now.date() and fresh >= now.date() - dt.timedelta(days=1)
            if not due and not late:
                continue
            # A pose the hero cannot take (a check newer than the approval) is fitted, not a stop.
            if fitted := fit_poses(path, self.root):
                log.warning("%s: poses fitted before release: %s", episode_id, "; ".join(fitted))
                self._commit([path], f"fit poses {episode_id}")
            # A slot missed by more than the hour `prepare` allows (the machine or network was
            # down) is released now: late beats a cycle that stops on it every tick.
            slot = dt.datetime.combine(day, at, BERLIN)
            release_at = max(slot, now.astimezone(BERLIN).replace(microsecond=0)).isoformat()
            try:
                out = hand_over(
                    path, self.root, release_at=release_at, now=now, queue=self.bot.store
                )
            except ReleaseError as exc:
                if isinstance(exc, HalfReleased):  # from now on nothing rebuilds the pair
                    self.bot.store.half_released(episode_id, exc.tag)
                self._release_failed(episode_id, exc)
                continue  # tried again on the next tick; the rest of the cycle goes on
            self._failures(episode_id).unlink(missing_ok=True)
            self.bot.store.released(episode_id, *(version.tag for version in out))
            if message_id := item.get("message_id"):  # nothing to rebuild any more
                self._unbutton(int(message_id))
            said = f"🚀 {episode_id}: передано у postpilot."
            if len(out) > 1:  # T100
                said = (
                    f"🚀 {episode_id}: обидві версії передано у postpilot. Коротка йде на YouTube,"
                    " довга на TikTok, Facebook та Instagram."
                )
            self.bot.telegram.send_message(self.bot.owner_id, said)

    def _unbutton(self, message_id: int) -> None:
        try:
            self.bot.telegram.remove_buttons(self.bot.owner_id, message_id)
        except TelegramError as exc:
            log.warning("buttons not removed: %s", exc)

    def _failures(self, episode_id: str) -> Path:
        return self.root / "work/telegram" / f"release-failed-{episode_id}"

    def _release_failed(self, episode_id: str, exc: Exception) -> None:
        """Count the failed ticks; he hears once, when a retry is clearly not enough (T94)."""
        log.error("%s: release failed: %s", episode_id, exc)
        marker = self._failures(episode_id)
        count = int(marker.read_text(encoding="utf-8")) if marker.is_file() else 0
        count += 1
        if count == RELEASE_ALERT_AFTER:
            self.bot.telegram.send_message(
                self.bot.owner_id,
                f"⚠️ {episode_id} не випускається вже {count} рази поспіль. Пробую далі кожні "
                "15 хвилин.\nПричина: journalctl --user -u hivewood -n 80",
            )
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(str(count), encoding="utf-8")

    def _episode_for(self, day: dt.date) -> Path | None:
        for path in sorted((self.root / EPISODES_DIR).glob(f"*/{EPISODE_FILE}")):
            try:
                data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                continue
            if data.get("date") == day:
                queued = self.bot.store.get(path.parent.name)
                if queued and queued.get("state") == "dropped":
                    continue  # its slot went to the next idea
                return path
        return None

    def _next_id(self, day: dt.date) -> str:
        numbers = []
        for path in (self.root / EPISODES_DIR).iterdir():
            match = re.match(r"^(\d+)-", path.name)
            if match:
                numbers.append(int(match.group(1)))
        sequence = max(numbers, default=0) + 1
        return f"{sequence:03d}-{day:%Y%m%d}"

    def _commit(self, paths: list[Path], message: str) -> None:
        if any(path.name == EPISODE_FILE for path in paths):
            from hivewood import guests, new_place

            paths = [*paths, *guests.paths(self.root)]  # the jar an episode filled (T81)
            paths = [*paths, *new_place.paths(self.root)]  # a place drawn for it (T85)
        relative = [path.relative_to(self.root).as_posix() for path in paths]
        with locks.REPO:
            try:
                status = subprocess.run(
                    ["git", "status", "--porcelain", "--", *relative],
                    cwd=self.root,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                if not status.stdout.strip():
                    return
                subprocess.run(
                    ["git", "add", "--", *relative], cwd=self.root, capture_output=True, check=True
                )
                subprocess.run(
                    ["git", "commit", "--only", "-m", f"content: {message}", "--", *relative],
                    cwd=self.root,
                    capture_output=True,
                    check=True,
                )
            except (OSError, subprocess.CalledProcessError) as exc:
                log.error("git: %s", getattr(exc, "stderr", None) or exc)
                raise CycleError("could not commit generated content") from None

    def _alert_once(self, day: dt.date, message: str) -> None:
        marker = self.root / "work/telegram" / f"cycle-error-{day.isoformat()}"
        if marker.is_file() and marker.read_text(encoding="utf-8") == message:
            return
        text = f"⚠️ Щоденний цикл зупинився: {message}\nПричина: journalctl --user -u hivewood -n 80"
        self.bot.telegram.send_message(self.bot.owner_id, text)
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(message, encoding="utf-8")
