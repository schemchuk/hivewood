"""T31: a stopped daily cycle leaves its cause in the journal; new code restarts the bot."""

import datetime as dt
import logging
import os
from pathlib import Path

import pytest

from hivewood import bot
from hivewood.cycle import BERLIN, CycleError, DailyCycle


class Store:
    def get(self, episode_id):
        return None

    def all(self):
        return []


class Bot:
    def __init__(self, root: Path):
        self.root = root
        self.store = Store()


def test_a_stop_logs_the_cause_with_its_traceback(tmp_path, monkeypatch, caplog):
    cycle = DailyCycle(Bot(tmp_path))
    alerts = []
    monkeypatch.setattr(cycle, "_release_time", lambda: dt.time(23))
    monkeypatch.setattr(cycle, "_rejections", lambda now: None)
    monkeypatch.setattr(cycle, "_alert_once", lambda day, text: alerts.append(text))

    def monitor(now):
        try:
            raise OSError("Could not load this library: _torchaudio.so")
        except OSError as exc:
            raise CycleError(f"build failed ({type(exc).__name__})") from None

    monkeypatch.setattr(cycle, "_monitor", monitor)
    with caplog.at_level(logging.ERROR, logger="hivewood.cycle"):
        cycle.tick(dt.datetime(2026, 12, 5, 6, 10, tzinfo=BERLIN))
    assert alerts == ["build failed (OSError)"]
    record = caplog.records[-1]
    assert "build failed (OSError)" in record.getMessage()
    assert "_torchaudio.so" in caplog.text
    assert record.exc_info[0] is OSError


def project(root: Path) -> Path:
    code = root / "src" / "hivewood"
    code.mkdir(parents=True)
    (code / "cycle.py").write_text("x = 1\n", "utf-8")
    (root / "pyproject.toml").write_text("[project]\n", "utf-8")
    return code / "cycle.py"


def test_the_fingerprint_follows_code_and_project_file(tmp_path):
    source = project(tmp_path)
    before = bot.code_fingerprint(tmp_path)
    assert bot.code_fingerprint(tmp_path) == before
    (tmp_path / "growth.yaml").write_text("x: 1\n", "utf-8")
    assert bot.code_fingerprint(tmp_path) == before
    source.write_text("x = 22\n", "utf-8")
    assert bot.code_fingerprint(tmp_path) != before


def test_the_service_exits_idle_when_its_code_changes(tmp_path, monkeypatch):
    source = project(tmp_path)
    ticks = []
    clock = iter(range(0, 10_000, 30))

    class Controller:
        def __init__(self, root, telegram, owner_id):
            pass

        def tick(self):
            ticks.append(1)
            stat = source.stat()
            os.utime(source, ns=(stat.st_atime_ns, stat.st_mtime_ns + 10**9))

    class Telegram:
        def get_updates(self, offset):
            return [], None

    monkeypatch.setattr(bot, "BotController", Controller)
    monkeypatch.setattr(bot.time, "time", lambda: next(clock))
    with pytest.raises(SystemExit) as stop:
        bot.run_service(tmp_path, Telegram(), 1)
    assert stop.value.code == bot.CODE_CHANGED_EXIT
    assert ticks


def test_a_missed_release_slot_is_released_now(tmp_path, monkeypatch):
    """The 18:00 slot passed more than an hour ago (machine offline): release now, not stop."""
    import yaml

    from hivewood import release

    episode = tmp_path / "episodes" / "011-20261210"
    episode.mkdir(parents=True)
    (episode / "episode.yaml").write_text(yaml.safe_dump({"date": dt.date(2026, 12, 10)}), "utf-8")
    released = []

    class Telegram:
        def send_message(self, *args):
            pass

    class Queue(Store):
        def all(self):
            return [{"episode": "011-20261210", "state": "approved"}]

        def released(self, episode_id, tag):
            released.append((episode_id, tag))

    bot_ = Bot(tmp_path)
    bot_.store = Queue()
    bot_.telegram = Telegram()
    bot_.owner_id = 1
    seen = {}

    def prepare(path, root, *, release_at, now, queue):
        seen["release_at"] = release_at
        release._release_time(release_at, now)  # the real one-hour rule
        return object()

    monkeypatch.setattr(release, "prepare", prepare)
    monkeypatch.setattr(release, "publish", lambda plan: "reel/011-20261210")
    monkeypatch.setattr(release, "send_copy", lambda plan, root: None)
    now = dt.datetime(2026, 12, 10, 21, 47, 1, tzinfo=BERLIN)
    DailyCycle(bot_)._release(now, dt.time(18))
    assert seen["release_at"].startswith("2026-12-10T21:47:01")
    assert released == [("011-20261210", "reel/011-20261210")]


class Telegram:
    def __init__(self):
        self.sent = []

    def send_message(self, chat, text):
        self.sent.append(text)


def build_with(tmp_path, monkeypatch, failed):
    """T57: `_build` with every stage stubbed; `make` reports `failed`."""
    import hivewood.build
    import hivewood.check
    import hivewood.growth
    import hivewood.timing
    import hivewood.voices

    owner = Bot(tmp_path)
    owner.telegram, owner.owner_id = Telegram(), 1
    cycle = DailyCycle(owner)

    class Growth:
        render = "assembly"

    monkeypatch.setattr(hivewood.growth, "load", lambda root: Growth())
    monkeypatch.setattr(hivewood.voices, "run_apart", lambda *a: 0)
    monkeypatch.setattr(hivewood.timing, "run", lambda *a: (None, None))
    monkeypatch.setattr(hivewood.timing, "fit", lambda path, root, voice: bool(voice(path, root)))
    monkeypatch.setattr(hivewood.check, "run", lambda *a: [])
    monkeypatch.setattr(hivewood.build, "make", lambda *a: (tmp_path / "video.mp4", failed))
    return cycle, owner.telegram


def test_a_logged_out_claude_tells_him_once_a_day(tmp_path, monkeypatch):
    from hivewood.brain import AUTH_MESSAGE
    from hivewood.build import StageError

    failed = StageError("beats", f"BrainAuthError: {AUTH_MESSAGE}", AUTH_MESSAGE)
    cycle, telegram = build_with(tmp_path, monkeypatch, failed)
    for _ in range(3):  # a rework, or ticks before the preview, build again
        cycle._build(tmp_path / "episode.yaml")
    assert len(telegram.sent) == 1
    assert AUTH_MESSAGE in telegram.sent[0] and "запасний рендер" in telegram.sent[0]


def test_an_ordinary_fallback_stays_quiet(tmp_path, monkeypatch):
    from hivewood.build import StageError

    cycle, telegram = build_with(tmp_path, monkeypatch, StageError("director", "shot 3"))
    cycle._build(tmp_path / "episode.yaml")
    assert telegram.sent == []


def test_a_new_place_is_drawn_first_and_committed_with_the_episode(tmp_path, monkeypatch):
    """T85: the drawing runs alone, before the voices, and its files go in with the episode."""
    import hivewood.new_place
    import hivewood.voices

    cycle, _ = build_with(tmp_path, monkeypatch, None)
    order, commits = [], []
    monkeypatch.setattr(
        hivewood.new_place, "draw", lambda *a: order.append("draw") or "🆕 нове місце: млин"
    )
    monkeypatch.setattr(hivewood.voices, "run_apart", lambda *a: order.append("voices") or 0)
    monkeypatch.setattr(cycle, "_commit", lambda paths, message: commits.append(message))
    cycle._build(tmp_path / "011-x" / "episode.yaml")
    assert order == ["draw", "voices"] and commits == ["place of 011-x"]


def test_a_length_no_tempo_can_fit_is_named_for_him(tmp_path, monkeypatch):
    """T90: the script is never cut; he reads the length, not a bare `TimingError`."""
    import hivewood.timing

    cycle, _ = build_with(tmp_path, monkeypatch, None)

    def fit(*args):
        raise hivewood.timing.LengthError(["episode lasts 120.0 s, need 62-90 s"])

    monkeypatch.setattr(hivewood.timing, "fit", fit)
    with pytest.raises(CycleError, match=r"011-x: episode lasts 120\.0 s, need 62-90 s"):
        cycle._build(tmp_path / "011-x" / "episode.yaml")


def needs(tmp_path, queued, video=True, fallback=False):
    """T59: `_needs_build` for episode 014 with what is on disk."""
    out = tmp_path / "out" / "014-20261212"
    out.mkdir(parents=True, exist_ok=True)
    if video:
        (out / "video.mp4").write_bytes(b"v")
    if fallback:
        (out / "render.fallback.txt").write_text("beats: limit\n", "utf-8")
    episode = tmp_path / "episodes" / "014-20261212" / "episode.yaml"
    return DailyCycle(Bot(tmp_path))._needs_build(episode, queued)


def test_a_reel_with_no_video_is_built(tmp_path):
    assert needs(tmp_path, None, video=False)


def test_a_reel_built_by_assembly_is_not_built_again(tmp_path):
    """Every build runs beats and the director on Claude: 44 ticks a day drained its limit."""
    assert not needs(tmp_path, None)


def test_a_fallback_gets_assembly_again_before_the_preview(tmp_path):
    assert needs(tmp_path, None, fallback=True)
    assert needs(tmp_path, {"state": "pending"}, fallback=True)


def test_what_he_saw_is_what_is_released(tmp_path):
    seen = {"state": "approved", "message_id": 7}
    assert not needs(tmp_path, seen, fallback=True)


def test_the_tick_builds_only_when_needed(tmp_path, monkeypatch):
    import yaml

    cycle = DailyCycle(Bot(tmp_path))
    episode = tmp_path / "episodes" / "014-20261212" / "episode.yaml"
    episode.parent.mkdir(parents=True)
    episode.write_text(yaml.safe_dump({"date": dt.date(2026, 12, 12)}), "utf-8")
    built = []
    monkeypatch.setattr(cycle, "_release_time", lambda: dt.time(18))
    monkeypatch.setattr(cycle, "_rejections", lambda now: None)
    monkeypatch.setattr(cycle, "_monitor", lambda now: None)
    monkeypatch.setattr(cycle, "_write_episode", lambda now: episode)
    monkeypatch.setattr(cycle, "_preview", lambda path: None)
    monkeypatch.setattr(cycle, "_build", lambda path: built.append(path))
    monkeypatch.setattr(cycle, "_needs_build", lambda path, queued: False)
    cycle.tick(dt.datetime(2026, 12, 12, 9, 0, tzinfo=BERLIN))
    assert built == []
    monkeypatch.setattr(cycle, "_needs_build", lambda path, queued: True)
    cycle.tick(dt.datetime(2026, 12, 12, 9, 15, tzinfo=BERLIN))
    assert built == [episode]


def approved(tmp_path, monkeypatch, day):
    """One approved episode of `day`; returns the cycle and what got released."""
    import yaml

    from hivewood import release

    episode = tmp_path / "episodes" / "027-20261225"
    episode.mkdir(parents=True)
    (episode / "episode.yaml").write_text(yaml.safe_dump({"date": day}), "utf-8")
    released = []

    class Queue(Store):
        def all(self):
            return [{"episode": "027-20261225", "state": "approved"}]

        def released(self, episode_id, tag):
            released.append(episode_id)

    owner = Bot(tmp_path)
    owner.store, owner.telegram, owner.owner_id = Queue(), Telegram(), 1
    monkeypatch.setattr(release, "prepare", lambda *args, **kwargs: object())
    monkeypatch.setattr(release, "publish", lambda plan: "reel/027-20261225")
    monkeypatch.setattr(release, "send_copy", lambda plan, root: None)
    return DailyCycle(owner), released


@pytest.mark.parametrize(
    ("day", "hour", "goes"),
    [(25, 12, False), (25, 18, True), (24, 7, True), (23, 19, False)],
)
def test_yesterdays_unreleased_reel_still_goes_out(tmp_path, monkeypatch, day, hour, goes):
    cycle, released = approved(tmp_path, monkeypatch, dt.date(2026, 12, day))
    cycle._release(dt.datetime(2026, 12, 25, hour, 5, tzinfo=BERLIN), dt.time(18))
    assert bool(released) is goes


def test_he_hears_of_a_failing_release_only_on_the_third_try(tmp_path, monkeypatch):
    from hivewood import release

    cycle, released = approved(tmp_path, monkeypatch, dt.date(2026, 12, 25))

    def broken(plan):
        raise release.ReleaseError("GitHub release creation failed")

    monkeypatch.setattr(release, "publish", broken)
    now = dt.datetime(2026, 12, 25, 18, 5, tzinfo=BERLIN)
    for tries in range(1, 6):
        cycle._release(now, dt.time(18))
        assert len(cycle.bot.telegram.sent) == (1 if tries >= 3 else 0)
    monkeypatch.setattr(release, "publish", lambda plan: "reel/027-20261225")
    cycle._release(now, dt.time(18))
    assert released == ["027-20261225"]
    assert not cycle._failures("027-20261225").exists()
