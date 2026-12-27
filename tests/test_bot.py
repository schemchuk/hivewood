import datetime as dt
import subprocess
import threading
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml

from hivewood import bot as bot_module
from hivewood import stats, verdict, weekly
from hivewood.bot import BotController, OffsetStore
from hivewood.telegram import TelegramError, Update, check_question, check_statement

OWNER = 4242
EPISODE = "001-test"


class FakeTelegram:
    def __init__(self):
        self.videos = []
        self.messages = []
        self.answered = []
        self.removed = []
        self.buttons_set = []

    def send_video(self, chat_id, path, caption, buttons):
        check_question(caption, buttons)
        self.videos.append((chat_id, path, caption, buttons))
        return 41

    def send_message(self, chat_id, text, *, buttons=None):
        check_question(text, buttons) if buttons is not None else check_statement(text)
        self.messages.append((chat_id, text, buttons))
        return 51

    def answer_callback(self, callback_id, text):
        self.answered.append((callback_id, text))

    def set_buttons(self, chat_id, message_id, buttons):
        self.buttons_set.append((message_id, buttons))

    def remove_buttons(self, chat_id, message_id):
        self.removed.append((chat_id, message_id))


def init_repo(root: Path) -> None:
    (root / "characters").mkdir()
    (root / "scenes").mkdir()
    (root / "episodes" / EPISODE).mkdir(parents=True)
    (root / "out" / EPISODE).mkdir(parents=True)
    (root / "characters" / "cast.yaml").write_text(
        "poses: [idle, talking, point, shrug, laugh]\nheroes:\n  opanas:\n    name: Опанас\n",
        encoding="utf-8",
    )
    (root / "scenes" / "scenes.yaml").write_text("scenes:\n  fence: тин\n", encoding="utf-8")
    (root / "episodes" / EPISODE / "episode.yaml").write_text(
        """id: 001-test
title: Тестовий епізод
date: 2026-11-30
source: fixture
scene: fence
political: false
hook: Опанас стукає у тин.
loop: Він знову стукає.
post: Прев’ю.
lines:
  - who: opanas
    ua: Стукаю, куме.
""",
        encoding="utf-8",
    )
    (root / "out" / EPISODE / "video.mp4").write_bytes(b"mp4")
    (root / "queue.yaml").write_text("items: []\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(["git", "commit", "-qm", "fixture"], cwd=root, check=True)


def get_state(root: Path) -> dict:
    return yaml.safe_load((root / "queue.yaml").read_text(encoding="utf-8"))["items"][0]


def callback(data: str, *, user=OWNER, chat=OWNER) -> Update:
    return Update(10, "button", user, chat, 41, callback_id="cb", data=data)


def test_preview_and_approve_commit_state(tmp_path):
    init_repo(tmp_path)
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)

    assert bot.preview(Path("episodes") / EPISODE) == 41
    assert telegram.videos[0][0:3] == (
        OWNER,
        tmp_path / "out" / EPISODE / "video.mp4",
        "Тестовий епізод\n\nПрев’ю.\n\n"
        "Або відповідай на це відео своїми словами: це відхилення з такою приміткою.\n"
        f"Погоджуєш ролик {EPISODE} до випуску?",
    )
    labels = [button[0] for row in telegram.videos[0][3] for button in row]
    assert labels == ["✅ Погодити", "↩️ Відхилити", "🔁 Перезібрати"]
    assert "autopilot" not in str(telegram.videos[0][3]).lower()

    bot.handle(callback(f"approve:{EPISODE}"))
    assert get_state(tmp_path)["state"] == "approved"
    assert telegram.buttons_set == [(41, [[("🔁 Перезібрати", f"rebuild:{EPISODE}")]])]
    latest = subprocess.run(
        ["git", "log", "-1", "--pretty=%s"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert latest == f"content: approve {EPISODE}"


def test_preview_says_when_our_render_stepped_in(tmp_path):
    init_repo(tmp_path)
    (tmp_path / "out" / EPISODE / "render.fallback.txt").write_text(
        "assembly: exit 3: shot 4: unknown sound\n", encoding="utf-8"
    )
    telegram = FakeTelegram()
    BotController(tmp_path, telegram, OWNER).preview(Path("episodes") / EPISODE)
    caption = telegram.videos[0][2]
    assert caption.startswith(
        "⚠️ Запасна збірка за твоєю кнопкою: assembly не зібрав відео (assembly: exit 3"
    )
    assert "Тестовий епізод\n\nПрев’ю." in caption
    assert caption.endswith("до випуску?")


def test_reject_requests_reply_and_keeps_note_out_of_git(tmp_path):
    init_repo(tmp_path)
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)
    bot.preview(Path("episodes") / EPISODE)
    bot.handle(callback(f"reject:{EPISODE}"))

    assert get_state(tmp_path)["state"] == "awaiting_note"
    text, buttons = telegram.messages[-1][1:]
    assert text.splitlines()[-1] == f"Що не так з {EPISODE}?"
    assert [row[0][0] for row in buttons][-1] == "✍️ Своїми словами"
    prompt_id = get_state(tmp_path)["note_prompt_id"]
    bot.handle(
        Update(11, "text", OWNER, OWNER, 52, text="Зроби фінал коротшим", reply_to=prompt_id)
    )

    state = get_state(tmp_path)
    assert state["state"] == "rejected"
    note = tmp_path / state["note_file"]
    assert note.read_text(encoding="utf-8").strip() == "Зроби фінал коротшим"
    assert note.stat().st_mode & 0o777 == 0o600
    committed = subprocess.run(
        ["git", "show", "HEAD:queue.yaml"], cwd=tmp_path, check=True, capture_output=True, text=True
    ).stdout
    assert "Зроби фінал коротшим" not in committed
    assert state["note_file"].startswith("work/queue-notes/")


def test_words_that_answer_no_video_are_kept_and_change_nothing(tmp_path):
    """T92: his plain message was dropped in silence."""
    init_repo(tmp_path)
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)
    bot.preview(Path("episodes") / EPISODE)

    bot.handle(Update(12, "text", OWNER, OWNER, 53, text="Формат не для телефону"))

    assert get_state(tmp_path)["state"] == "pending"
    kept = tmp_path / "work/queue-notes/loose.txt"
    assert kept.read_text(encoding="utf-8").endswith("Формат не для телефону\n")
    assert kept.stat().st_mode & 0o777 == 0o600
    assert "відповідай прямо на його відео" in telegram.messages[-1][1]


def test_stranger_is_ignored(tmp_path):
    init_repo(tmp_path)
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)
    bot.preview(Path("episodes") / EPISODE)

    bot.handle(callback(f"approve:{EPISODE}", user=99, chat=99))

    assert get_state(tmp_path)["state"] == "pending"
    assert telegram.answered == []
    assert telegram.messages == []


def test_offset_is_local_and_atomic(tmp_path):
    store = OffsetStore(tmp_path / "work" / "telegram" / "offset")
    assert store.load() is None
    store.save(91)
    assert store.load() == 91


def test_daily_report_sends_once_after_eight_in_berlin(tmp_path, monkeypatch):
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)
    done = []
    monkeypatch.setattr(stats.YouTubeAnalytics, "verify_channel", lambda api: None)
    monkeypatch.setattr(bot, "_export_stats", lambda api, now: done.append("numbers"))
    monkeypatch.setattr(verdict, "text", lambda *_: done.append("report") or "Тенденція: вгору")
    zone = ZoneInfo("Europe/Berlin")

    bot.tick(dt.datetime(2026, 11, 30, 7, 59, tzinfo=zone))
    assert telegram.messages == []
    bot.tick(dt.datetime(2026, 11, 30, 8, 0, tzinfo=zone))
    bot.tick(dt.datetime(2026, 11, 30, 8, 15, tzinfo=zone))

    assert len(telegram.messages) == 1
    assert telegram.messages[0][1] == "Тенденція: вгору"
    assert done == ["numbers", "report"]  # the conclusions are read from fresh numbers
    assert (tmp_path / "work/telegram/daily-report-date").read_text("utf-8") == "2026-11-30\n"


def test_wrong_channel_token_stops_the_report_and_tells_him_once_a_day(tmp_path, monkeypatch):
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)

    def wrong(_api):
        raise stats.WrongChannelError("the token cannot read the channel")

    monkeypatch.setattr(stats.YouTubeAnalytics, "verify_channel", wrong)
    zone = ZoneInfo("Europe/Berlin")
    bot.tick(dt.datetime(2026, 11, 30, 8, 0, tzinfo=zone))
    bot.tick(dt.datetime(2026, 11, 30, 8, 15, tzinfo=zone))

    assert len(telegram.messages) == 1
    assert "cannot read" in telegram.messages[0][1]
    assert not (tmp_path / "work/telegram/daily-report-date").exists()


def test_weekly_note_is_kept_for_the_producer_not_sent(tmp_path, monkeypatch):
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)
    monkeypatch.setattr(weekly, "build_note", lambda _api, _root, _now: "Тиждень: 3 відео")
    current = dt.datetime(2026, 12, 6, 18, 0, tzinfo=ZoneInfo("Europe/Berlin"))

    bot._weekly_note(current)
    bot._weekly_note(current)

    assert telegram.messages == []
    assert (tmp_path / "stats/notes/2026-W49.md").read_text("utf-8") == "Тиждень: 3 відео\n"
    assert not list((tmp_path / "stats/notes").glob("*.tmp"))


def test_a_tap_is_handled_while_the_tick_is_busy(tmp_path, monkeypatch):
    """T95: a build or a release takes minutes; his button must not wait for it."""
    building, tapped, finished = threading.Event(), threading.Event(), threading.Event()
    seen = []

    class Controller:
        def __init__(self, root, telegram, owner_id):
            pass

        def tick(self):
            building.set()
            seen.append(tapped.wait(5))  # the long work, still going when he taps
            finished.set()

        def handle(self, update):
            seen.append("tap")
            tapped.set()

    class Telegram:
        sent = False

        def get_updates(self, offset):
            building.wait(5)
            if self.sent:
                return [], None
            self.sent = True
            return [callback("approve:001-test")], 11

    # the service leaves through its own "code changed" exit once both are done
    clock = iter(range(0, 10_000_000, 60))
    monkeypatch.setattr(bot_module.time, "time", lambda: next(clock))
    monkeypatch.setattr(bot_module, "code_fingerprint", lambda root: finished.is_set())
    monkeypatch.setattr(bot_module, "BotController", Controller)
    with pytest.raises(SystemExit):
        bot_module.run_service(tmp_path, Telegram(), OWNER)

    assert seen == ["tap", True]
    assert OffsetStore(tmp_path / bot_module.OFFSET_FILE).load() == 11


def test_a_late_button_answer_keeps_the_decision_and_is_not_replayed(tmp_path):
    init_repo(tmp_path)

    class Late(FakeTelegram):
        def answer_callback(self, callback_id, text):
            raise TelegramError("answerCallbackQuery: query is too old")

    telegram = Late()
    bot = BotController(tmp_path, telegram, OWNER)
    bot.preview(Path("episodes") / EPISODE)

    bot.handle(callback(f"approve:{EPISODE}"))  # no error: the poller moves past it

    assert get_state(tmp_path)["state"] == "approved"
    assert telegram.messages[-1][1] == f"✅ {EPISODE}: погоджено."
