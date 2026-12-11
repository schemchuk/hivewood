"""One-time Google consent for the channel's own numbers (T56).

`hivewood consent` opens Google's consent page, he picks the channel Плітківці in the account
chooser, the local page on 127.0.0.1 receives the code, and the new refresh token goes into
`.env` (mode 0600). It is written only after `channels.list?mine=true` says the token belongs
to @plitkivtsi. The token is never printed, logged or put in the URL of a request we log.
"""

from __future__ import annotations

import base64
import hashlib
import http.server
import os
import secrets
import socketserver
import urllib.parse
from pathlib import Path

import httpx

from hivewood.stats import (
    CHANNEL_ID,
    CHECK_SCOPE,
    DATA_API,
    HANDLE,
    SCOPE,
    TOKEN_API,
    AnalyticsError,
    WrongChannelError,
    _env,
)

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_NAME = "YOUTUBE_ANALYTICS_REFRESH_TOKEN"
WAIT_S = 300


class _Receiver(http.server.BaseHTTPRequestHandler):
    result: dict[str, str] = {}

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        flat = {key: values[0] for key, values in query.items()}
        if "code" in flat or "error" in flat:
            type(self).result.update(flat)
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write("Готово, це вікно можна закрити.".encode())

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return  # the request line carries the code: never logged


def pkce() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode()).digest()
    return verifier, base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def auth_url(client_id: str, redirect: str, challenge: str, state: str) -> str:
    return (
        AUTH_URL
        + "?"
        + urllib.parse.urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect,
                "response_type": "code",
                "scope": f"{SCOPE} {CHECK_SCOPE}",
                "access_type": "offline",
                "prompt": "consent select_account",
                "state": state,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            }
        )
    )


def write_token(root: Path, token: str) -> None:
    """Replace the refresh token line in `.env`, keep every other line, mode 0600, atomic."""
    path = root / ".env"
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    line = f"{TOKEN_NAME}={token}"
    if any(item.startswith(f"{TOKEN_NAME}=") for item in lines):
        lines = [line if item.startswith(f"{TOKEN_NAME}=") else item for item in lines]
    else:
        lines.append(line)
    temp = path.with_suffix(".tmp")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    temp.replace(path)
    path.chmod(0o600)


def store(root: Path, client: httpx.Client, code: str, verifier: str, redirect: str) -> str:
    """Trade the code for tokens; keep the refresh token only if it is Плітківці's."""
    env = _env(root)
    try:
        response = client.post(
            TOKEN_API,
            data={
                "client_id": env.get("YOUTUBE_ANALYTICS_CLIENT_ID", ""),
                "client_secret": env.get("YOUTUBE_ANALYTICS_CLIENT_SECRET", ""),
                "code": code,
                "code_verifier": verifier,
                "grant_type": "authorization_code",
                "redirect_uri": redirect,
            },
        )
    except httpx.HTTPError as exc:
        raise AnalyticsError(f"token exchange failed ({type(exc).__name__})") from None
    if response.status_code != 200:
        raise AnalyticsError(f"token exchange failed (HTTP {response.status_code})")
    body = response.json()
    access, refresh = str(body.get("access_token", "")), str(body.get("refresh_token", ""))
    granted = set(str(body.get("scope", "")).split())
    if not access or not refresh:
        raise AnalyticsError("Google returned no refresh token; run `hivewood consent` again")
    if not {SCOPE, CHECK_SCOPE} <= granted:
        raise AnalyticsError("not every read scope was ticked on the consent page; run it again")
    try:
        check = client.get(
            f"{DATA_API}/channels",
            params={"part": "id", "mine": "true"},
            headers={"Authorization": f"Bearer {access}"},
        )
    except httpx.HTTPError as exc:
        raise AnalyticsError(f"channel check failed ({type(exc).__name__})") from None
    if check.status_code != 200:
        raise AnalyticsError(f"channel check failed (HTTP {check.status_code})")
    if CHANNEL_ID not in [str(item.get("id")) for item in check.json().get("items", [])]:
        raise WrongChannelError(
            f"you chose another channel, not {HANDLE}; nothing was saved. "
            f"Run `hivewood consent` and pick Плітківці in the account chooser"
        )
    write_token(root, refresh)
    return HANDLE


def run(root: Path, open_browser: bool = True) -> str:
    """The whole flow on this machine; returns the channel handle that was saved."""
    env = _env(root)
    client_id = env.get("YOUTUBE_ANALYTICS_CLIENT_ID", "")
    if not client_id or not env.get("YOUTUBE_ANALYTICS_CLIENT_SECRET"):
        raise AnalyticsError("YOUTUBE_ANALYTICS_CLIENT_ID/SECRET are not set in .env")
    verifier, challenge = pkce()
    state = secrets.token_urlsafe(16)
    _Receiver.result = {}
    with socketserver.TCPServer(("127.0.0.1", 0), _Receiver) as server:
        redirect = f"http://127.0.0.1:{server.server_address[1]}"
        url = auth_url(client_id, redirect, challenge, state)
        server.timeout = 1
        if open_browser:
            import subprocess

            subprocess.Popen(  # noqa: S603
                ["google-chrome", url],  # noqa: S607
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            print(url)
        for _ in range(WAIT_S):
            server.handle_request()
            if _Receiver.result:
                break
    got = _Receiver.result
    if not got:
        raise AnalyticsError("no answer from the consent page in 5 minutes")
    if got.get("state") != state:
        raise AnalyticsError("the answer does not match this request (state); nothing was saved")
    if "code" not in got:
        raise AnalyticsError(f"consent was not given ({got.get('error', 'no code')})")
    with httpx.Client(timeout=30) as client:
        return store(root, client, got["code"], verifier, redirect)
