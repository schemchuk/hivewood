"""Read-only YouTube Analytics and the daily Telegram report (T18, ADR 006, F17)."""

from __future__ import annotations

import datetime as dt
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import httpx

ANALYTICS_API = "https://youtubeanalytics.googleapis.com/v2"
DATA_API = "https://www.googleapis.com/youtube/v3"
TOKEN_API = "https://oauth2.googleapis.com/token"
CHANNEL_ID = "UCN2eJhawT5VpakXUYizN_Kg"  # Плітківці, H1
HANDLE = "@plitkivtsi"
SCOPE = "https://www.googleapis.com/auth/yt-analytics.readonly"
PACIFIC = ZoneInfo("America/Los_Angeles")
REPORT_ZONE = ZoneInfo("Europe/Berlin")
GOAL = 20_000_000


class AnalyticsError(RuntimeError):
    """Configuration or API error, with credentials and response bodies kept private."""


class WrongChannelError(AnalyticsError):
    """The token does not belong to the channel Hivewood reports on (T56)."""


def _env(root: Path) -> dict[str, str]:
    values = dict(os.environ)
    path = root / ".env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                name, value = line.split("=", 1)
                if not values.get(name.strip()):
                    values[name.strip()] = value.strip().strip("\"'")
    return values


@dataclass
class YouTubeAnalytics:
    root: Path
    client: httpx.Client = field(default_factory=lambda: httpx.Client(timeout=30))
    env: dict[str, str] = field(init=False)
    token: str = field(init=False, default="")
    verified: bool = field(init=False, default=False)

    def __post_init__(self) -> None:
        self.env = _env(self.root)

    def _required(self, name: str) -> str:
        value = self.env.get(name, "")
        if not value:
            raise AnalyticsError(f"{name} is not set in environment or .env")
        return value

    def _access_token(self) -> str:
        if self.token:
            return self.token
        try:
            response = self.client.post(
                TOKEN_API,
                data={
                    "client_id": self._required("YOUTUBE_ANALYTICS_CLIENT_ID"),
                    "client_secret": self._required("YOUTUBE_ANALYTICS_CLIENT_SECRET"),
                    "refresh_token": self._required("YOUTUBE_ANALYTICS_REFRESH_TOKEN"),
                    "grant_type": "refresh_token",
                },
            )
        except httpx.HTTPError as exc:
            raise AnalyticsError(f"OAuth refresh failed ({type(exc).__name__})") from None
        if response.status_code != 200:
            raise AnalyticsError(f"OAuth refresh failed (HTTP {response.status_code})")
        self.token = str(response.json().get("access_token", ""))
        if not self.token:
            raise AnalyticsError("OAuth refresh returned no access token")
        return self.token

    def verify_channel(self) -> None:
        """Stop unless the token may read @plitkivtsi's Analytics (T56).

        The token belongs to the Google account that owns both his channels. `channel==MINE`
        answers for that account's own channel "shemchuk", which looks valid and is wrong, so
        every query names the channel id, and YouTube refuses the query when the token has no
        access to that channel. `channels.list?mine=true` cannot be the check: it would need
        the extra `youtube.readonly` scope, and for this token it names "shemchuk" anyway.
        """
        if self.verified:
            return
        day = dt.datetime.now(PACIFIC).date() - dt.timedelta(days=3)
        try:
            response = self.client.get(
                f"{ANALYTICS_API}/reports",
                params=self._params(day, day, "views"),
                headers={"Authorization": f"Bearer {self._access_token()}"},
            )
        except httpx.HTTPError as exc:
            raise AnalyticsError(f"channel check failed ({type(exc).__name__})") from None
        if response.status_code in (401, 403):
            raise WrongChannelError(
                f"the token cannot read {HANDLE} (HTTP {response.status_code}): it belongs to "
                f"an account with no access to that channel, or is revoked; the numbers "
                f"would be another channel's"
            )
        if response.status_code != 200:
            raise AnalyticsError(f"channel check failed (HTTP {response.status_code})")
        self.verified = True

    def _params(self, start: dt.date, end: dt.date, metrics: str) -> dict[str, str]:
        return {
            "ids": f"channel=={CHANNEL_ID}",
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "metrics": metrics,
        }

    def public_statistics(self, video: str) -> dict[str, int] | None:
        """Public counters of one video (views, likes, comments), or None if YouTube has none.

        A counter the video hides (comments off) is left out, never 0.
        """
        try:
            response = self.client.get(
                f"{DATA_API}/videos",
                params={
                    "part": "statistics",
                    "id": video,
                    "key": self._required("YOUTUBE_API_KEY"),
                },
            )
        except httpx.HTTPError as exc:
            raise AnalyticsError(
                f"YouTube Data API request failed ({type(exc).__name__})"
            ) from None
        if response.status_code != 200:
            raise AnalyticsError(
                f"YouTube Data API statistics lookup failed (HTTP {response.status_code})"
            )
        items = response.json().get("items", [])
        if not items:
            return None
        stats = items[0].get("statistics", {})
        names = {"views": "viewCount", "likes": "likeCount", "comments": "commentCount"}
        found = {key: int(stats[name]) for key, name in names.items() if name in stats}
        return found if "views" in found else None

    def query(
        self,
        start: dt.date,
        end: dt.date,
        metrics: str,
        *,
        dimensions: str = "",
        filters: str = "",
    ) -> list[dict[str, Any]]:
        self.verify_channel()  # no query can reach another channel's numbers (T56)
        params = self._params(start, end, metrics)
        if dimensions:
            params["dimensions"] = dimensions
        if filters:
            params["filters"] = filters
        try:
            response = self.client.get(
                f"{ANALYTICS_API}/reports",
                params=params,
                headers={"Authorization": f"Bearer {self._access_token()}"},
            )
        except httpx.HTTPError as exc:
            raise AnalyticsError(
                f"YouTube Analytics request failed ({type(exc).__name__})"
            ) from None
        if response.status_code != 200:
            raise AnalyticsError(f"YouTube Analytics request failed (HTTP {response.status_code})")
        body = response.json()
        headers = [column["name"] for column in body.get("columnHeaders", [])]
        return [dict(zip(headers, row, strict=False)) for row in body.get("rows", [])]

    def recent_uploads(self, start: dt.date, end: dt.date) -> list[dict[str, str]]:
        key = self._required("YOUTUBE_API_KEY")
        try:
            channel_response = self.client.get(
                f"{DATA_API}/channels",
                params={"part": "contentDetails", "id": CHANNEL_ID, "key": key},
            )
            if channel_response.status_code != 200:
                raise AnalyticsError(
                    f"YouTube Data API channel lookup failed (HTTP {channel_response.status_code})"
                )
            channels = channel_response.json().get("items", [])
            if not channels:
                raise AnalyticsError(f"YouTube channel {HANDLE} was not found")
            uploads = channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]
            videos_response = self.client.get(
                f"{DATA_API}/playlistItems",
                params={
                    "part": "snippet,contentDetails",
                    "playlistId": uploads,
                    "maxResults": 50,
                    "key": key,
                },
            )
        except httpx.HTTPError as exc:
            raise AnalyticsError(
                f"YouTube Data API request failed ({type(exc).__name__})"
            ) from None
        if videos_response.status_code == 404:
            # A channel with no videos yet has no uploads playlist: nothing was uploaded.
            return []
        if videos_response.status_code != 200:
            raise AnalyticsError(
                f"YouTube Data API uploads lookup failed (HTTP {videos_response.status_code})"
            )
        found = []
        for item in videos_response.json().get("items", []):
            snippet = item.get("snippet", {})
            published = snippet.get("publishedAt", "")
            try:
                day = (
                    dt.datetime.fromisoformat(published.replace("Z", "+00:00"))
                    .astimezone(REPORT_ZONE)
                    .date()
                )
            except ValueError:
                continue
            video_id = item.get("contentDetails", {}).get("videoId")
            if video_id and start <= day <= end:
                found.append(
                    {
                        "id": video_id,
                        "title": snippet.get("title") or video_id,
                        "date": day.isoformat(),
                        "published_at": published,
                    }
                )
        return found


@dataclass(frozen=True)
class DailyReport:
    day: dt.date
    episodes: list[dict[str, Any]]
    week: list[dict[str, Any]]
    shorts_engaged_90d: int | None
    subscribers_gained: int | None
    # The last day YouTube Analytics has answered for (it lags two to three days, T60).
    channel_day: dict[str, Any] | None = None
    # The week's story and the day's moment (T67): "тиждень: <питання>, момент n з 6".
    story: str | None = None


def build_report(api: YouTubeAnalytics, now: dt.datetime | None = None) -> DailyReport:
    """Build yesterday, weekly leaders, and 90-day Shorts progress for the Berlin calendar day.

    YouTube interprets the requested Analytics dates as Pacific calendar days; the report names
    that boundary so the date is not mistaken for a precise Berlin-time interval.
    Analytics lags two to three days (T60): a video it has no row for yet is reported by its
    public counters, and the channel by the last day Analytics has, with that date.
    """
    api.verify_channel()
    current = now or dt.datetime.now(PACIFIC)
    day = current.astimezone(REPORT_ZONE).date() - dt.timedelta(days=1)
    week_start = day - dt.timedelta(days=6)
    goal_start = day - dt.timedelta(days=89)
    recent = api.recent_uploads(week_start, day)
    titles = {item["id"]: item["title"] for item in recent}
    ids = list(titles)
    yesterday_ids = [item["id"] for item in recent if item["date"] == day.isoformat()]
    metrics = "views,engagedViews,averageViewPercentage,subscribersGained"
    yesterday_rows = (
        api.query(
            day, day, metrics, dimensions="video", filters=f"video=={','.join(yesterday_ids)}"
        )
        if yesterday_ids
        else []
    )
    week_rows = (
        api.query(week_start, day, metrics, dimensions="video", filters=f"video=={','.join(ids)}")
        if ids
        else []
    )
    progress_rows = api.query(goal_start, day, "engagedViews", dimensions="creatorContentType")
    shorts = next(
        (
            row.get("engagedViews")
            for row in progress_rows
            # YouTube answers "shorts"; the documentation spells it "SHORTS" (T60).
            if str(row.get("creatorContentType", "")).upper() == "SHORTS"
        ),
        None,
    )
    day_rows = api.query(week_start, day, "views,engagedViews,subscribersGained", dimensions="day")
    answered = [row for row in day_rows if row.get("views") is not None]
    channel_day = max(answered, key=lambda row: str(row.get("day", ""))) if answered else None
    yesterday_by_id = {str(row.get("video", "")): row for row in yesterday_rows}
    week_by_id = {str(row.get("video", "")): row for row in week_rows}
    episodes = []
    for vid in yesterday_ids:
        item: dict[str, Any] = {"id": vid, "title": titles[vid], **yesterday_by_id.get(vid, {})}
        if item.get("views") is None:
            public = api.public_statistics(vid)
            if public:
                item["public"] = public
        episodes.append(item)
    week = [
        {"id": vid, "title": titles[vid], **week_by_id.get(vid, {})}
        for vid in ids
        if week_by_id.get(vid, {}).get("engagedViews") is not None
    ]
    subscribers = channel_day.get("subscribersGained") if channel_day else None
    return DailyReport(
        day=day,
        episodes=episodes,
        week=sorted(week, key=lambda item: int(item.get("engagedViews") or 0), reverse=True),
        shorts_engaged_90d=int(shorts) if shorts is not None else None,
        subscribers_gained=int(subscribers) if subscribers is not None else None,
        channel_day=channel_day,
    )


def _number(value: Any) -> str:
    return f"{int(float(value)):,}".replace(",", " ")


def _date(value: Any) -> str:
    return dt.date.fromisoformat(str(value)).strftime("%d.%m")


def format_report(report: DailyReport) -> str:
    """Numbers only: what YouTube did not give yet is left out, never written as unknown (T60)."""
    lines = [f"📊 Плітківці — звіт за {report.day:%d.%m.%Y}"]
    if report.story:
        lines.append(report.story)
    if report.episodes:
        lines.append("\nУчорашні епізоди:")
        for item in report.episodes[:5]:
            lines.append(f"• {item['title']}")
            if item.get("views") is not None:
                parts = [f"{_number(item['views'])} переглядів"]
                if item.get("engagedViews") is not None:
                    parts.append(f"{_number(item['engagedViews'])} зацікавлених")
                if item.get("averageViewPercentage") is not None:
                    parts.append(f"досмотр {float(item['averageViewPercentage']):.1f}%")
                if item.get("subscribersGained") is not None:
                    parts.append(f"+{_number(item['subscribersGained'])} підписників")
                lines.append("  " + ", ".join(parts))
            elif item.get("public"):
                public = item["public"]
                parts = [f"{_number(public['views'])} переглядів"]
                if "likes" in public:
                    parts.append(f"{_number(public['likes'])} лайків")
                if "comments" in public:
                    parts.append(f"{_number(public['comments'])} коментарів")
                lines.append("  " + ", ".join(parts) + " (лічильник на сторінці відео)")
    if report.channel_day:
        row = report.channel_day
        parts = [f"{_number(row['views'])} переглядів"]
        if row.get("engagedViews") is not None:
            parts.append(f"{_number(row['engagedViews'])} зацікавлених")
        if row.get("subscribersGained") is not None:
            parts.append(f"+{_number(row['subscribersGained'])} підписників")
        lines.append(f"\nКанал за {_date(row['day'])}: " + ", ".join(parts) + ".")
        if str(row["day"]) != report.day.isoformat():
            lines.append("(YouTube Analytics віддає день із запізненням 2–3 дні.)")
    if report.shorts_engaged_90d is not None:
        pct = report.shorts_engaged_90d / GOAL * 100
        lines.append(
            f"\nЦіль 20 млн зацікавлених переглядів Shorts за 90 днів: "
            f"{_number(report.shorts_engaged_90d)} ({pct:.3f}%)."
        )
    if report.week:
        best, worst = report.week[0], report.week[-1]
        lines.append("\nТиждень, зацікавлені перегляди:")
        if len(report.week) == 1:
            lines.append(f"Єдине відео: {best['title']} — {_number(best['engagedViews'])}.")
        else:
            lines.append(f"🏆 {best['title']} — {_number(best['engagedViews'])}.")
            lines.append(f"📉 {worst['title']} — {_number(worst['engagedViews'])}.")
            retention = best.get("averageViewPercentage")
            if retention is not None:
                lines.append(f"Досмотр у найкращого: {float(retention):.1f}%.")
    return "\n".join(lines)
