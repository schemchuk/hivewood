"""T96, spec F39: our render only on his tap, assembly rebuild at will, the hourly try."""

import datetime as dt
from dataclasses import replace
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml

import hivewood.build
import hivewood.check
import hivewood.timing
import hivewood.voices
from hivewood import builds
from hivewood.bot import BotController
from hivewood.build import StageError
from hivewood.cycle import DailyCycle
from test_bot import EPISODE, OWNER, FakeTelegram, callback, get_state, init_repo

BERLIN = ZoneInfo("Europe/Berlin")
NOON = dt.datetime(2026, 11, 30, 12, 0, tzinfo=BERLIN)  # the fixture episode's day


class Telegram(FakeTelegram):
    """Every message gets its own id, so a button's message can be told apart."""

    def send_video(self, chat_id, path, caption, buttons):
        super().send_video(chat_id, path, caption, buttons)
        return 40 + len(self.videos)

    def send_message(self, chat_id, text, *, buttons=None):
        super().send_message(chat_id, text, buttons=buttons)
        return 100 + len(self.messages)


class Renderers:
    """`build.make` faked: assembly fails while `broken`; `calls` keeps who was asked."""

    def __init__(self, root: Path):
        self.root = root
        self.broken = True
        self.calls = []

    def __call__(self, root, episode_path, renderer):
        self.calls.append(renderer)
        video = self.root / "out" / EPISODE / "video.mp4"
        if renderer == "assembly" and self.broken:
            video.unlink(missing_ok=True)
            return None, StageError("director", "shot 3")
        video.write_bytes(renderer.encode())
        return video, None


@pytest.fixture
def setup(tmp_path, monkeypatch):
    init_repo(tmp_path)
    make = Renderers(tmp_path)
    monkeypatch.setattr(hivewood.build, "make", make)
    monkeypatch.setattr(hivewood.check, "run", lambda *a: [])
    monkeypatch.setattr(hivewood.timing, "fit", lambda *a: False)
    monkeypatch.setattr(hivewood.voices, "run_apart", lambda *a: 0)
    telegram = Telegram()
    bot = BotController(tmp_path, telegram, OWNER)
    return tmp_path, bot, DailyCycle(bot), telegram, make


def episode(root):
    return root / "episodes" / EPISODE / "episode.yaml"


def tap(bot, data, message_id):
    bot.handle(replace(callback(data), message_id=message_id))


def questions(telegram):
    return [m for m in telegram.messages if m[2]]


def fail_first(root, cycle):
    """The day's first build fails; returns the question's message id."""
    (root / "out" / EPISODE / "video.mp4").unlink()  # the fixture's ready one
    assert cycle._build(episode(root), NOON, "assembly") is False
    return builds.load(root, EPISODE).asked


def test_a_failed_assembly_leaves_no_video_and_asks_once(setup):
    root, bot, cycle, telegram, make = setup
    asked = fail_first(root, cycle)
    assert get_state(root)["state"] == "building"
    assert telegram.videos == [] and make.calls == ["assembly"]
    [(_, text, buttons)] = questions(telegram)
    assert "shot 3" in text and text.endswith(f"Що робити з {EPISODE}?")
    assert [row[0][1] for row in buttons] == [f"rebuild:{EPISODE}", f"own:{EPISODE}"]
    assert asked == 101


def test_assembly_tries_again_each_hour_and_he_is_reminded_after_three(setup):
    root, bot, cycle, telegram, make = setup
    fail_first(root, cycle)
    cycle._builds(NOON + dt.timedelta(minutes=45))
    assert make.calls == ["assembly"]  # not yet
    for hour in (1, 2):
        cycle._builds(NOON + dt.timedelta(hours=hour))
    assert make.calls == ["assembly"] * 3 and len(questions(telegram)) == 1
    cycle._builds(NOON + dt.timedelta(hours=3))  # three failed tries since the message
    assert len(questions(telegram)) == 2 and "спроб: 4" in questions(telegram)[-1][1]
    assert (OWNER, 101) in telegram.removed  # one live question
    assert "own" not in make.calls  # time alone never starts our render


def test_a_later_success_sends_the_usual_preview(setup):
    root, bot, cycle, telegram, make = setup
    asked = fail_first(root, cycle)
    make.broken = False
    cycle._builds(NOON + dt.timedelta(hours=1))
    assert get_state(root)["state"] == "pending" and get_state(root)["message_id"] == 41
    assert get_state(root)["built_on"] == "2026-11-30"
    assert len(telegram.videos) == 1 and (OWNER, asked) in telegram.removed
    assert not (root / builds.DIR / f"{EPISODE}.json").exists()


def test_the_wait_survives_a_restart(setup):
    root, bot, cycle, telegram, make = setup
    fail_first(root, cycle)
    again = DailyCycle(BotController(root, telegram, OWNER))
    again._builds(NOON + dt.timedelta(minutes=30))
    assert len(make.calls) == 1
    again._builds(NOON + dt.timedelta(hours=1))
    assert len(make.calls) == 2


def test_our_render_runs_only_after_his_tap(setup):
    root, bot, cycle, telegram, make = setup
    woken = []
    bot.wake = lambda: woken.append(True)
    asked = fail_first(root, cycle)
    tap(bot, f"own:{EPISODE}", asked)
    assert woken and telegram.answered[-1][1] == "Збираю нашим рендером."
    assert make.calls == ["assembly"]  # the poller builds nothing itself
    tap(bot, f"rebuild:{EPISODE}", asked)
    assert telegram.answered[-1][1] == "Уже збираю."
    cycle._builds(NOON)
    assert make.calls == ["assembly", "own"]
    assert "Запасна збірка за твоєю кнопкою" in telegram.videos[0][2]
    assert get_state(root)["state"] == "pending"


def test_his_rebuild_that_fails_is_answered_at_once(setup):
    root, bot, cycle, telegram, make = setup
    asked = fail_first(root, cycle)
    tap(bot, f"rebuild:{EPISODE}", asked)
    cycle._builds(NOON)
    assert len(questions(telegram)) == 2


def test_rebuild_works_again_and_again_and_voids_the_old_approval(setup):
    root, bot, cycle, telegram, make = setup
    make.broken = False
    bot.preview(episode(root))
    bot.handle(callback(f"approve:{EPISODE}"))
    for n in range(3):
        shown = get_state(root)["message_id"]
        tap(bot, f"rebuild:{EPISODE}", shown)
        assert get_state(root)["state"] == "building"  # nothing to release meanwhile
        tap(bot, f"approve:{EPISODE}", shown)
        assert get_state(root)["state"] == "building"
        cycle._builds(NOON)
        assert get_state(root)["state"] == "pending" and len(telegram.videos) == n + 2
    tap(bot, f"approve:{EPISODE}", 41)  # the first preview's button
    assert get_state(root)["state"] == "pending"
    assert make.calls == ["assembly"] * 3


def test_a_released_episode_refuses_a_rebuild(setup):
    root, bot, cycle, telegram, make = setup
    bot.preview(episode(root))
    bot.handle(callback(f"approve:{EPISODE}"))
    bot.store.released(EPISODE, f"reel/{EPISODE}")
    tap(bot, f"rebuild:{EPISODE}", 41)
    assert telegram.answered[-1][1] == "Уже випущено, не перезбираю."
    assert get_state(root)["state"] == "released" and make.calls == []


def test_a_build_that_breaks_waits_like_a_failed_assembly(setup, monkeypatch):
    root, bot, cycle, telegram, make = setup
    fail_first(root, cycle)

    def broken(*args):
        raise RuntimeError("disk")

    monkeypatch.setattr(hivewood.build, "make", broken)
    cycle._builds(NOON + dt.timedelta(hours=1))
    job = builds.load(root, EPISODE)
    assert (job.want, job.failures) == ("", 2) and get_state(root)["state"] == "building"


def test_a_logged_out_claude_is_in_the_question(setup, monkeypatch):
    from hivewood.brain import AUTH_MESSAGE

    root, bot, cycle, telegram, make = setup
    failed = StageError("beats", "BrainAuthError", AUTH_MESSAGE)
    monkeypatch.setattr(hivewood.build, "make", lambda *a: (None, failed))
    fail_first(root, cycle)
    assert AUTH_MESSAGE in questions(telegram)[0][1]


def test_a_reel_built_late_is_still_released(setup, monkeypatch):
    from hivewood import release

    root, bot, cycle, telegram, make = setup
    fail_first(root, cycle)
    make.broken = False
    later = NOON + dt.timedelta(days=3)
    cycle._builds(later)
    bot.handle(callback(f"approve:{EPISODE}"))
    monkeypatch.setattr(release, "prepare", lambda *a, **k: object())
    monkeypatch.setattr(release, "publish", lambda plan: f"reel/{EPISODE}")
    monkeypatch.setattr(release, "send_copy", lambda plan, root_: None)
    cycle._release(later, dt.time(18))
    assert yaml.safe_load((root / "queue.yaml").read_text())["items"][0]["state"] == "released"
