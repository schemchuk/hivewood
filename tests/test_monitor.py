"""Market scan on recorded YouTube Data API answers (T05). No key, no network.

`fixtures/youtube/answers.json` holds answers recorded in the live run of 2026-11-29, cut
down to two queries: search results trimmed (the second query also lists one Russian and one
too long video, to test the filters), video details without descriptions and thumbnails.
"""

import datetime as dt
import functools
import json
from pathlib import Path

import httpx
import pytest
import yaml

from hivewood import cli, monitor
from hivewood.cli import main
from hivewood.monitor import MonitorError

ANSWERS = json.loads((Path(__file__).parent / "fixtures/youtube/answers.json").read_text("utf-8"))
NOW = dt.datetime(2026, 11, 29, 12, 0, tzinfo=dt.UTC)
KEY = "test-key-never-printed"
QUERIES = ["анекдот українською", "теща анекдот"]


class Recorded:
    """A transport that answers from the recording and keeps every request."""

    def __init__(self, status: int = 200, body: dict | None = None):
        self.requests: list[httpx.Request] = []
        self.status, self.body = status, body

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.status != 200:
            return httpx.Response(self.status, json=self.body)
        if request.url.path.endswith("/search"):
            return httpx.Response(200, json=ANSWERS["search"][request.url.params["q"]])
        wanted = request.url.params["id"].split(",")
        items = [v for v in ANSWERS["videos"]["items"] if v["id"] in wanted]
        return httpx.Response(200, json={"items": items})

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self))


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setenv("YOUTUBE_API_KEY", KEY)
    (tmp_path / "research").mkdir()
    settings = {"queries": QUERIES, "keep": 3, "budget": 2500}
    (tmp_path / monitor.QUERIES).write_text(yaml.safe_dump(settings, allow_unicode=True), "utf-8")
    return tmp_path


def scan(root: Path, api: Recorded | None = None, now: dt.datetime = NOW):
    return monitor.run(root, now=now, client=(api or Recorded()).client())


def test_snapshot_keeps_ukrainian_shorts_by_views_per_day(root):
    path, snap = scan(root)
    assert path == root / "research/2026-11-29.yaml"
    assert yaml.safe_load(path.read_text("utf-8")) == snap
    assert snap["videos"] == {"found": 6, "shorts": 4, "dropped": {"long": 1, "russian": 1}}
    per_day = [it["views_per_day"] for it in snap["items"]]
    assert len(per_day) == 3 and per_day == sorted(per_day, reverse=True)
    top = snap["items"][0]
    assert top["id"] == "yOct0SFpbTg" and top["length_s"] == 6 and top["new"] is True
    assert top["age_days"] == 2.0 and abs(top["views_per_day"] - 179298 / 1.99) < 100
    assert top["query"] == "анекдот українською"  # found by both, the first query wins


def test_search_asks_for_recent_short_ukrainian_videos_by_views(root):
    api = Recorded()
    _, snap = scan(root, api)
    searches = [r.url.params for r in api.requests if r.url.path.endswith("/search")]
    assert [p["q"] for p in searches] == QUERIES
    p = searches[0]
    assert (p["regionCode"], p["relevanceLanguage"]) == ("UA", "uk")
    assert (p["order"], p["videoDuration"], p["type"]) == ("viewCount", "short", "video")
    assert p["publishedAfter"] == "2026-11-22T12:00:00Z"
    assert snap["quota_units"] == 2 * 100 + 1  # two searches, one details call for 6 ids


def test_queries_count_what_each_search_brought(root):
    _, snap = scan(root)
    first, second = snap["queries"]
    assert (first["found"], first["shorts"]) == (4, 4)
    assert (second["found"], second["shorts"]) == (3, 0)  # dup, Russian, too long
    assert "was" not in first


def test_earlier_snapshot_marks_rising_items_and_query_trend(root):
    earlier = {
        "date": "2026-11-28",
        "queries": [{"query": QUERIES[0], "views_per_day": 1000}],
        "items": [
            {"id": "yOct0SFpbTg", "views": 79298},  # +100K in a day: faster than its average
            {"id": "oqDSQz2BQSI", "views": 170000},  # +915 in a day: slowing down
        ],
    }
    (root / "research/2026-11-28.yaml").write_text(yaml.safe_dump(earlier), "utf-8")
    (root / "research/2026-11-27-hand.yaml").write_text("items: [{id: x, views: 1}]", "utf-8")
    _, snap = scan(root)
    by_id = {it["id"]: it for it in snap["items"]}
    fast, slow = by_id["yOct0SFpbTg"], by_id["oqDSQz2BQSI"]
    assert (fast["seen"], fast["gain_per_day"], fast["rising"]) == ("2026-11-28", 100000, True)
    assert (slow["gain_per_day"], slow["rising"]) == (915, False)
    assert "new" not in fast
    assert snap["queries"][0]["was"] == 1000


def test_todays_own_file_is_not_its_history(root):
    scan(root)
    _, again = scan(root)
    assert all(it.get("new") for it in again["items"])


def test_budget_stops_before_the_quota_is_passed(root):
    settings = yaml.safe_load((root / monitor.QUERIES).read_text("utf-8")) | {"budget": 150}
    (root / monitor.QUERIES).write_text(yaml.safe_dump(settings, allow_unicode=True), "utf-8")
    api = Recorded()
    with pytest.raises(MonitorError, match="budget 150"):
        scan(root, api)
    assert len(api.requests) == 1
    assert not list((root / "research").glob("2026-*.yaml"))


def test_api_error_names_the_reason_not_the_key(root):
    body = {"error": {"code": 403, "errors": [{"reason": "quotaExceeded"}]}}
    with pytest.raises(MonitorError) as e:
        scan(root, Recorded(403, body))
    assert "HTTP 403 quotaExceeded" in str(e.value) and KEY not in str(e.value)


def test_network_error_hides_the_url_with_the_key(root):
    def down(request):
        raise httpx.ConnectError(f"cannot reach {request.url}", request=request)

    client = httpx.Client(transport=httpx.MockTransport(down))
    with pytest.raises(MonitorError) as e:
        monitor.run(root, now=NOW, client=client)
    assert "ConnectError" in str(e.value) and KEY not in str(e.value)


def test_key_from_dotenv_or_a_clear_error(tmp_path, monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    with pytest.raises(MonitorError, match="YOUTUBE_API_KEY is not set"):
        monitor.api_key(tmp_path)
    (tmp_path / ".env").write_text("OTHER=1\nYOUTUBE_API_KEY='abc'\n", "utf-8")
    assert monitor.api_key(tmp_path) == "abc"


@pytest.mark.parametrize(
    ("iso", "s"), [("PT6S", 6), ("PT1M5S", 65), ("PT3M", 180), ("PT1H", 3600), ("P0D", 0), ("", 0)]
)
def test_duration(iso, s):
    assert monitor.seconds(iso) == s


@pytest.mark.parametrize(
    ("title", "tag", "ru"),
    [
        ("Поки ще теплий #анекдот", None, False),
        ("народні прикмети #гуморукраїнською", "ru", False),  # Ukrainian letters win
        ("Тёща приехала в гости", None, True),
        ("Анекдот #юмор #шутка", "ru", True),  # no telling letters, the tag decides
        ("Анекдот #shorts", "uk", False),
    ],
)
def test_russian(title, tag, ru):
    assert monitor.russian({"title": title, "defaultAudioLanguage": tag}) is ru


def test_cli_prints_counts(root, monkeypatch, capsys):
    real = monitor.run
    monkeypatch.setattr(
        monitor, "run", functools.partial(real, now=NOW, client=Recorded().client())
    )
    assert main(["monitor", "--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "6 videos, 4 Shorts, 3 kept (0 rising), 201 quota units" in out
    assert cli.STEPS["monitor"]


def test_cli_reports_a_missing_key(root, monkeypatch, capsys):
    monkeypatch.delenv("YOUTUBE_API_KEY")
    assert main(["monitor", "--root", str(root)]) == 1
    assert "YOUTUBE_API_KEY is not set" in capsys.readouterr().err
