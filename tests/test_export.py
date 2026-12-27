"""stats/v1.3 export (T23, T24, T56) from recorded API answers; no live tokens or network."""

import datetime as dt
import json
from pathlib import Path

import httpx
import jsonschema
import pytest

from hivewood.export import export
from hivewood.stats import (
    CHANNEL_ID,
    AnalyticsError,
    WrongChannelError,
    YouTubeAnalytics,
)

FIXTURES = Path(__file__).parent / "fixtures/stats"
ANSWERS = json.loads((FIXTURES / "answers.json").read_text("utf-8"))
# Copy of the producer's contract (schemchuk/producer schema/stats.v1.3.json at b843408).
SCHEMA = json.loads((FIXTURES / "stats.v1.3.json").read_text("utf-8"))
NOW = dt.datetime(2026, 12, 4, 7, 0, tzinfo=dt.UTC)


class Recorded:
    def __init__(self, fail_videos: bool = False, deny: bool = False, no_public: bool = False):
        self.requests: list[httpx.Request] = []
        self.fail_videos = fail_videos
        self.deny = deny
        self.no_public = no_public

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path, params = request.url.path, request.url.params
        if request.url.host == "oauth2.googleapis.com":
            return httpx.Response(200, json=ANSWERS["token"])
        if path.endswith("/channels"):
            return httpx.Response(200, json=ANSWERS["channel"])
        if path.endswith("/playlistItems"):
            return httpx.Response(200, json=ANSWERS["uploads"])
        if path.endswith("/videos") and params.get("part") == "statistics":
            return httpx.Response(
                200, json={"items": []} if self.no_public else ANSWERS["public"][params["id"]]
            )
        if path.endswith("/videos"):
            if self.fail_videos:
                return httpx.Response(500)
            return httpx.Response(200, json=ANSWERS["videos"])
        assert params["ids"] == f"channel=={CHANNEL_ID}"  # never MINE: that is another channel
        if self.deny:
            return httpx.Response(403, json={"error": {"message": "no access"}})
        if "filters" not in params:  # the channel check
            return httpx.Response(200, json={"rows": [[1]]})
        video = params["filters"].removeprefix("video==")
        kind = {
            "elapsedVideoTimeRatio": "retention",
            "insightTrafficSourceType": "traffic",
        }.get(params["dimensions"], "totals")
        return httpx.Response(200, json=ANSWERS[kind][video])


def _episode(root: Path, episode_id: str, date: str, title: str, timeline: bool) -> None:
    folder = root / "episodes" / episode_id
    folder.mkdir(parents=True)
    (folder / "episode.yaml").write_text(
        f"id: {episode_id}\ntitle: {title}\ndate: {date}\n", encoding="utf-8"
    )
    if timeline:
        out = root / "out" / episode_id
        out.mkdir(parents=True)
        lines = [
            {"index": 0, "who": "odarka", "text": "секретна репліка", "start": 0, "end": 78},
            {"index": 1, "who": "opanas", "text": "ще одна", "start": 86, "end": 520},
        ]
        (out / "timeline.json").write_text(
            json.dumps({"fps": 30, "seconds": 17.33, "lines": lines}), encoding="utf-8"
        )


@pytest.fixture
def root(tmp_path, monkeypatch):
    for name in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN"):
        monkeypatch.setenv(f"YOUTUBE_ANALYTICS_{name}", f"fixture-{name.lower()}")
    monkeypatch.setenv("YOUTUBE_API_KEY", "fixture-data-key")
    (tmp_path / "queue.yaml").write_text(
        "items:\n"
        "- {episode: 001-pilot, state: approved}\n"
        "- {episode: 002-20261201, state: released, release_tag: reel/002-20261201}\n"
        "- {episode: 003-20261202, state: released, release_tag: reel/003-20261202}\n",
        encoding="utf-8",
    )
    _episode(tmp_path, "002-20261201", "2026-12-01", "Пенальті на педалях", timeline=False)
    _episode(tmp_path, "003-20261202", "2026-12-02", "Будильник на одне слово", timeline=True)
    return tmp_path


def _api(root: Path, recorded: Recorded) -> YouTubeAnalytics:
    return YouTubeAnalytics(root, httpx.Client(transport=httpx.MockTransport(recorded)))


def _read(root: Path, video: str) -> dict:
    doc = json.loads((root / "stats" / f"{video}.json").read_text("utf-8"))
    jsonschema.validate(doc, SCHEMA, format_checker=jsonschema.FormatChecker())
    return doc


def test_a_pair_is_told_by_its_short_version(root):  # T100
    """YouTube has the short one: the long one's length and plan would misread its numbers."""
    queue = root / "queue.yaml"
    tag = "release_tag: reel/003-20261202"
    text = queue.read_text("utf-8").replace(tag, f"{tag}, short_tag: reel/003-20261202-short")
    queue.write_text(text, "utf-8")
    for name, seconds, plan in (
        ("003-20261202", 78.0, "plan-long"),
        ("003-20261202-short", 23.5, "plan-short"),
    ):
        out = root / "out" / name
        out.mkdir(exist_ok=True)
        lines = [{"index": 0, "start": 0, "end": 60}]
        (out / "timeline.json").write_text(
            json.dumps({"fps": 30, "seconds": seconds, "lines": lines}), "utf-8"
        )
        (out / "shotplan.json").write_text(
            json.dumps({"contract": "shotplan/v1.2", "id": plan}), "utf-8"
        )
    export(_api(root, Recorded()), root, NOW)
    doc = _read(root, "vidRich0001")
    assert (doc["duration_s"], doc["plan_id"]) == (23.5, "plan-short")
    assert doc["timeline"] == [{"kind": "line", "id": "l0", "start_s": 0.0, "end_s": 2.0}]
    assert doc["episode_id"] == "003-20261202"  # still the episode of the queue


def test_recorded_answer_becomes_a_valid_file(root):
    result = export(_api(root, Recorded()), root, NOW)

    assert sorted(result.written) == ["vidPoor0001", "vidRich0001"]
    assert result.skipped == {}
    doc = _read(root, "vidRich0001")
    assert doc["episode_id"] == "003-20261202"
    assert doc["plan_id"] is None
    assert doc["published_at"] == "2026-12-02T17:00:04Z"
    assert doc["period"] == {"start": "2026-12-02", "end": "2026-12-03"}
    assert doc["duration_s"] == 17.33
    assert doc["totals"] == {
        "views": 412,
        "engaged_views": 287,
        "average_view_percentage": 81.4,
        "average_view_duration_s": 14.0,
        "likes": 31,
        "comments": 4,
        "shares": 6,
        "subscribers_gained": 2,
        "source": "analytics",
    }
    assert doc["contract"] == "stats/v1.3" and doc["format"] == "short"
    assert doc["totals"]["source"] == "analytics"
    assert doc["traffic"] == {"SHORTS": 380, "YT_CHANNEL": 21, "YT_SEARCH": 11}
    ratios = [p["elapsedVideoTimeRatio"] for p in doc["retention"]["points"]]
    assert doc["retention"]["status"] == "ok" and ratios == [0.01, 0.5, 1.0]
    assert doc["timeline"] == [
        {"kind": "line", "id": "l0", "start_s": 0.0, "end_s": 2.6},
        {"kind": "line", "id": "l1", "start_s": 2.867, "end_s": 17.333},
    ]


def _plan(root: Path, episode_id: str, text: str) -> None:
    (root / "out" / episode_id / "shotplan.json").write_text(text, encoding="utf-8")


def test_plan_id_comes_from_the_shot_plan(root):
    plan = "plan-003-20261202-lively-comedy-20261202T100000Z"
    _plan(root, "003-20261202", json.dumps({"contract": "shotplan/v1.2", "id": plan}))

    export(_api(root, Recorded()), root, NOW)

    assert _read(root, "vidRich0001")["plan_id"] == plan
    assert _read(root, "vidPoor0001")["plan_id"] is None  # released before the director


@pytest.mark.parametrize(
    "text",
    [
        "{not json",
        json.dumps({"contract": "script/v1", "id": "plan-x"}),
        json.dumps({"contract": "shotplan/v2", "id": "plan-x"}),
        json.dumps({"contract": "shotplan/v1.2"}),
        json.dumps({"contract": "shotplan/v1.2", "id": "bad id with spaces"}),
        json.dumps(["shotplan/v1"]),
    ],
)
def test_a_broken_plan_gives_null_with_a_warning_and_the_export_goes_on(root, caplog, text):
    _plan(root, "003-20261202", text)

    result = export(_api(root, Recorded()), root, NOW)

    assert sorted(result.written) == ["vidPoor0001", "vidRich0001"]
    assert _read(root, "vidRich0001")["plan_id"] is None
    assert "plan_id null" in caplog.text


def test_no_line_text_and_no_token_in_files(root):
    export(_api(root, Recorded()), root, NOW)
    text = (root / "stats" / "vidRich0001.json").read_text("utf-8")
    assert "секретна" not in text and "odarka" not in text
    assert "fixture-" not in text and "recorded-access-token" not in text


def test_video_without_analytics_takes_the_public_counters_and_says_so(root):
    export(_api(root, Recorded()), root, NOW)
    doc = _read(root, "vidPoor0001")
    assert doc["retention"] == {"status": "not_enough_data"}
    assert doc["totals"] == {
        "views": 6,
        "engaged_views": None,
        "average_view_percentage": None,
        "average_view_duration_s": None,
        "likes": 1,
        "source": "public",
    }
    # No comments counter, no traffic: left out, never written as zeros.
    assert "comments" not in doc["totals"] and "traffic" not in doc
    # No timeline on this machine: the length comes from the Data API, lines stay empty.
    assert doc["duration_s"] == 17.0 and doc["timeline"] == []


def test_video_unknown_to_both_is_skipped_not_zeroed(root):
    result = export(_api(root, Recorded(no_public=True)), root, NOW)
    assert result.skipped == {"002-20261201": "YouTube has no numbers for it yet"}
    assert not (root / "stats" / "vidPoor0001.json").exists()


def test_a_token_with_no_access_to_the_channel_stops_before_any_file(root):
    recorded = Recorded(deny=True)
    with pytest.raises(WrongChannelError, match="cannot read @plitkivtsi"):
        export(_api(root, recorded), root, NOW)
    assert not list((root / "stats").glob("*.json"))
    assert len([r for r in recorded.requests if r.url.path.endswith("/reports")]) == 1


def test_episode_without_its_upload_is_skipped_and_named(root):
    _episode(root, "004-20261203", "2026-12-03", "Ще не на каналі", timeline=False)
    with (root / "queue.yaml").open("a", encoding="utf-8") as queue:
        queue.write("- {episode: 004-20261203, state: released}\n")
    result = export(_api(root, Recorded()), root, NOW)
    assert result.skipped == {"004-20261203": "no single upload on its release day"}
    assert not (root / "stats" / "004-20261203.json").exists()


def test_rerun_rewrites_the_same_files(root):
    export(_api(root, Recorded()), root, NOW)
    export(_api(root, Recorded()), root, NOW + dt.timedelta(days=1))
    assert sorted(p.name for p in (root / "stats").iterdir()) == [
        "vidPoor0001.json",
        "vidRich0001.json",
    ]
    assert _read(root, "vidRich0001")["period"]["end"] == "2026-12-04"


def test_api_failure_raises_without_writing(root):
    with pytest.raises(AnalyticsError, match="videos lookup failed"):
        export(_api(root, Recorded(fail_videos=True)), root, NOW)
    assert not list((root / "stats").glob("*.json"))


def test_nothing_released_makes_no_calls(tmp_path):
    (tmp_path / "queue.yaml").write_text("items: []\n", encoding="utf-8")
    recorded = Recorded()
    assert export(_api(tmp_path, recorded), tmp_path, NOW).written == []
    assert recorded.requests == []


def test_the_sunday_episode_is_long_with_its_watch_minutes(root, monkeypatch):
    """T68: the Sunday episode is exported as `format: long` with the minutes watched."""
    path = root / "episodes" / "003-20261202" / "episode.yaml"
    path.write_text(path.read_text("utf-8") + "format: long\n", encoding="utf-8")
    rich = ANSWERS["totals"]["vidRich0001"]
    answer = {
        "columnHeaders": rich["columnHeaders"] + [{"name": "estimatedMinutesWatched"}],
        "rows": [rich["rows"][0] + [96.5]],
    }
    monkeypatch.setitem(ANSWERS["totals"], "vidRich0001", answer)
    export(_api(root, Recorded()), root, NOW)
    doc = _read(root, "vidRich0001")
    assert doc["format"] == "long" and doc["totals"]["watch_minutes"] == 96.5
    assert _read(root, "vidPoor0001")["format"] == "short"
