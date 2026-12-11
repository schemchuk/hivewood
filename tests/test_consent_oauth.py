"""The consent flow of T56 from recorded answers; no browser, no network, no real token."""

import threading
import urllib.request

import httpx
import pytest

from hivewood import consent_oauth
from hivewood.stats import CHANNEL_ID, AnalyticsError, WrongChannelError

SCOPES = (
    "https://www.googleapis.com/auth/yt-analytics.readonly "
    "https://www.googleapis.com/auth/youtube.readonly"
)


def _client(mine: str, scope: str = SCOPES, refresh: str = "new-refresh-value"):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "oauth2.googleapis.com":
            assert b"code_verifier=" in request.content
            return httpx.Response(
                200,
                json={"access_token": "a", "refresh_token": refresh, "scope": scope},
            )
        return httpx.Response(200, json={"items": [{"id": mine}]})

    return httpx.Client(transport=httpx.MockTransport(handler))


@pytest.fixture
def root(tmp_path):
    (tmp_path / ".env").write_text(
        "YOUTUBE_API_KEY=key\nYOUTUBE_ANALYTICS_CLIENT_ID=cid\n"
        "YOUTUBE_ANALYTICS_CLIENT_SECRET=csecret\nYOUTUBE_ANALYTICS_REFRESH_TOKEN=old-value\n"
        "TELEGRAM_BOT_TOKEN=tg\n",
        encoding="utf-8",
    )
    (tmp_path / ".env").chmod(0o644)
    return tmp_path


def test_the_token_of_plitkivtsi_replaces_the_old_one_and_keeps_the_rest(root):
    handle = consent_oauth.store(
        root, _client(CHANNEL_ID), "code", "verifier", "http://127.0.0.1:1"
    )
    assert handle == "@plitkivtsi"
    text = (root / ".env").read_text("utf-8")
    assert "YOUTUBE_ANALYTICS_REFRESH_TOKEN=new-refresh-value\n" in text
    assert "old-value" not in text
    assert "YOUTUBE_API_KEY=key" in text and "TELEGRAM_BOT_TOKEN=tg" in text
    assert (root / ".env").stat().st_mode & 0o777 == 0o600
    assert not list(root.glob("*.tmp"))


def test_another_channel_saves_nothing(root):
    with pytest.raises(WrongChannelError, match="nothing was saved"):
        consent_oauth.store(root, _client("UCsomeoneelse000000000000"), "c", "v", "http://x")
    assert "old-value" in (root / ".env").read_text("utf-8")


def test_a_missing_scope_saves_nothing(root):
    scope = "https://www.googleapis.com/auth/yt-analytics.readonly"
    with pytest.raises(AnalyticsError, match="read scope"):
        consent_oauth.store(root, _client(CHANNEL_ID, scope=scope), "c", "v", "http://x")
    assert "old-value" in (root / ".env").read_text("utf-8")


def test_errors_never_carry_the_token(root):
    with pytest.raises(AnalyticsError) as error:
        consent_oauth.store(root, _client(CHANNEL_ID, refresh=""), "c", "v", "http://x")
    assert "new-refresh" not in str(error.value)


def test_the_link_asks_for_both_read_scopes_and_the_account_chooser():
    verifier, challenge = consent_oauth.pkce()
    url = consent_oauth.auth_url("cid", "http://127.0.0.1:5", challenge, "st")
    assert "yt-analytics.readonly" in url and "youtube.readonly" in url
    assert "select_account" in url and "access_type=offline" in url
    assert verifier not in url and "csecret" not in url


def test_the_local_page_hands_over_the_code_and_logs_nothing(capsys):
    import socketserver

    consent_oauth._Receiver.result = {}
    with socketserver.TCPServer(("127.0.0.1", 0), consent_oauth._Receiver) as server:
        port = server.server_address[1]
        thread = threading.Thread(target=server.handle_request)
        thread.start()
        urllib.request.urlopen(f"http://127.0.0.1:{port}/?code=abc&state=st").read()
        thread.join()
    assert consent_oauth._Receiver.result == {"code": "abc", "state": "st"}
    assert "abc" not in capsys.readouterr().err
