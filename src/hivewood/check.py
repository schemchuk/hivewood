"""Check step (ADR 002, task T14): the rendered video against the output contract.

Every property is checked on its own and named when it fails, so one broken file reports
all its problems at once. The first frame is saved as `out/<id>/cover.png` (ADR 005.5: the
first frame is the cover) and must be small enough for a YouTube thumbnail and not blank.

Limits: spec F10 (vertical, 62-90 s) and postpilot's publishing contract (`video.mp4` at most
100,000,000 bytes, `cover.png` at most 10,000,000; a cover over 2,097,152 bytes skips the
YouTube thumbnail, so that is the bar here). Needs `ffprobe` and `ffmpeg`.
"""

from __future__ import annotations

import json
import statistics
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from hivewood.growth import TODAY_LENGTH
from hivewood.timing import FPS, OUT_DIR

WIDTH, HEIGHT = 1080, 1920
# The average rate of a good video is off by one frame's share of its length (29.987, T98).
FPS_SLACK = 0.05
SAMPLE_RATE = 48000
MAX_VIDEO_BYTES = 100_000_000
MAX_LONG_VIDEO_BYTES = 500_000_000  # postpilot T40: a `format: long` video
MAX_COVER_BYTES = 2_097_152
# The cover, scaled to 54x96 grey: a near-uniform or near-black frame is not a cover.
MIN_COVER_SPREAD = 12.0  # standard deviation of the grey levels, 0..255
MIN_COVER_LIGHT = 24.0  # mean grey level


class CheckError(Exception):
    pass


@dataclass(frozen=True)
class Result:
    name: str
    ok: bool
    detail: str


def probe(video: Path) -> dict[str, Any]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
        capture_output=True,
        text=True,
    )
    if out.returncode != 0:
        raise CheckError(f"{video}: ffprobe cannot read it: {out.stderr.strip()}")
    return json.loads(out.stdout)


def _stream(info: dict[str, Any], kind: str) -> dict[str, Any] | None:
    return next((s for s in info.get("streams", []) if s.get("codec_type") == kind), None)


def _rate(value: str | None) -> float:
    num, _, den = (value or "0/1").partition("/")
    return float(num) / float(den or 1) if float(den or 1) else 0.0


def check_video(
    info: dict[str, Any],
    size: int,
    length: tuple[float, float] = TODAY_LENGTH,
    max_bytes: int = MAX_VIDEO_BYTES,
) -> list[Result]:
    """The contract checks on ffprobe's output and the file size; pure, for tests.

    `length` is (min, max) seconds from growth.yaml."""
    video = _stream(info, "video") or {}
    audio = _stream(info, "audio") or {}
    fmt = info.get("format", {})
    duration = float(fmt.get("duration") or 0)
    fps = _rate(video.get("avg_frame_rate"))
    low, high = length

    def r(name: str, ok: bool, detail: str) -> Result:
        return Result(name, ok, detail)

    return [
        r("container", "mp4" in fmt.get("format_name", ""), fmt.get("format_name", "?")),
        r("video codec", video.get("codec_name") == "h264", video.get("codec_name", "none")),
        r("pixel format", video.get("pix_fmt") == "yuv420p", video.get("pix_fmt", "none")),
        r(
            "frame size",
            (video.get("width"), video.get("height")) == (WIDTH, HEIGHT),
            f"{video.get('width')}x{video.get('height')}",
        ),
        r("frame rate", abs(fps - FPS) < FPS_SLACK, f"{fps:g} fps"),
        r("audio codec", audio.get("codec_name") == "aac", audio.get("codec_name", "none")),
        r(
            "sample rate",
            int(audio.get("sample_rate") or 0) == SAMPLE_RATE,
            f"{audio.get('sample_rate', 'none')} Hz",
        ),
        r("duration", low <= duration <= high, f"{duration:.2f} s, need {low:g}-{high:g}"),
        r("file size", 0 < size <= max_bytes, f"{size:,} bytes, max {max_bytes:,}"),
    ]


def grey_levels(image: Path) -> list[int]:
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(image), "-vf", "scale=54:96,format=gray"]
        + ["-f", "rawvideo", "-"],
        capture_output=True,
    )
    if out.returncode != 0 or not out.stdout:
        raise CheckError(f"{image}: ffmpeg cannot read it")
    return list(out.stdout)


def check_cover(cover: Path) -> list[Result]:
    size = cover.stat().st_size
    levels = grey_levels(cover)
    spread, light = statistics.pstdev(levels), statistics.fmean(levels)
    return [
        Result("cover size", size <= MAX_COVER_BYTES, f"{size:,} bytes, max {MAX_COVER_BYTES:,}"),
        Result(
            "cover not blank",
            spread >= MIN_COVER_SPREAD and light >= MIN_COVER_LIGHT,
            f"spread {spread:.0f}, light {light:.0f}",
        ),
    ]


def first_frame(video: Path, cover: Path) -> None:
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(video), "-frames:v", "1", str(cover)],
        capture_output=True,
        text=True,
    )
    if out.returncode != 0 or not cover.is_file():
        raise CheckError(f"{video}: cannot take the first frame: {out.stderr.strip()}")


def check(
    video: Path,
    cover: Path,
    length: tuple[float, float] = TODAY_LENGTH,
    max_bytes: int = MAX_VIDEO_BYTES,
) -> list[Result]:
    """Every check for one video; writes its first frame to `cover`."""
    if not video.is_file():
        raise CheckError(f"{video}: not found, run `hivewood render` first")
    results = check_video(probe(video), video.stat().st_size, length, max_bytes)
    first_frame(video, cover)
    return results + check_cover(cover)


def run(episode_path: Path, root: Path) -> list[Result]:
    """`hivewood check`: the episode's `out/<id>/video.mp4`, cover to `out/<id>/cover.png`."""
    import yaml

    from hivewood import growth
    from hivewood.episode import episode_file

    episode = yaml.safe_load(episode_file(episode_path).read_text(encoding="utf-8"))
    out = root / OUT_DIR / episode["id"]
    if not (out / "video.mp4").is_file():
        raise CheckError(f"{out / 'video.mp4'}: not found, run `hivewood render` first")
    try:
        levers = growth.load(root)
    except growth.GrowthError as e:
        raise CheckError("; ".join(e.problems)) from e
    from hivewood import short, sunday

    if sunday.is_long(episode):  # the Sunday episode (T68): 4-6 minutes, a regular video
        return check(out / "video.mp4", out / "cover.png", sunday.LENGTH, MAX_LONG_VIDEO_BYTES)
    length = short.LENGTH if short.is_short(episode) else (levers.min_s, levers.max_s)  # T100
    return check(out / "video.mp4", out / "cover.png", length)
