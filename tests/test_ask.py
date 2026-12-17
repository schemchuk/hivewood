"""T71: every request for his action is a clear question with the answers that work."""

from pathlib import Path

import httpx
import pytest

from hivewood.bot import BotController
from hivewood.telegram import (
    Config,
    Telegram,
    TelegramError,
    Update,
    check_question,
    question,
)
from test_bot import EPISODE, OWNER, FakeTelegram, callback, get_state, init_repo

TWO = [[("Так", "a:1"), ("Ні", "b:1")]]


@pytest.mark.parametrize(
    ("text", "buttons", "why"),
    [
        ("Погоджуєш ролик.", TWO, "'\\?'"),
        ("Погоджуєш?\nА тут ще рядок", TWO, "'\\?'"),
        ("Погоджуєш?", [[("Так", "a:1")]], "2-4 answers"),
        ("Погоджуєш?", [[(str(n), f"a:{n}")] for n in range(5)], "2-4 answers"),
        ("Погоджуєш?", [[("Так", "a:1"), ("так", "b:1")]], "differ"),
        ("Погоджуєш?", [[("Так", "a:1"), ("x" * 41, "b:1")]], "1-40"),
    ],
)
def test_a_vague_question_is_refused(text, buttons, why):
    with pytest.raises(TelegramError, match=why):
        check_question(text, buttons)


def test_a_vague_question_never_reaches_telegram(tmp_path):
    calls = []

    def fake(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})

    video = tmp_path / "video.mp4"
    video.write_bytes(b"MP4")
    with Telegram(Config("123:abc", OWNER), transport=httpx.MockTransport(fake)) as bot:
        with pytest.raises(TelegramError):
            bot.send_message(OWNER, "Чому відхиляєш? Відповідай на це повідомлення.")
        with pytest.raises(TelegramError):
            bot.send_message(OWNER, "Що не так?")  # a bare question: no answers to tap
        with pytest.raises(TelegramError):
            bot.send_video(OWNER, video, "Ролик без питання", TWO)
        bot.send_message(OWNER, "✅ 001: погоджено.")  # a plain report is fine
    assert len(calls) == 1


def test_question_stays_the_last_line_when_the_context_is_cut():
    text = question("слово " * 400, "Погоджуєш?", 1024)
    assert len(text) <= 1024
    assert text.splitlines()[-1] == "Погоджуєш?"


def test_reject_offers_reasons_and_a_tap_rejects_with_that_note(tmp_path):
    init_repo(tmp_path)
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)
    bot.preview(Path("episodes") / EPISODE)
    bot.handle(callback(f"reject:{EPISODE}"))

    _, text, buttons = telegram.messages[-1]
    labels = [row[0][0] for row in buttons]
    assert 2 <= len(labels) <= 4 and labels[-1] == "✍️ Своїми словами"
    assert text.rstrip().endswith("?")
    prompt = get_state(tmp_path)["note_prompt_id"]

    bot.handle(Update(12, "button", OWNER, OWNER, prompt, callback_id="c2", data=buttons[0][0][1]))
    state = get_state(tmp_path)
    assert state["state"] == "rejected"
    assert (tmp_path / state["note_file"]).read_text("utf-8").startswith("Не смішно")
    assert (OWNER, prompt) in telegram.removed


def test_own_words_come_as_the_next_message(tmp_path):
    init_repo(tmp_path)
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)
    bot.preview(Path("episodes") / EPISODE)
    bot.handle(callback(f"reject:{EPISODE}"))
    prompt = get_state(tmp_path)["note_prompt_id"]

    bot.handle(
        Update(12, "button", OWNER, OWNER, prompt, callback_id="c2", data=f"whyown:{EPISODE}")
    )
    assert get_state(tmp_path)["state"] == "awaiting_note"
    bot.handle(Update(13, "text", OWNER, OWNER, 60, text="Кінцівка слабка"))  # no reply needed
    state = get_state(tmp_path)
    assert state["state"] == "rejected"
    assert (tmp_path / state["note_file"]).read_text("utf-8").strip() == "Кінцівка слабка"


def test_words_in_reply_to_the_preview_reject_with_that_note(tmp_path):
    init_repo(tmp_path)
    telegram = FakeTelegram()
    bot = BotController(tmp_path, telegram, OWNER)
    preview = bot.preview(Path("episodes") / EPISODE)

    bot.handle(Update(14, "text", OWNER, OWNER, 61, text="Чорт надто добрий", reply_to=preview))
    state = get_state(tmp_path)
    assert state["state"] == "rejected"
    assert (tmp_path / state["note_file"]).read_text("utf-8").strip() == "Чорт надто добрий"
    assert (OWNER, preview) in telegram.removed


def test_a_stray_message_rejects_nothing(tmp_path):
    init_repo(tmp_path)
    bot = BotController(tmp_path, FakeTelegram(), OWNER)
    bot.preview(Path("episodes") / EPISODE)
    bot.handle(Update(15, "text", OWNER, OWNER, 62, text="привіт"))
    assert get_state(tmp_path)["state"] == "pending"
