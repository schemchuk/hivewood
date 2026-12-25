"""Small Telegram Bot API client used by the approval bot (T16).

Plain httpx keeps the wire protocol easy to test with MockTransport. Secrets are read from
the environment or .env and are never included in request errors or logs.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

API = "https://api.telegram.org"
ENV_FILE = Path(".env")
MAX_TEXT = 4096
MAX_CALLBACK_DATA = 64
MAX_CAPTION = 1024
# T91: a long reel is about 20 MB; a write that stalled over 10 s lost its preview
UPLOAD_TIMEOUT = httpx.Timeout(10.0, write=120.0, read=180.0)
ANSWERS = (2, 4)  # a question offers this many answers, as buttons
ANSWER_LEN = 40
Buttons = Sequence[Sequence[tuple[str, str]]]


class TelegramError(RuntimeError):
    """A Bot API request or configuration failed."""


@dataclass(frozen=True)
class Config:
    token: str
    owner_id: int


@dataclass(frozen=True)
class Update:
    update_id: int
    kind: str
    user_id: int
    chat_id: int
    message_id: int | None = None
    text: str = ""
    reply_to: int | None = None
    callback_id: str = ""
    data: str = ""


def load_env(path: Path = ENV_FILE) -> dict[str, str]:
    """Read KEY=value without sourcing the file or printing any values."""
    if not path.is_file():
        return {}
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        values[name.strip()] = value.strip().strip("'\"")
    return values


def load_config(path: Path = ENV_FILE, environ: dict[str, str] | None = None) -> Config:
    environ = os.environ if environ is None else environ
    file_values = load_env(path)

    def get(name: str) -> str:
        value = environ.get(name) or file_values.get(name)
        if not value:
            raise TelegramError(f"{name} is not set (environment or {path})")
        return value

    token = get("TELEGRAM_BOT_TOKEN")
    try:
        owner_id = int(get("TELEGRAM_OWNER_ID"))
    except ValueError as exc:
        raise TelegramError("TELEGRAM_OWNER_ID must be a number") from exc
    return Config(token, owner_id)


def parse_update(raw: dict[str, Any]) -> Update | None:
    """Reduce a Telegram update to a private text message or inline-button press."""
    update_id = raw.get("update_id")
    if not isinstance(update_id, int):
        return None
    callback = raw.get("callback_query")
    if isinstance(callback, dict):
        message = callback.get("message") or {}
        user = callback.get("from") or {}
        chat = message.get("chat") or {}
        if not all(isinstance(value, int) for value in (user.get("id"), chat.get("id"))):
            return None
        return Update(
            update_id=update_id,
            kind="button",
            user_id=user["id"],
            chat_id=chat["id"],
            message_id=message.get("message_id"),
            callback_id=str(callback.get("id", "")),
            data=str(callback.get("data", "")),
        )

    message = raw.get("message")
    if not isinstance(message, dict):
        return None
    user, chat = message.get("from") or {}, message.get("chat") or {}
    if not all(isinstance(value, int) for value in (user.get("id"), chat.get("id"))):
        return None
    reply = message.get("reply_to_message") or {}
    return Update(
        update_id=update_id,
        kind="text" if isinstance(message.get("text"), str) else "other",
        user_id=user["id"],
        chat_id=chat["id"],
        message_id=message.get("message_id"),
        text=message.get("text", "") if isinstance(message.get("text"), str) else "",
        reply_to=reply.get("message_id") if isinstance(reply.get("message_id"), int) else None,
    )


def check_question(text: str, buttons: Buttons) -> None:
    """A request for his action is one clear question with the answers that work (T71, his
    word 2026-12-17): the last line is the question ending with "?", 2-4 different answers."""
    lines = [line for line in text.strip().splitlines() if line.strip()]
    if not lines or not lines[-1].rstrip().endswith("?"):
        raise TelegramError("the message's last line must be the question, ending with '?'")
    labels = [label.strip() for row in buttons for label, _ in row]
    low, high = ANSWERS
    if not low <= len(labels) <= high:
        raise TelegramError(f"a question offers {low}-{high} answers, got {len(labels)}")
    if any(not label or len(label) > ANSWER_LEN for label in labels):
        raise TelegramError(f"an answer is 1-{ANSWER_LEN} characters")
    if len({label.lower() for label in labels}) != len(labels):
        raise TelegramError("the answers must differ")


def check_statement(text: str) -> None:
    """A message without buttons asks nothing: a bare question is refused (T71)."""
    lines = [line for line in text.strip().splitlines() if line.strip()]
    if lines and re.search(r"\?(\s|$)", lines[-1]):
        raise TelegramError("a question needs its answers as buttons; use buttons")


def video_shape(path: Path) -> tuple[dict[str, str], bytes | None]:
    """The size, length and a small frame `sendVideo` needs (T92): over about 10 MB Telegram
    reads none of them itself and shows a tall reel as a square. Nothing when ffmpeg cannot
    read the file: the video goes as before."""
    probe = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-of", "json"]
    probe += ["-show_entries", "stream=width,height:format=duration", str(path)]
    frame = ["ffmpeg", "-v", "error", "-ss", "0.5", "-i", str(path), "-frames:v", "1"]
    frame += ["-vf", "scale=320:320:force_original_aspect_ratio=decrease", "-f", "mjpeg", "-"]
    try:
        info = json.loads(subprocess.run(probe, capture_output=True, timeout=30).stdout)
        stream, seconds = info["streams"][0], float(info["format"]["duration"])
        shape = {
            "width": str(stream["width"]),
            "height": str(stream["height"]),
            "duration": str(round(seconds)),
            "supports_streaming": "true",
        }
        return shape, subprocess.run(frame, capture_output=True, timeout=30).stdout or None
    except (OSError, subprocess.TimeoutExpired, ValueError, LookupError, TypeError):
        return {}, None


def question(context: str, ask: str, limit: int = MAX_TEXT) -> str:
    """The context, cut to fit `limit`, then the question as the last line."""
    ask = ask.strip()
    room = limit - len(ask) - 2
    context = context.strip()
    if len(context) > room:
        context = context[: max(room - 2, 0)].rstrip() + " …"
    return f"{context}\n\n{ask}" if context else ask


def keyboard(buttons: Buttons) -> dict[str, Any]:
    rows = []
    for row in buttons:
        cells = []
        for label, data in row:
            if not label or not data or len(data.encode("utf-8")) > MAX_CALLBACK_DATA:
                raise TelegramError(f"button needs a label and 1-{MAX_CALLBACK_DATA} bytes of data")
            cells.append({"text": label, "callback_data": data})
        rows.append(cells)
    return {"inline_keyboard": rows}


class Telegram:
    def __init__(
        self,
        config: Config,
        transport: httpx.BaseTransport | None = None,
        sleep=time.sleep,
    ) -> None:
        self.config = config
        self._sleep = sleep
        self._http = httpx.Client(transport=transport, timeout=httpx.Timeout(10.0, read=65.0))

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> Telegram:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def get_updates(self, offset: int | None, timeout: int = 50) -> tuple[list[Update], int | None]:
        payload: dict[str, Any] = {
            "timeout": timeout,
            "allowed_updates": ["message", "callback_query"],
        }
        if offset is not None:
            payload["offset"] = offset
        raw = self._call("getUpdates", json_body=payload)
        if not isinstance(raw, list):
            raise TelegramError("getUpdates: invalid result")
        next_offset = offset
        updates = []
        for item in raw:
            if isinstance(item, dict) and isinstance(item.get("update_id"), int):
                candidate = item["update_id"] + 1
                next_offset = max(next_offset or 0, candidate)
                update = parse_update(item)
                if update is not None:
                    updates.append(update)
        return updates, next_offset

    def send_message(
        self,
        chat_id: int,
        text: str,
        *,
        buttons: Buttons | None = None,
    ) -> int:
        if not text or len(text) > MAX_TEXT:
            raise TelegramError(f"message must be 1-{MAX_TEXT} characters")
        payload: dict[str, Any] = {"chat_id": chat_id, "text": text}
        if buttons is not None:
            check_question(text, buttons)
            payload["reply_markup"] = keyboard(buttons)
        else:
            check_statement(text)
        result = self._call("sendMessage", json_body=payload)
        return int(result["message_id"])

    def send_video(self, chat_id: int, path: Path, caption: str, buttons: Buttons) -> int:
        if not path.is_file():
            raise TelegramError(f"preview video not found: {path}")
        if len(caption) > MAX_CAPTION:
            raise TelegramError(f"video caption is longer than {MAX_CAPTION} characters")
        check_question(caption, buttons)
        markup = json.dumps(keyboard(buttons), ensure_ascii=False)
        url = f"{API}/bot{self.config.token}/sendVideo"
        shape, frame = video_shape(path)
        data = {"chat_id": str(chat_id), "caption": caption, "reply_markup": markup, **shape}
        try:
            with path.open("rb") as video:
                files: dict[str, Any] = {"video": (path.name, video, "video/mp4")}
                if frame:
                    files["thumbnail"] = ("frame.jpg", frame, "image/jpeg")
                response = self._http.post(
                    url,
                    data=data,
                    files=files,
                    timeout=UPLOAD_TIMEOUT,
                )
        except OSError as exc:
            raise TelegramError(f"sendVideo: {type(exc).__name__}") from None
        except httpx.HTTPError as exc:
            raise TelegramError(f"sendVideo: {type(exc).__name__}") from None
        return int(self._result(response, "sendVideo")["message_id"])

    def send_audio(
        self, chat_id: int, path: Path, caption: str, buttons: Buttons | None = None
    ) -> int:
        """One audio file; with buttons its caption is the question (an audition's take, T77)."""
        if not path.is_file():
            raise TelegramError(f"audio not found: {path}")
        if len(caption) > MAX_CAPTION:
            raise TelegramError(f"audio caption is longer than {MAX_CAPTION} characters")
        data = {"chat_id": str(chat_id), "caption": caption}
        if buttons is not None:
            check_question(caption, buttons)
            data["reply_markup"] = json.dumps(keyboard(buttons), ensure_ascii=False)
        else:
            check_statement(caption)
        url = f"{API}/bot{self.config.token}/sendAudio"
        try:
            with path.open("rb") as audio:
                response = self._http.post(
                    url,
                    data=data,
                    files={"audio": (path.name, audio, "audio/mpeg")},
                    timeout=UPLOAD_TIMEOUT,
                )
        except OSError as exc:
            raise TelegramError(f"sendAudio: {type(exc).__name__}") from None
        except httpx.HTTPError as exc:
            raise TelegramError(f"sendAudio: {type(exc).__name__}") from None
        return int(self._result(response, "sendAudio")["message_id"])

    def answer_callback(self, callback_id: str, text: str) -> None:
        self._call(
            "answerCallbackQuery", json_body={"callback_query_id": callback_id, "text": text}
        )

    def set_buttons(self, chat_id: int, message_id: int, buttons: Buttons) -> None:
        """Replace a sent message's buttons; the text stays."""
        self._call(
            "editMessageReplyMarkup",
            json_body={
                "chat_id": chat_id,
                "message_id": message_id,
                "reply_markup": keyboard(buttons),
            },
        )

    def remove_buttons(self, chat_id: int, message_id: int) -> None:
        self._call(
            "editMessageReplyMarkup",
            json_body={
                "chat_id": chat_id,
                "message_id": message_id,
                "reply_markup": {"inline_keyboard": []},
            },
        )

    def _call(self, method: str, *, json_body: dict[str, Any]) -> Any:
        url = f"{API}/bot{self.config.token}/{method}"
        try:
            response = self._http.post(url, json=json_body)
        except httpx.HTTPError as exc:
            raise TelegramError(f"{method}: {type(exc).__name__}") from None
        return self._result(response, method)

    def _result(self, response: httpx.Response, method: str) -> Any:
        try:
            body = response.json()
        except ValueError:
            raise TelegramError(
                f"{method}: invalid response (HTTP {response.status_code})"
            ) from None
        if not isinstance(body, dict):
            raise TelegramError(f"{method}: invalid response (HTTP {response.status_code})")
        if response.status_code == 429:
            retry = (body.get("parameters") or {}).get("retry_after", 1)
            self._sleep(float(retry))
            raise TelegramError(f"{method}: rate limited; retry the operation")
        if response.status_code >= 400 or not body.get("ok"):
            detail = str(body.get("description") or f"HTTP {response.status_code}")
            detail = detail.replace(self.config.token, "[redacted]")
            raise TelegramError(f"{method}: {detail}")
        return body.get("result")
