import json
import subprocess

import httpx
import pytest

from hivewood.telegram import Config, Telegram, TelegramError, keyboard, load_config, parse_update

TOKEN = "123:SECRET-token"
OWNER = 4242


def test_config_prefers_environment_and_never_needs_to_print_token(tmp_path):
    env = tmp_path / ".env"
    env.write_text("TELEGRAM_BOT_TOKEN='file-token'\nTELEGRAM_OWNER_ID=1\n")
    assert load_config(
        env, {"TELEGRAM_BOT_TOKEN": TOKEN, "TELEGRAM_OWNER_ID": str(OWNER)}
    ) == Config(TOKEN, OWNER)
    with pytest.raises(TelegramError, match="TELEGRAM_BOT_TOKEN"):
        load_config(tmp_path / "none", {})
    with pytest.raises(TelegramError, match="must be a number"):
        load_config(env, {"TELEGRAM_BOT_TOKEN": TOKEN, "TELEGRAM_OWNER_ID": "owner"})


def test_parse_message_and_callback_ids():
    text = parse_update(
        {
            "update_id": 7,
            "message": {
                "message_id": 12,
                "from": {"id": OWNER},
                "chat": {"id": OWNER},
                "text": "поміняй фінал",
                "reply_to_message": {"message_id": 9},
            },
        }
    )
    assert (text.kind, text.user_id, text.chat_id, text.reply_to) == ("text", OWNER, OWNER, 9)

    button = parse_update(
        {
            "update_id": 8,
            "callback_query": {
                "id": "cb-1",
                "from": {"id": OWNER},
                "data": "approve:001-test",
                "message": {"message_id": 20, "chat": {"id": OWNER}},
            },
        }
    )
    assert (button.kind, button.callback_id, button.message_id) == ("button", "cb-1", 20)
    assert parse_update({"update_id": 9, "edited_message": {}}) is None


def test_get_updates_uses_offset_and_returns_next_offset():
    seen = []

    def fake(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.path, json.loads(request.content)))
        return httpx.Response(
            200,
            json={
                "ok": True,
                "result": [
                    {
                        "update_id": 14,
                        "message": {
                            "from": {"id": OWNER},
                            "chat": {"id": OWNER},
                            "message_id": 15,
                            "text": "так",
                        },
                    },
                    {"update_id": 15, "edited_message": {}},
                ],
            },
        )

    with Telegram(Config(TOKEN, OWNER), transport=httpx.MockTransport(fake)) as bot:
        updates, next_offset = bot.get_updates(14, timeout=0)
    assert [u.text for u in updates] == ["так"]
    assert next_offset == 16
    assert seen[0][0].endswith("/getUpdates")
    assert seen[0][1] == {
        "timeout": 0,
        "allowed_updates": ["message", "callback_query"],
        "offset": 14,
    }


def test_video_keyboard_and_question_use_bot_api(tmp_path):
    calls = []

    def fake(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 33}})

    video = tmp_path / "video.mp4"
    video.write_bytes(b"MP4-DATA")
    with Telegram(Config(TOKEN, OWNER), transport=httpx.MockTransport(fake)) as bot:
        message_id = bot.send_video(
            OWNER,
            video,
            "Preview\nПогоджуєш?",
            [[("✅ Погодити", "approve:001-test"), ("↩️ Відхилити", "reject:001-test")]],
        )
        bot.send_message(OWNER, "Що не так?", buttons=[[("Не смішно", "a:1")], [("Інше", "b:1")]])
    assert message_id == 33
    assert b"MP4-DATA" in calls[0].content
    assert b'"inline_keyboard"' in calls[1].content
    assert b"force_reply" not in calls[1].content
    assert b"autopilot" not in calls[0].content.lower()


def test_callback_data_is_limited_in_utf8_bytes():
    assert keyboard([[("Так", "approve:001-test")]])["inline_keyboard"][0][0]["text"] == "Так"
    with pytest.raises(TelegramError, match="bytes"):
        keyboard([[("Так", "я" * 33)]])


def test_api_error_redacts_bot_token():
    def fake(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"ok": False, "description": "bad request"})

    with Telegram(Config(TOKEN, OWNER), transport=httpx.MockTransport(fake)) as bot:
        with pytest.raises(TelegramError, match="bad request") as err:
            bot.send_message(OWNER, "hello")
    assert "SECRET" not in str(err.value)


def test_a_big_preview_may_stall_longer_than_a_text(tmp_path):
    """T91: 027 (20 MB) hit the 10 s write timeout, so its preview never came."""
    waits = {}

    def fake(request: httpx.Request) -> httpx.Response:
        waits[request.url.path.rsplit("/", 1)[1]] = request.extensions["timeout"]["write"]
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 33}})

    clip = tmp_path / "clip"
    clip.write_bytes(b"x")
    buttons = [[("Погодити", "approve:001"), ("Відхилити", "reject:001")]]
    with Telegram(Config(TOKEN, OWNER), transport=httpx.MockTransport(fake)) as bot:
        bot.send_video(OWNER, clip, "Погоджуєш ролик?", buttons)
        bot.send_audio(OWNER, clip, "Проба голосу.")
        bot.send_message(OWNER, "Готово.")
    assert waits == {"sendVideo": 120.0, "sendAudio": 120.0, "sendMessage": 10.0}


def test_a_tall_reel_goes_with_its_size_and_a_frame(tmp_path):
    """T92: over about 10 MB Telegram reads no size itself and showed 027 as a square."""
    seen = []

    def fake(request: httpx.Request) -> httpx.Response:
        seen.append(request.content)
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 33}})

    reel = tmp_path / "video.mp4"
    source = ["-f", "lavfi", "-i", "color=c=red:s=1080x1920:d=2:r=10"]
    subprocess.run(["ffmpeg", "-v", "error", *source, str(reel)], check=True)
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"MP4-DATA")
    buttons = [[("Погодити", "approve:001"), ("Відхилити", "reject:001")]]
    with Telegram(Config(TOKEN, OWNER), transport=httpx.MockTransport(fake)) as bot:
        bot.send_video(OWNER, reel, "Погоджуєш ролик?", buttons)
        bot.send_video(OWNER, broken, "Погоджуєш ролик?", buttons)
    for name, value in {"width": "1080", "height": "1920", "duration": "2"}.items():
        assert f'name="{name}"\r\n\r\n{value}\r\n'.encode() in seen[0]
    frame = seen[0].split(b'name="thumbnail"')[1].split(b"\r\n\r\n", 1)[1]
    assert frame.startswith(b"\xff\xd8")  # a JPEG
    assert b'name="width"' not in seen[1] and b"MP4-DATA" in seen[1]  # still sent
