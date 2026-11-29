"""Market scan: rising Ukrainian Shorts from the YouTube Data API (T05, ADR 006, F2, F3).

`hivewood monitor` runs the search set of `research/queries.yaml` (region UA, language uk,
the last 7 days, by view count, short videos), reads the details of every video found, keeps
Shorts by length and writes the best of them by views per day to `research/YYYY-MM-DD.yaml`.
Items already seen in an earlier snapshot get their gain per day since then; `rising` marks
those that keep their pace or speed up. Quota is counted per call and capped by `budget`.

The key comes from `YOUTUBE_API_KEY` (environment, else `.env` in the repo root) and never
appears in a message or a file.
"""

from __future__ import annotations

import datetime as dt
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import yaml

API = "https://www.googleapis.com/youtube/v3"
QUERIES = Path("research/queries.yaml")
RESEARCH = Path("research")
SNAPSHOT = re.compile(r"^\d{4}-\d{2}-\d{2}\.yaml$")
COST = {"search": 100, "videos": 1}  # quota units per call
BATCH = 50  # ids per videos.list call

RUSSIAN_ONLY = set("ыэъё")
UKRAINIAN_ONLY = set("іїєґ")


class MonitorError(Exception):
    """The scan cannot go on: no key, quota gone, or a bad answer from the API."""


@dataclass
class Settings:
    queries: list[str]
    region: str = "UA"
    language: str = "uk"
    days: int = 7
    max_length_s: int = 180
    keep: int = 50
    budget: int = 2500

    @classmethod
    def load(cls, path: Path) -> Settings:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not data.get("queries"):
            raise MonitorError(f"{path}: no queries")
        return cls(**data)


def api_key(root: Path) -> str:
    key = os.environ.get("YOUTUBE_API_KEY", "")
    env = root / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "YOUTUBE_API_KEY":
                key = value.strip().strip("'\"")
    if not key:
        raise MonitorError("YOUTUBE_API_KEY is not set (environment or .env)")
    return key


@dataclass
class YouTube:
    """The two calls the scan needs, with the quota they cost."""

    key: str
    budget: int
    client: httpx.Client = field(default_factory=lambda: httpx.Client(timeout=30))
    used: int = 0

    def _get(self, what: str, params: dict[str, Any]) -> dict[str, Any]:
        if self.used + COST[what] > self.budget:
            raise MonitorError(f"quota budget {self.budget} would be passed ({self.used} used)")
        try:
            r = self.client.get(f"{API}/{what}", params=params | {"key": self.key})
        except httpx.HTTPError as e:  # the message would carry the URL with the key
            raise MonitorError(f"{what}: {type(e).__name__}") from None
        self.used += COST[what]  # failed calls cost quota too
        if r.status_code != 200:
            raise MonitorError(f"{what}: HTTP {r.status_code} {_reason(r)}")
        return r.json()

    def search(self, query: str, s: Settings, after: dt.datetime) -> list[str]:
        answer = self._get(
            "search",
            {
                "part": "id",
                "type": "video",
                "q": query,
                "regionCode": s.region,
                "relevanceLanguage": s.language,
                "publishedAfter": after.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "order": "viewCount",
                "videoDuration": "short",
                "maxResults": 50,
            },
        )
        return [i["id"]["videoId"] for i in answer.get("items", []) if "videoId" in i["id"]]

    def videos(self, ids: list[str]) -> list[dict[str, Any]]:
        found: list[dict[str, Any]] = []
        for start in range(0, len(ids), BATCH):
            answer = self._get(
                "videos",
                {
                    "part": "snippet,contentDetails,statistics",
                    "id": ",".join(ids[start : start + BATCH]),
                    "maxResults": BATCH,
                },
            )
            found.extend(answer.get("items", []))
        return found


def _reason(r: httpx.Response) -> str:
    try:
        errors = r.json()["error"]["errors"]
        return ", ".join(e.get("reason", "?") for e in errors)
    except (ValueError, KeyError, TypeError):
        return ""


DURATION = re.compile(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


def seconds(iso: str) -> int:
    """ISO 8601 duration (`PT1M5S`) in seconds; 0 when it cannot be read."""
    m = DURATION.match(iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def russian(snippet: dict[str, Any]) -> bool:
    """Russian by letters of the title; the language tags only when the letters say nothing.

    Many Ukrainian channels keep a `ru` audio tag from their account defaults, so a title
    with і/ї/є/ґ stays even when tagged `ru`.
    """
    letters = set(snippet.get("title", "").lower())
    if letters & UKRAINIAN_ONLY:
        return False
    if letters & RUSSIAN_ONLY:
        return True
    tags = (snippet.get("defaultAudioLanguage"), snippet.get("defaultLanguage"))
    return any(str(t or "").lower().startswith("ru") for t in tags)


def item(video: dict[str, Any], query: str, now: dt.datetime) -> dict[str, Any]:
    sn, st = video["snippet"], video.get("statistics", {})
    published = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
    age = max((now - published).total_seconds() / 86400, 0.25)
    views = int(st.get("viewCount", 0))
    return {
        "id": video["id"],
        "title": sn.get("title", ""),
        "channel": sn.get("channelTitle", ""),
        "views": views,
        "likes": int(st.get("likeCount", 0)),
        "comments": int(st.get("commentCount", 0)),
        "age_days": round(age, 1),
        "views_per_day": round(views / age),
        "length_s": seconds(video["contentDetails"].get("duration", "")),
        "query": query,
    }


def history(research: Path, today: dt.date) -> dict[str, tuple[dt.date, int]]:
    """Views of every item in earlier snapshots, the latest sighting first."""
    seen: dict[str, tuple[dt.date, int]] = {}
    for path in sorted(research.glob("*.yaml"), reverse=True):
        if not SNAPSHOT.match(path.name) or dt.date.fromisoformat(path.stem) >= today:
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for it in data.get("items") or ():
            seen.setdefault(str(it["id"]), (dt.date.fromisoformat(path.stem), int(it["views"])))
    return seen


def previous_queries(research: Path, today: dt.date) -> dict[str, int]:
    """Views per day by query in the latest earlier snapshot."""
    for path in sorted(research.glob("*.yaml"), reverse=True):
        if SNAPSHOT.match(path.name) and dt.date.fromisoformat(path.stem) < today:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            return {q["query"]: int(q["views_per_day"]) for q in data.get("queries") or ()}
    return {}


def mark(items: list[dict[str, Any]], seen: dict[str, tuple[dt.date, int]], today: dt.date):
    for it in items:
        if it["id"] not in seen:
            it["new"] = True
            continue
        when, views = seen[it["id"]]
        gain = round((it["views"] - views) / max((today - when).days, 1))
        it["seen"] = when.isoformat()
        it["gain_per_day"] = gain
        it["rising"] = gain >= it["views_per_day"]


def scan(
    yt: YouTube, s: Settings, root: Path, now: dt.datetime | None = None
) -> tuple[Path, dict[str, Any]]:
    now = now or dt.datetime.now(dt.UTC)
    today = now.date()
    after = now - dt.timedelta(days=s.days)

    first_query: dict[str, str] = {}
    found_by: dict[str, int] = {}
    for query in s.queries:
        ids = yt.search(query, s, after)
        found_by[query] = len(ids)
        for vid in ids:
            first_query.setdefault(vid, query)

    kept, dropped = [], {"long": 0, "russian": 0}
    for video in yt.videos(list(first_query)):
        it = item(video, first_query[video["id"]], now)
        if not 0 < it["length_s"] <= s.max_length_s:
            dropped["long"] += 1
        elif russian(video["snippet"]):
            dropped["russian"] += 1
        else:
            kept.append(it)
    kept.sort(key=lambda it: it["views_per_day"], reverse=True)

    research = root / RESEARCH
    before = previous_queries(research, today)
    queries = []
    for query in s.queries:
        mine = [it for it in kept if it["query"] == query]
        row = {
            "query": query,
            "found": found_by[query],
            "shorts": len(mine),
            "views_per_day": sum(it["views_per_day"] for it in mine),
        }
        if query in before:
            row["was"] = before[query]
        queries.append(row)

    items = kept[: s.keep]
    mark(items, history(research, today), today)
    snapshot = {
        "date": today.isoformat(),
        "source": "YouTube Data API v3, hivewood monitor",
        "search": {
            "region": s.region,
            "language": s.language,
            "published_after": after.date().isoformat(),
            "order": "viewCount",
            "max_length_s": s.max_length_s,
        },
        "quota_units": yt.used,
        "videos": {"found": len(first_query), "shorts": len(kept), "dropped": dropped},
        "queries": queries,
        "items": items,
    }
    path = research / f"{today.isoformat()}.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    head = (
        "# Market scan by `hivewood monitor` (T05, ADR 006). Items: Shorts sorted by views per\n"
        "# day; `rising` = kept its pace since the last snapshot; `was` = views per day before.\n"
    )
    path.write_text(head + yaml.safe_dump(snapshot, allow_unicode=True, sort_keys=False), "utf-8")
    return path, snapshot


def run(root: Path, now: dt.datetime | None = None, client: httpx.Client | None = None):
    s = Settings.load(root / QUERIES)
    yt = YouTube(api_key(root), s.budget, **({"client": client} if client else {}))
    return scan(yt, s, root, now)
