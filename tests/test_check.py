import shutil
import subprocess
from pathlib import Path

import pytest

from hivewood.check import CheckError, check, check_cover, check_video
from hivewood.cli import main

FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")
needs_ffmpeg = pytest.mark.skipif(not FFMPEG, reason="needs ffmpeg and ffprobe")


def good_info() -> dict:
    return {
        "format": {"format_name": "mov,mp4,m4a,3gp,3g2,mj2", "duration": "70.4"},
        "streams": [
            {
                "codec_type": "video",
                "codec_name": "h264",
                "pix_fmt": "yuv420p",
                "width": 1080,
                "height": 1920,
                "avg_frame_rate": "30/1",
            },
            {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000"},
        ],
    }


def failed(results) -> list[str]:
    return [r.name for r in results if not r.ok]


def test_a_good_file_passes():
    assert failed(check_video(good_info(), 1_400_000)) == []


@pytest.mark.parametrize(
    "name, breaks",
    [
        ("container", lambda i: i["format"].update(format_name="matroska,webm")),
        ("video codec", lambda i: i["streams"][0].update(codec_name="hevc")),
        ("pixel format", lambda i: i["streams"][0].update(pix_fmt="yuv444p")),
        ("frame size", lambda i: i["streams"][0].update(width=1920, height=1080)),
        ("frame rate", lambda i: i["streams"][0].update(avg_frame_rate="25/1")),
        ("frame rate", lambda i: i["streams"][0].update(avg_frame_rate="299/10")),
        ("audio codec", lambda i: i["streams"][1].update(codec_name="mp3")),
        ("sample rate", lambda i: i["streams"][1].update(sample_rate="44100")),
        # TikTok pays only for videos over a minute; 62 s is the margin (F10, 2026-12-25)
        ("duration", lambda i: i["format"].update(duration="61")),
        ("duration", lambda i: i["format"].update(duration="9.5")),
        ("duration", lambda i: i["format"].update(duration="91")),
    ],
)
def test_each_broken_property_fails_by_name(name, breaks):
    info = good_info()
    breaks(info)
    assert failed(check_video(info, 1_400_000)) == [name]


def test_too_big_and_silent_files_fail():
    assert failed(check_video(good_info(), 100_000_001)) == ["file size"]
    info = good_info()
    info["streams"].pop()
    assert failed(check_video(info, 1)) == ["audio codec", "sample rate"]


def make(path: Path, video: str, *args: str) -> Path:
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", video, *args, str(path)], check=True
    )
    return path


@needs_ffmpeg
def test_blank_cover_fails_and_a_picture_passes(tmp_path):
    black = make(tmp_path / "black.png", "color=black:s=1080x1920", "-frames:v", "1")
    assert failed(check_cover(black)) == ["cover not blank"]
    grey = make(tmp_path / "grey.png", "color=gray:s=1080x1920", "-frames:v", "1")
    assert failed(check_cover(grey)) == ["cover not blank"]
    bars = make(tmp_path / "bars.png", "testsrc2=s=1080x1920", "-frames:v", "1")
    assert failed(check_cover(bars)) == []


@needs_ffmpeg
def test_a_wrong_real_file_reports_every_problem(tmp_path):
    video = make(
        tmp_path / "v.mp4",
        "testsrc2=s=320x240:r=25:d=2",
        "-f", "lavfi", "-i", "sine=f=440:r=44100:d=2",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv444p",
        "-c:a", "aac", "-shortest",
    )  # fmt: skip
    results = check(video, tmp_path / "cover.png")
    assert failed(results) == [
        "pixel format",
        "frame size",
        "frame rate",
        "sample rate",
        "duration",
    ]
    assert (tmp_path / "cover.png").is_file()


def test_missing_and_unreadable_videos(tmp_path):
    with pytest.raises(CheckError, match="run `hivewood render`"):
        check(tmp_path / "none.mp4", tmp_path / "cover.png")
    if FFMPEG:
        junk = tmp_path / "junk.mp4"
        junk.write_text("not a video")
        with pytest.raises(CheckError, match="ffprobe cannot read"):
            check(junk, tmp_path / "cover.png")


def test_cli_without_a_video_says_what_to_run(tmp_path, capsys):
    ep = tmp_path / "episodes" / "001-x"
    ep.mkdir(parents=True)
    (ep / "episode.yaml").write_text("id: 001-x\n", "utf-8")
    assert main(["check", str(ep), "--root", str(tmp_path)]) == 1
    assert "hivewood render" in capsys.readouterr().err
