"""Daily `stats/v1.3` export of released episodes for the producer and the director (T23, T24).

One file per published video, `stats/<video_id>.json`, in the producer's contract
`stats/v1.3` (schemchuk/producer, ADR 011, its T20, T43): ids, the format (`short`, or `long`
for the Sunday episode, T68), totals with the minutes watched, likes, comments,
shares and subscribers gained, views by traffic source, the retention curve and the
timeline of lines by id. An episode with two versions (T100) has its short one on YouTube:
the length, the timeline and the plan are that one's. Never the text of a line or a title,
never a token. Read-only: the same YouTube Analytics token as the daily report (H7, T18).
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import yaml

from hivewood.stats import DATA_API, PACIFIC, REPORT_ZONE, AnalyticsError, YouTubeAnalytics

CONTRACT = "stats/v1.3"
PROJECT = "hivewood"
STATS_DIR = Path("stats")
TOTALS = (
    "views,engagedViews,averageViewPercentage,averageViewDuration,"
    "likes,comments,shares,subscribersGained,estimatedMinutesWatched"
)
# Counts of stats/v1.1 `totals`, by YouTube Analytics metric; left out when YouTube gives none.
COUNTS = {
    "likes": "likes",
    "comments": "comments",
    "shares": "shares",
    "subscribers_gained": "subscribersGained",
}
RETENTION = "audienceWatchRatio,relativeRetentionPerformance"
_DURATION = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?$")

log = logging.getLogger(__name__)
PLAN_CONTRACT = re.compile(r"shotplan/v1(\.\d+)*")
PLAN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")  # the id of stats/v1.2


@dataclass
class ExportResult:
    written: list[str] = field(default_factory=list)
    skipped: dict[str, str] = field(default_factory=dict)


def _released(root: Path) -> list[dict[str, Any]]:
    """Released episodes from queue.yaml with their date and title from episode.yaml."""
    queue = yaml.safe_load((root / "queue.yaml").read_text(encoding="utf-8")) or {}
    found = []
    for item in queue.get("items", []):
        if item.get("state") != "released":
            continue
        episode_id = str(item.get("episode", ""))
        path = root / "episodes" / episode_id / "episode.yaml"
        try:
            episode = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            continue
        if isinstance(episode.get("date"), dt.date):
            found.append(
                {
                    "id": episode_id,
                    # the folder of the video on YouTube: the short version's, if there is one
                    "built": str(item.get("short_tag") or "").partition("/")[2] or episode_id,
                    "date": episode["date"],
                    "title": episode.get("title"),
                    "format": "long" if episode.get("format") == "long" else "short",
                }
            )
    return found


def _match(episode: dict[str, Any], uploads: list[dict[str, str]]) -> dict[str, str] | None:
    """The upload of an episode: published the same Berlin day; the title decides a tie."""
    same_day = [u for u in uploads if u["date"] == episode["date"].isoformat()]
    if len(same_day) == 1:
        return same_day[0]
    titled = [u for u in same_day if u["title"] == episode["title"]]
    return titled[0] if len(titled) == 1 else None


def _durations(api: YouTubeAnalytics, ids: list[str]) -> dict[str, float]:
    """Length of each video from the Data API (1 unit for up to 50 ids)."""
    if not ids:
        return {}
    key = api._required("YOUTUBE_API_KEY")
    try:
        response = api.client.get(
            f"{DATA_API}/videos", params={"part": "contentDetails", "id": ",".join(ids), "key": key}
        )
    except httpx.HTTPError as exc:
        raise AnalyticsError(f"YouTube Data API request failed ({type(exc).__name__})") from None
    if response.status_code != 200:
        raise AnalyticsError(f"YouTube Data API videos lookup failed (HTTP {response.status_code})")
    found = {}
    for item in response.json().get("items", []):
        match = _DURATION.match(item.get("contentDetails", {}).get("duration", ""))
        if match:
            hours, minutes, seconds = (float(g or 0) for g in match.groups())
            found[str(item["id"])] = hours * 3600 + minutes * 60 + seconds
    return found


def _timeline(root: Path, episode_id: str) -> tuple[list[dict[str, Any]], float | None]:
    """Lines of the rendered episode by id (`l<index>`), and its exact length."""
    path = root / "out" / episode_id / "timeline.json"
    if not path.is_file():
        return [], None
    data = json.loads(path.read_text(encoding="utf-8"))
    fps = float(data["fps"])
    segments = [
        {
            "kind": "line",
            "id": f"l{line['index']}",
            "start_s": round(line["start"] / fps, 3),
            "end_s": round(line["end"] / fps, 3),
        }
        for line in data.get("lines", [])
    ]
    return segments, float(data["seconds"])


def _plan_id(root: Path, episode_id: str) -> str | None:
    """The id of the director's plan the episode was shot from (T65), or None.

    None for releases before the director (no `out/<episode>/shotplan.json`); a plan file that
    cannot be read, or is not a `shotplan/v1.x` with an id, is warned about and gives None, so
    the export goes on.
    """
    path = root / "out" / episode_id / "shotplan.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        log.warning("stats export: plan of %s unreadable, plan_id null: %s", episode_id, error)
        return None
    contract = data.get("contract") if isinstance(data, dict) else None
    plan_id = data.get("id") if isinstance(data, dict) else None
    if not (
        isinstance(contract, str)
        and PLAN_CONTRACT.fullmatch(contract)
        and isinstance(plan_id, str)
        and PLAN_ID.fullmatch(plan_id)
    ):
        log.warning("stats export: %s is not a shotplan/v1 with an id, plan_id null", path)
        return None
    return plan_id


def _number(row: dict[str, Any], key: str) -> float | None:
    value = row.get(key)
    return float(value) if value is not None else None


def build_stats(
    api: YouTubeAnalytics,
    episode: dict[str, Any],
    upload: dict[str, str],
    duration_s: float,
    timeline: list[dict[str, Any]],
    now: dt.datetime,
    plan_id: str | None = None,
) -> dict[str, Any] | None:
    """One `stats/v1.3` document, or None when YouTube has no numbers for the video.

    Analytics first. With no Analytics row for the video (it is young, or too small), the totals
    are the public counters (views, likes, comments) and `totals.source` says `public`; the
    numbers Analytics alone has are null or left out, never zeros (T56).
    """
    video = upload["id"]
    published = dt.datetime.fromisoformat(upload["published_at"].replace("Z", "+00:00"))
    start = published.astimezone(PACIFIC).date()
    end = max(now.astimezone(PACIFIC).date(), start)
    rows = api.query(start, end, TOTALS, dimensions="video", filters=f"video=={video}")
    totals = rows[0] if rows and rows[0].get("views") is not None else {}
    public = None if totals else api.public_statistics(video)
    if not totals and public is None:
        return None
    curve = api.query(
        start, end, RETENTION, dimensions="elapsedVideoTimeRatio", filters=f"video=={video}"
    )
    points = sorted(
        (
            {
                "elapsedVideoTimeRatio": float(row["elapsedVideoTimeRatio"]),
                "audienceWatchRatio": float(row["audienceWatchRatio"]),
                "relativeRetentionPerformance": float(row["relativeRetentionPerformance"]),
            }
            for row in curve
        ),
        key=lambda point: point["elapsedVideoTimeRatio"],
    )
    sources = api.query(
        start, end, "views", dimensions="insightTrafficSourceType", filters=f"video=={video}"
    )
    traffic = {
        str(row["insightTrafficSourceType"]): int(_number(row, "views") or 0) for row in sources
    }
    counts = (
        {key: value for key, value in public.items() if key != "views"}
        if public is not None
        else {
            field: int(value)
            for field, metric in COUNTS.items()
            if (value := _number(totals, metric)) is not None
        }
    )
    doc: dict[str, Any] = {
        "contract": CONTRACT,
        "made_at": now.astimezone(dt.UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "project": PROJECT,
        "video_id": video,
        "episode_id": episode["id"],
        "plan_id": plan_id,
        "published_at": published.astimezone(dt.UTC)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "duration_s": duration_s,
        "format": episode.get("format", "short"),
        "totals": {
            "views": public["views"] if public is not None else int(_number(totals, "views") or 0),
            "engaged_views": (
                None if public is not None else int(_number(totals, "engagedViews") or 0)
            ),
            "average_view_percentage": _number(totals, "averageViewPercentage"),
            "average_view_duration_s": _number(totals, "averageViewDuration"),
            **counts,
            **(
                {"watch_minutes": minutes}
                if public is None
                and (minutes := _number(totals, "estimatedMinutesWatched")) is not None
                else {}
            ),
            "source": "public" if public is not None else "analytics",
        },
        "retention": (
            {"status": "ok", "points": points} if points else {"status": "not_enough_data"}
        ),
        "timeline": timeline,
    }
    if traffic:
        doc["traffic"] = traffic
    return doc


def export(api: YouTubeAnalytics, root: Path, now: dt.datetime | None = None) -> ExportResult:
    """Write `stats/<video_id>.json` for every released episode found on the channel."""
    current = now or dt.datetime.now(dt.UTC)
    result = ExportResult()
    episodes = _released(root)
    if not episodes:
        return result
    api.verify_channel()
    first = min(e["date"] for e in episodes)
    uploads = api.recent_uploads(first, current.astimezone(REPORT_ZONE).date())
    matched = []
    for episode in episodes:
        upload = _match(episode, uploads)
        if upload is None:
            result.skipped[episode["id"]] = "no single upload on its release day"
        else:
            matched.append((episode, upload))
    durations = _durations(api, [upload["id"] for _, upload in matched])
    out = root / STATS_DIR
    out.mkdir(parents=True, exist_ok=True)
    for episode, upload in matched:
        timeline, seconds = _timeline(root, episode["built"])
        duration = seconds or durations.get(upload["id"])
        if not duration:
            result.skipped[episode["id"]] = "length unknown"
            continue
        doc = build_stats(
            api, episode, upload, duration, timeline, current, _plan_id(root, episode["built"])
        )
        if doc is None:
            result.skipped[episode["id"]] = "YouTube has no numbers for it yet"
            continue
        path = out / f"{upload['id']}.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)
        result.written.append(upload["id"])
    for episode_id, reason in result.skipped.items():
        log.warning("stats export skipped %s: %s", episode_id, reason)
    return result
