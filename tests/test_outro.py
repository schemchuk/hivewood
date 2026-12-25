"""The call to action after every reel (T93)."""

import subprocess
from pathlib import Path

import pytest

from hivewood import outro

ROOT = Path(__file__).resolve().parents[1]


def seconds(video: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-of", "csv=p=0",
         "-show_entries", "format=duration", str(video)],
        check=True, capture_output=True, text=True,
    )  # fmt: skip
    return float(out.stdout)


def test_the_clip_is_appended_once(tmp_path):
    video = tmp_path / "video.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=1080x1920:r=30:d=1", "-f", "lavfi",
         "-i", "anullsrc=r=48000:cl=stereo", "-t", "1", "-pix_fmt", "yuv420p", str(video)],
        check=True,
    )  # fmt: skip
    assert outro.append(video, ROOT / outro.CLIP)
    assert seconds(video) == pytest.approx(1 + outro.SECONDS, abs=0.2)
    assert not outro.append(video, ROOT / outro.CLIP)
    assert seconds(video) == pytest.approx(1 + outro.SECONDS, abs=0.2)


def test_the_clip_lasts_as_long_as_the_code_says():
    assert seconds(ROOT / outro.CLIP) == pytest.approx(outro.SECONDS, abs=0.1)


def test_a_missing_clip_fails_loudly(tmp_path):
    with pytest.raises(outro.OutroError):
        outro.append(tmp_path / "video.mp4", tmp_path / "none.mp4")
