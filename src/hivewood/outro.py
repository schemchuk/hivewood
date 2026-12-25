"""The call to action at the end of every reel (his word 2026-12-25).

`assets/outro.mp4` is one ready clip: Бзинька asks for a like and a subscription. The build
appends it to the finished video, whichever renderer made it. `tools/make_outro.py` makes it.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

CLIP = Path("assets/outro.mp4")
SECONDS = 4.0  # the clip's length; the script's room under the 90 s limit is that much less
TAG = "hivewood-outro"  # marks a video that already carries the clip


class OutroError(Exception):
    """The clip could not be appended."""


def _ffmpeg(*args: str) -> str:
    run = subprocess.run(args, capture_output=True, text=True, check=False)
    if run.returncode != 0:
        raise OutroError(f"{args[0]} failed: {run.stderr.strip()[-300:]}")
    return run.stdout


def tagged(video: Path) -> bool:
    out = _ffmpeg(
        "ffprobe", "-v", "error", "-of", "json", "-show_entries", "format_tags", str(video)
    )
    tags = json.loads(out).get("format", {}).get("tags") or {}
    return tags.get("comment") == TAG


def append(video: Path, clip: Path) -> bool:
    """Put `clip` after `video` in place; False when it is there already."""
    if not clip.is_file():
        raise OutroError(f"{clip} is missing")
    if tagged(video):
        return False
    tmp = video.with_name(f"{video.stem}.outro.mp4")
    # Both parts are brought to one shape first, concat refuses any difference.
    shape = "scale=1080:1920,setsar=1,fps=30,format=yuv420p"
    sound = "aformat=sample_rates=48000:channel_layouts=stereo"
    graph = (
        f"[0:v]{shape}[v0];[0:a]{sound}[a0];[1:v]{shape}[v1];[1:a]{sound}[a1];"
        "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
    )
    try:
        _ffmpeg(
            "ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(clip),
            "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "192k",
            "-metadata", f"comment={TAG}", "-movflags", "+faststart", str(tmp),
        )  # fmt: skip
        tmp.replace(video)
    finally:
        tmp.unlink(missing_ok=True)
    return True
