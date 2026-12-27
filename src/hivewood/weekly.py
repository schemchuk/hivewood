"""Weekly, evidence-linked show recommendations (T20, spec F18)."""

from __future__ import annotations

import datetime as dt
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

from hivewood import short
from hivewood.episode import NARRATOR
from hivewood.stats import DailyReport, YouTubeAnalytics, build_report

MIN_SAMPLE = 2


def build_note(api: YouTubeAnalytics, root: Path, now: dt.datetime) -> str:
    """Summarize seven days of market and channel data without inventing causal claims."""
    report = build_report(api, now)
    end = report.day
    start = end - dt.timedelta(days=6)
    snapshots = _snapshots(root, start, end)
    episodes = _episodes(root, start, end)
    matched = _match_channel_videos(report, episodes, root)

    lines = [
        f"🗓 Щотижнева нотатка Плітківців — {start:%d.%m}–{end:%d.%m}",
        "Пропозиції — для тесту; кореляція не доводить причину результату.",
    ]
    facts: dict[str, str] = {}
    market_items = _latest_market_items(snapshots)
    if snapshots:
        facts["M0"] = (
            f"Ринковий зріз: {len(snapshots)} сканів за {start:%d.%m}–{end:%d.%m}; "
            f"{len(market_items)} відео в збережених вибірках."
        )
        query_stats = _query_stats(snapshots)
        if query_stats:
            query, count, average = query_stats[0]
            facts["M1"] = (
                f"Найвищий середній views/day серед пошукових тем: «{query}» — "
                f"{average:,.0f} на скан, {count} скан(и)."
            )
        length_stats = _length_stats(market_items)
        valid_market_lengths = [row for row in length_stats if row[0] in {"10–20", "21–30"}]
        if valid_market_lengths:
            label, count, average = valid_market_lengths[0]
            facts["M2"] = (
                f"Найвищий середній views/day серед довжин у межах нашого формату: "
                f"{label} с — {average:,.0f}, {count} відео."
            )
    else:
        facts["M0"] = "Ринкових сканів за цей період: 0."

    views = report.week
    total_engaged = sum(int(float(v.get("engagedViews") or 0)) for v in views)
    facts["Y0"] = (
        f"Власних відео з метриками YouTube Analytics за тиждень: {len(views)}; "
        f"разом engaged views: {total_engaged:,}."
    )
    facts["Y5"] = f"Відео зіставлені з локальними сценаріями: {len(matched)}."
    if views:
        averages = [
            float(v["averageViewPercentage"])
            for v in views
            if v.get("averageViewPercentage") is not None
        ]
        if averages:
            facts["Y1"] = f"Середній відсоток перегляду по відео: {statistics.mean(averages):.1f}%."

    hero_groups: dict[str, list[int]] = defaultdict(list)
    topic_groups: dict[str, list[int]] = defaultdict(list)
    duration_groups: dict[str, list[float]] = defaultdict(list)
    for row in matched:
        engaged = int(float(row.get("engagedViews") or 0))
        for hero in row.get("heroes", []):
            hero_groups[hero].append(engaged)
        if row.get("topic"):
            topic_groups[row["topic"]].append(engaged)
        seconds = row.get("seconds")
        retention = row.get("averageViewPercentage")
        if seconds and retention is not None:
            duration_groups[_duration_band(float(seconds))].append(float(retention))

    if snapshots and "M1" in facts:
        query, _, _ = _query_stats(snapshots)[0]
        lines.append(f"• Тема: протестувати одну ідею зі спорідненої теми «{query}» [M1].")
    valid_lengths = [row for row in _length_stats(market_items) if row[0] in {"10–20", "21–30"}]
    own_lengths = [
        (band, len(values), statistics.mean(values))
        for band, values in duration_groups.items()
        if len(values) >= MIN_SAMPLE and band in {"10–20", "20–30"}
    ]
    if len(own_lengths) > 0:
        band, count, average = max(own_lengths, key=lambda row: row[2])
        facts["Y2"] = f"Власна retention у довжині {band} с: {average:.1f}%, {count} відео."
        lines.append(f"• Довжина: протестувати {band} с [Y2].")
    elif valid_lengths and valid_lengths[0][1] >= MIN_SAMPLE:
        band, count, average = valid_lengths[0]
        lines.append(
            f"• Довжина: протестувати {band} с; це ринковий сигнал, "
            "не доказ для нашого каналу [M2]."
        )
    else:
        lines.append("• Довжина: залишити межі 10–30 с; вибірки для зміни поки замалі [M0; Y0].")

    eligible_heroes = [
        (hero, len(values), statistics.mean(values))
        for hero, values in hero_groups.items()
        if len(values) >= MIN_SAMPLE
    ]
    if eligible_heroes:
        hero, count, average = max(eligible_heroes, key=lambda row: row[2])
        facts["Y3"] = (
            f"Найвищий середній engaged views серед героїв: {hero}, {average:,.0f}, {count} відео."
        )
        lines.append(f"• Герої: дати {hero} трохи більше сцен у наступному тесті [Y3].")
    else:
        lines.append(
            f"• Герої: зберегти поточний баланс — лише {len(matched)} відео "
            "можна зіставити зі сценаріями [Y5]."
        )

    own_topics = [
        (topic, len(values), statistics.mean(values))
        for topic, values in topic_groups.items()
        if len(values) >= MIN_SAMPLE
    ]
    if own_topics:
        topic, count, average = max(own_topics, key=lambda row: row[2])
        facts["Y4"] = (
            f"Найвищий середній engaged views за темою «{topic}»: {average:,.0f}, {count} відео."
        )
        lines.append(f"• Тему каналу «{topic}» варто повторно перевірити [Y4].")
    elif "M1" not in facts:
        lines.append(
            f"• Теми каналу: поки лише {len(matched)} зіставлених відео; "
            "порівняння передчасне [Y5]."
        )

    model_candidate = _model_candidate(matched)
    if model_candidate:
        item, high_count, high_avg, low_count, low_avg = model_candidate
        facts["V1"] = (
            f"{item}: review mark 2 — {high_avg:,.0f} engaged views у {high_count} відео; "
            f"mark 0–1 — {low_avg:,.0f} у {low_count} відео."
        )
        lines.append(
            f"• Virality model: перевірити вагу {item}, якщо різниця повториться; "
            "зміну вносити окремим PR [V1]."
        )
    else:
        lines.append(
            f"• Virality model: поки не міняти ваги; {len(matched)} зіставлених "
            "епізодів недостатньо для порівняння [Y5]. Зміну вносити окремим PR."
        )
    lines.append("\nЧисла, на які спираються пропозиції:")
    lines.extend(f"[{key}] {value}" for key, value in facts.items())
    if not snapshots and not views:
        lines.append(
            "\nДаних немає: рекомендації умовні; дочекаймося ринкових сканів і публікацій."
        )
    return "\n".join(lines)


def _snapshots(root: Path, start: dt.date, end: dt.date) -> list[dict[str, Any]]:
    found = []
    for path in sorted((root / "research").glob("????-??-??.yaml")):
        try:
            snap = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            day = dt.date.fromisoformat(str(snap.get("date", path.stem)))
        except (OSError, ValueError, yaml.YAMLError):
            continue
        if start <= day <= end and isinstance(snap.get("items"), list):
            found.append(snap)
    return found


def _query_stats(snapshots: list[dict[str, Any]]) -> list[tuple[str, int, float]]:
    values: dict[str, list[float]] = defaultdict(list)
    for snap in snapshots:
        for item in snap.get("queries", []):
            if item.get("query") and item.get("views_per_day") is not None:
                values[str(item["query"])].append(float(item["views_per_day"]))
    return sorted(
        ((query, len(samples), statistics.mean(samples)) for query, samples in values.items()),
        key=lambda row: row[2],
        reverse=True,
    )


def _latest_market_items(snapshots: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Use each external video once, with its latest observation in the week."""
    latest: dict[str, dict[str, Any]] = {}
    anonymous = []
    for snap in snapshots:
        for item in snap.get("items", []):
            if not isinstance(item, dict):
                continue
            video_id = str(item.get("id", ""))
            if video_id:
                latest[video_id] = item
            else:
                anonymous.append(item)
    return [*latest.values(), *anonymous]


def _length_band(seconds: float) -> str:
    if seconds <= 10:
        return "0–10"
    if seconds <= 20:
        return "10–20"
    if seconds <= 30:
        return "21–30"
    return "31+"


def _duration_band(seconds: float) -> str:
    return "10–20" if seconds < 20 else "20–30" if seconds <= 30 else "31+"


def _length_stats(items: list[dict[str, Any]]) -> list[tuple[str, int, float]]:
    values: dict[str, list[float]] = defaultdict(list)
    for item in items:
        try:
            seconds = float(item["length_s"])
            views = float(item["views_per_day"])
        except (KeyError, TypeError, ValueError):
            continue
        values[_length_band(seconds)].append(views)
    return sorted(
        ((band, len(samples), statistics.mean(samples)) for band, samples in values.items()),
        key=lambda row: row[2],
        reverse=True,
    )


def _episodes(root: Path, start: dt.date, end: dt.date) -> dict[str, dict[str, Any]]:
    candidates: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for path in sorted((root / "episodes").glob("*/episode.yaml")):
        try:
            episode = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            day = episode.get("date")
            if isinstance(day, str):
                day = dt.date.fromisoformat(day)
        except (OSError, ValueError, yaml.YAMLError):
            continue
        if isinstance(day, dt.date) and start <= day <= end and episode.get("title"):
            key = str(episode["title"]).strip().casefold()
            candidates[key].append(episode | {"_path": path})
    return {key: rows[0] for key, rows in candidates.items() if len(rows) == 1}


def _match_channel_videos(
    report: DailyReport, episodes: dict[str, dict[str, Any]], root: Path
) -> list[dict[str, Any]]:
    matched = []
    for row in report.week:
        episode = episodes.get(str(row.get("title", "")).strip().casefold())
        if not episode:
            continue
        told = short.on_youtube(episode)  # T100: the numbers are the short version's
        details: dict[str, Any] = row | {
            "heroes": sorted({str(line.get("who")) for line in told.get("lines", [])} - {NARRATOR}),
            "topic": _source_query(root, episode),
            "marks": _review_marks(episode),
        }
        path: Path = episode["_path"]
        name = path.parent.name
        built = short.version_id(name) if short.is_short(told) else name
        timeline = root / "out" / built / "timeline.json"
        try:
            seconds = yaml.safe_load(timeline.read_text(encoding="utf-8")).get("seconds")
            if seconds:
                details["seconds"] = float(seconds)
        except (OSError, AttributeError, TypeError, ValueError, yaml.YAMLError):
            pass
        matched.append(details)
    return matched


def _review_marks(episode: dict[str, Any]) -> dict[str, int]:
    path: Path = episode["_path"]
    try:
        review = yaml.safe_load((path.parent / "review.yaml").read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    return {
        str(item["id"]): int(item["mark"])
        for item in review.get("items", [])
        if isinstance(item, dict)
        and str(item.get("id", "")).startswith("V")
        and item.get("mark") in {0, 1, 2}
    }


def _model_candidate(rows: list[dict[str, Any]]) -> tuple[str, int, float, int, float] | None:
    candidates = []
    for item in (f"V{number}" for number in range(1, 8)):
        high, low = [], []
        for row in rows:
            marks = row.get("marks", {})
            if item not in marks:
                continue
            engaged = float(row.get("engagedViews") or 0)
            (high if marks[item] == 2 else low).append(engaged)
        if len(high) >= MIN_SAMPLE and len(low) >= MIN_SAMPLE:
            high_avg, low_avg = statistics.mean(high), statistics.mean(low)
            candidates.append((item, len(high), high_avg, len(low), low_avg))
    return max(candidates, key=lambda row: abs(row[2] - row[4]), default=None)


def _source_query(root: Path, episode: dict[str, Any]) -> str | None:
    source = str(episode.get("source", ""))
    path_text, marker, item_id = source.partition("#")
    if not marker or not path_text.startswith("research/"):
        return None
    try:
        path = (root / path_text).resolve()
        path.relative_to(root.resolve())
        snap = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError, yaml.YAMLError):
        return None
    item = next((row for row in snap.get("items", []) if str(row.get("id")) == item_id), None)
    return str(item["query"]) if item and item.get("query") else None
