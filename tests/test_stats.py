"""Own-channel Analytics report from recorded API answers; no live tokens or network."""

import datetime as dt
import json
from pathlib import Path

import httpx
import pytest

from hivewood.stats import (
    CHANNEL_ID,
    AnalyticsError,
    WrongChannelError,
    YouTubeAnalytics,
    build_report,
    format_report,
)

ANSWERS = json.loads(
    (Path(__file__).parent / "fixtures/youtube_analytics/answers.json").read_text("utf-8")
)
NOW = dt.datetime(2026, 11, 30, 20, 0, tzinfo=dt.UTC)


class Recorded:
    def __init__(self):
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json=ANSWERS["token"])
        if request.url.path.endswith("/channels"):
            return httpx.Response(200, json=ANSWERS["channel"])
        if request.url.path.endswith("/playlistItems"):
            return httpx.Response(200, json=ANSWERS["uploads"])
        if request.url.path.endswith("/videos"):
            return httpx.Response(200, json=ANSWERS["statistics"])
        params = request.url.params
        if params.get("dimensions") == "day":
            answer = ANSWERS["days"]
        elif params.get("dimensions") == "creatorContentType":
            answer = ANSWERS["progress"]
        elif params.get("dimensions") == "video" and params.get("startDate") == "2026-11-29":
            answer = ANSWERS["yesterday"]
        elif params.get("dimensions") == "video":
            answer = ANSWERS["week"]
        else:
            answer = ANSWERS["subscribers"]
        return httpx.Response(200, json=answer)


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("YOUTUBE_ANALYTICS_CLIENT_ID", "fixture-client-id")
    monkeypatch.setenv("YOUTUBE_ANALYTICS_CLIENT_SECRET", "fixture-client-secret")
    monkeypatch.setenv("YOUTUBE_ANALYTICS_REFRESH_TOKEN", "fixture-refresh-token")
    monkeypatch.setenv("YOUTUBE_API_KEY", "fixture-data-key")
    recorded = Recorded()
    client = httpx.Client(transport=httpx.MockTransport(recorded))
    return YouTubeAnalytics(tmp_path, client), recorded


def test_report_uses_only_short_engaged_views_and_maps_episode_titles(api):
    client, recorded = api
    report = build_report(client, NOW)

    assert report.day == dt.date(2026, 11, 29)  # Berlin calendar date for the scheduled report.
    assert report.episodes[0]["title"] == "Новий епізод"
    assert report.episodes[0]["averageViewPercentage"] == 63.5
    assert report.shorts_engaged_90d == 1234
    assert report.subscribers_gained == 4
    assert report.week[0]["title"] == "Епізод тижня"
    queries = [r for r in recorded.requests if r.url.path.endswith("/reports")]
    assert len(queries) == 5  # the channel check, then four (videos, week, Shorts, days)
    assert report.channel_day == {
        "day": "2026-11-29",
        "views": 789,
        "engagedViews": 214,
        "subscribersGained": 4,
    }
    assert all(r.headers["Authorization"] == "Bearer recorded-access-token" for r in queries)
    assert any(r.url.params.get("filters") == "video==yesterday-id,week-id" for r in queries)
    assert any(r.url.params.get("dimensions") == "creatorContentType" for r in queries)

    text = format_report(report)
    assert "120 переглядів, 80 зацікавлених, досмотр 63.5%" in text
    assert "Канал за 29.11: 789 переглядів, 214 зацікавлених, +4 підписників." in text
    assert "запізненням" not in text  # the day asked for is the day answered
    assert ": 1\u00a0234 (" in text
    assert "🏆 Епізод тижня — 420." in text
    assert "немає" not in text and "невідом" not in text


def test_lagging_analytics_gives_public_counters_and_the_last_answered_day(api):
    """T60: Analytics has no row for yesterday yet; the report still carries numbers."""
    client, recorded = api
    headers = ANSWERS["yesterday"]["columnHeaders"]
    first_day = dict(ANSWERS["days"], rows=ANSWERS["days"]["rows"][:1])

    def lagging(request):
        params = request.url.params
        if params.get("dimensions") == "video" and params.get("startDate") == "2026-11-29":
            return httpx.Response(200, json={"columnHeaders": headers})
        if params.get("dimensions") == "day":
            return httpx.Response(200, json=first_day)
        return recorded(request)

    client.client = httpx.Client(transport=httpx.MockTransport(lagging))
    report = build_report(client, NOW)
    assert report.episodes[0]["public"] == {"views": 459, "likes": 4, "comments": 0}
    text = format_report(report)
    assert "459 переглядів, 4 лайків, 0 коментарів (лічильник на сторінці відео)" in text
    assert "Канал за 28.11: 700 переглядів" in text
    assert "запізненням 2–3 дні" in text
    assert "немає" not in text


def test_every_query_names_the_channel_not_mine(api):
    client, recorded = api
    build_report(client, NOW)
    queries = [r for r in recorded.requests if r.url.path.endswith("/reports")]
    assert queries and all(r.url.params["ids"] == f"channel=={CHANNEL_ID}" for r in queries)


def test_report_stops_when_youtube_refuses_the_channel(api):
    client, recorded = api

    def refused(request):
        if request.url.path.endswith("/reports"):
            return httpx.Response(403, json={"error": {"message": "no access"}})
        return recorded(request)

    client.client = httpx.Client(transport=httpx.MockTransport(refused))
    with pytest.raises(WrongChannelError, match="cannot read @plitkivtsi"):
        build_report(client, NOW)


def test_empty_channel_without_uploads_playlist_still_reports(api):
    client, recorded = api
    original = recorded.__call__

    def no_playlist(request):
        if request.url.path.endswith("/playlistItems"):
            return httpx.Response(404, json={"error": {"reason": "playlistNotFound"}})
        return original(request)

    client.client = httpx.Client(transport=httpx.MockTransport(no_playlist))
    report = build_report(client, NOW)

    assert report.episodes == []
    assert format_report(report)


def test_api_error_does_not_echo_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv("YOUTUBE_ANALYTICS_CLIENT_ID", "secret-id")
    monkeypatch.setenv("YOUTUBE_ANALYTICS_CLIENT_SECRET", "secret-value")
    monkeypatch.setenv("YOUTUBE_ANALYTICS_REFRESH_TOKEN", "refresh-value")

    def rejected(request):
        return httpx.Response(401, text="refresh-value secret-value")

    api = YouTubeAnalytics(tmp_path, httpx.Client(transport=httpx.MockTransport(rejected)))
    with pytest.raises(AnalyticsError, match="HTTP 401") as error:
        api.query(dt.date(2026, 1, 1), dt.date(2026, 1, 1), "views")
    assert "secret-value" not in str(error.value)
    assert "refresh-value" not in str(error.value)
