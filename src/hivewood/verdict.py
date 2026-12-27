"""The daily report as conclusions, not counters (T101, his word 2026-12-27).

How each of the last reels behaves next to the ten before it, what was different about it,
and where everything goes. Read from `stats/` (T23), written just before; what YouTube has
not given yet is said to come later, never guessed. A cause is named as likely, not proven.
"""

from __future__ import annotations

import json
from pathlib import Path
from statistics import median
from typing import Any

SHOWN = 3  # reels with a line of their own
RECENT = 5  # the reels the trend is read from
BASE = 10  # the reels before them it is compared with
MIN_BASE = 3
LOW, HIGH = 0.7, 1.3  # a share of the usual under or over which a reel stands out
LONGER = 1.8  # times the usual length
SECONDS = (1, 3, 5, 8, 12)  # where the retention curve is read


def load(root: Path) -> list[dict[str, Any]]:
    """The reels of `stats/`, oldest first; an unreadable file is left out."""
    found = []
    for path in (root / "stats").glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("format") != "long" and data["totals"].get("views") is not None:
                found.append(data)
        except (OSError, ValueError, KeyError, AttributeError):
            continue
    return sorted(found, key=lambda d: str(d.get("published_at", "")))


def views(reel: dict[str, Any]) -> float:
    return float(reel["totals"]["views"])


def stayed(reel: dict[str, Any]) -> float | None:
    """The share of viewers who did not swipe away at once."""
    engaged = reel["totals"].get("engaged_views")
    return engaged / views(reel) if engaged is not None and views(reel) else None


def watching(reel: dict[str, Any], second: float) -> float | None:
    """The share still watching at `second`; None without a curve or in a shorter reel."""
    points = (reel.get("retention") or {}).get("points") or []
    length = reel.get("duration_s") or 0
    if not points or second > length:
        return None
    at = second / length
    return min(points, key=lambda p: abs(p["elapsedVideoTimeRatio"] - at))["audienceWatchRatio"]


def _usual(values: list[float | None]) -> float | None:
    known = [v for v in values if v is not None]
    return median(known) if len(known) >= MIN_BASE else None


def _against(value: float | None, usual: float | None) -> int:
    """-1 clearly under the usual, 1 clearly over, 0 the same or not known."""
    if value is None or not usual:
        return 0
    return -1 if value < LOW * usual else 1 if value > HIGH * usual else 0


def _longer(reel: dict[str, Any], base: list[dict[str, Any]]) -> bool:
    usual = _usual([r.get("duration_s") for r in base])
    return bool(usual and (reel.get("duration_s") or 0) >= LONGER * usual)


def reel_line(reel: dict[str, Any], base: list[dict[str, Any]], title: str) -> str:
    level = _against(views(reel), _usual([views(r) for r in base]))
    said = [
        {-1: "слабше, ніж зазвичай", 0: "як зазвичай", 1: "краще, ніж зазвичай"}[level],
    ]
    if _longer(reel, base):
        said.append("він значно довший за попередні")
    if stayed(reel) is None:
        said.append("де саме йдуть люди, YouTube покаже за 2-3 дні")
    else:
        start = _against(stayed(reel), _usual([stayed(r) for r in base]))
        middle = _against(watching(reel, 8), _usual([watching(r, 8) for r in base]))
        if start < 0:
            said.append("початок не зачепив, багато хто свайпнув одразу")
        elif start > 0:
            said.append("початок зачепив більше людей, ніж зазвичай")
        if middle < 0:
            said.append("після початку люди йшли швидше")
        elif middle > 0:
            said.append("хто лишився, дивився довше")
    return f"• «{title}»: " + "; ".join(said) + "."


def weak_spot(reels: list[dict[str, Any]]) -> str | None:
    """Between which seconds the most viewers leave, over the last reels with a curve."""
    curve = [(s, _usual([watching(r, s) for r in reels])) for s in SECONDS]
    known = [(s, v) for s, v in curve if v is not None]
    drops = [
        ((a - b) / (t - s), s, t) for (s, a), (t, b) in zip(known, known[1:], strict=False) if a > b
    ]
    if not drops:
        return None
    _, start, end = max(drops)
    return f"Слабке місце: найбільше людей іде між {start}-ю і {end}-ю секундою."


def trend(reels: list[dict[str, Any]]) -> str:
    recent, base = reels[-RECENT:], reels[-RECENT - BASE : -RECENT]
    usual = _usual([views(r) for r in base])
    if usual is None:
        return "Тенденція: роликів ще замало, щоб її бачити."
    seen = _against(median(views(r) for r in recent), usual)
    held = _against(_usual([stayed(r) for r in recent]), _usual([stayed(r) for r in base]))
    text = {
        (-1, -1): "вниз: і показують менше, і свайпають частіше. Шукати треба в самих роликах.",
        (-1, 0): "перегляди падають, хоча людей тримаємо не гірше, ніж раніше.",
        (-1, 1): "перегляди падають, хоча людей тримаємо краще, ніж раніше.",
        (0, -1): "перегляди тримаються, але початки чіпляють гірше.",
        (0, 0): "стоїмо на місці: ані вгору, ані вниз.",
        (0, 1): "людей тримаємо краще, але YouTube поки не показує нас ширше.",
        (1, -1): "перегляди ростуть, хоча початки чіпляють гірше.",
        (1, 0): "перегляди ростуть.",
        (1, 1): "вгору: і показують більше, і тримаємо краще. Так і продовжувати.",
    }[seen, held]
    longer = [r for r in recent if _longer(r, base)]
    if seen < 0 and len(longer) >= 2 and _against(median(views(r) for r in longer), usual) < 0:
        text += " Довгі ролики набирають помітно менше: це ймовірна причина, ще не доведена."
    return f"Тенденція: {text}"


def text(root: Path, titles: dict[str, str], story: str | None = None) -> str | None:
    """The whole report, or None when there is no reel to speak of."""
    reels = load(root)
    if not reels:
        return None
    lines = ["📊 Плітківці: як ідуть справи"]
    if story:
        lines.append(story)
    lines.append("")
    for i in range(len(reels) - 1, max(-1, len(reels) - 1 - SHOWN), -1):
        reel = reels[i]
        name = titles.get(str(reel.get("episode_id"))) or str(reel.get("episode_id"))
        lines.append(reel_line(reel, reels[max(0, i - BASE) : i], name))
    lines += ["", trend(reels)]
    if spot := weak_spot(reels[-BASE:]):
        lines.append(spot)
    return "\n".join(lines)


def titles(root: Path) -> dict[str, str]:
    """Episode id -> its title, from the scripts."""
    import yaml

    found = {}
    for path in (root / "episodes").glob("*/episode.yaml"):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            found[path.parent.name] = str(data.get("title") or path.parent.name)
        except (OSError, yaml.YAMLError, AttributeError):
            continue
    return found
