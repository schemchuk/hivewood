import json
import math
import os
import shutil
import struct
import subprocess
import wave
from pathlib import Path

import pytest

from hivewood import render
from hivewood.render import RenderError, load_timeline, stage
from hivewood.sfx import write_sfx

REPO = Path(__file__).resolve().parents[1]


def write_wav(path: Path, seconds: float, rate: int = 24000) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        tone = (
            int(8000 * math.sin(2 * math.pi * 220 * n / rate)) for n in range(int(seconds * rate))
        )
        w.writeframes(b"".join(struct.pack("<h", v) for v in tone))


def make_root(tmp_path: Path, seconds: float = 0.9) -> tuple[Path, dict]:
    """A repo root with the cast, two voiced lines and their timeline (2 s at 30 fps)."""
    (tmp_path / "characters").mkdir()
    shutil.copy(REPO / "characters" / "cast.yaml", tmp_path / "characters" / "cast.yaml")
    voices = tmp_path / "work" / "t" / "voices"
    voices.mkdir(parents=True)
    write_wav(voices / "00-opanas-a.wav", seconds)
    write_wav(voices / "01-stepan-b.wav", seconds)
    write_sfx({"pop"}, tmp_path / "work" / "t" / "sfx")
    timeline = {
        "format": 1,
        "episode": "t",
        "title": "Тест",
        "scene": "fence",
        "fps": 30,
        "duration": 60,
        "seconds": 2.0,
        "stand_in": [],
        "lines": [
            {
                "index": 0,
                "who": "opanas",
                "text": "Добрий день, куме!",
                "audio": "work/t/voices/00-opanas-a.wav",
                "start": 0,
                "end": 27,
                "action": "point",
                "shot": None,
                "onscreen": None,
                "sfx": [],
                "mouth": "012" * 9,
            },
            {
                "index": 1,
                "who": "stepan",
                "text": "Та добрий.",
                "audio": "work/t/voices/01-stepan-b.wav",
                "start": 33,
                "end": 60,
                "action": "shrug",
                "shot": None,
                "onscreen": None,
                "sfx": [{"name": "pop", "start": 33, "audio": "work/t/sfx/pop.wav"}],
                "mouth": "1" * 27,
            },
        ],
    }
    out = tmp_path / "out" / "t"
    out.mkdir(parents=True)
    (out / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False), "utf-8")
    return tmp_path, timeline


def episode_of(timeline: dict) -> dict:
    return {"id": timeline["episode"], "lines": [{"ua": ln["text"]} for ln in timeline["lines"]]}


def test_stage_copies_clips_and_adds_names(tmp_path):
    root, timeline = make_root(tmp_path)
    (root / "work" / "t" / "render" / "public").mkdir(parents=True)
    (root / "work" / "t" / "render" / "public" / "old.wav").write_bytes(b"stale")
    props_path, public = stage(root, timeline)
    props = json.loads(props_path.read_text("utf-8"))
    assert [ln["audio"] for ln in props["lines"]] == ["00-opanas-a.wav", "01-stepan-b.wav"]
    assert sorted(p.name for p in public.iterdir()) == [
        "00-opanas-a.wav",
        "01-stepan-b.wav",
        "sfx-pop.wav",
    ]
    assert props["lines"][1]["sfx"][0]["audio"] == "sfx-pop.wav"
    assert props["heroes"]["opanas"] == {"name": "кум Опанас"}
    assert props["lines"][0]["text"] == "Добрий день, куме!"


def test_stage_refuses_missing_audio(tmp_path):
    root, timeline = make_root(tmp_path)
    (root / timeline["lines"][1]["audio"]).unlink()
    with pytest.raises(RenderError, match="audio missing"):
        stage(root, timeline)


def test_load_timeline_missing_and_stale(tmp_path):
    root, timeline = make_root(tmp_path)
    assert load_timeline(root, episode_of(timeline))["episode"] == "t"
    changed = episode_of(timeline)
    changed["lines"][1]["ua"] = "Та й вам."
    with pytest.raises(RenderError, match="lines differ"):
        load_timeline(root, changed)
    with pytest.raises(RenderError, match="run `hivewood timing`"):
        load_timeline(root, {"id": "other", "lines": []})


class FakeRemotion:
    def __init__(self, code: int = 0):
        self.code = code
        self.calls: list[list[str]] = []
        self.tmpdirs: list[Path] = []

    def __call__(self, cmd, cwd, env):
        self.calls.append(cmd)
        tmp = Path(env["TMPDIR"])
        assert tmp.is_dir() and tmp.name.startswith("hivewood-")
        (tmp / "remotion-webpack-bundle-x").mkdir()  # what Remotion leaves behind
        self.tmpdirs.append(tmp)
        if self.code == 0:
            Path(cmd[5]).write_bytes(b"mp4")
        return subprocess.CompletedProcess(cmd, self.code)


def fake_animation(root: Path) -> None:
    anim = root / "animation"
    (anim / "node_modules").mkdir(parents=True)
    (anim / "src").mkdir()
    (anim / "src" / "Episode.tsx").write_text("v1")
    (anim / "package-lock.json").write_text("{}")


def test_render_caches_until_an_input_changes(tmp_path, monkeypatch):
    root, timeline = make_root(tmp_path)
    fake_animation(root)
    fake = FakeRemotion()
    monkeypatch.setattr(render.subprocess, "run", fake)

    video, rendered = render.render(timeline, root)
    assert rendered and video == root / "out" / "t" / "video.mp4"
    cmd = fake.calls[0]
    assert cmd[:5] == ["npx", "--no-install", "remotion", "render", "Episode"]
    assert "--codec=h264" in cmd and "--pixel-format=yuv420p" in cmd
    assert "--sample-rate=48000" in cmd

    assert render.render(timeline, root) == (video, False)
    (root / "animation" / "src" / "Episode.tsx").write_text("v2")
    assert render.render(timeline, root)[1] is True
    write_wav(root / timeline["lines"][0]["audio"], 0.5)
    assert render.render(timeline, root)[1] is True
    assert render.render(timeline, root, force=True)[1] is True
    assert len(fake.calls) == 4
    assert not any(t.exists() for t in fake.tmpdirs)  # no bundle left in /tmp (T38)


def test_render_errors(tmp_path, monkeypatch):
    root, timeline = make_root(tmp_path)
    with pytest.raises(RenderError, match="npm ci"):
        render.render(timeline, root)
    fake_animation(root)
    fake = FakeRemotion(code=1)
    monkeypatch.setattr(render.subprocess, "run", fake)
    with pytest.raises(RenderError, match="exit 1"):
        render.render(timeline, root)
    assert not (root / "out" / "t" / "video.mp4.hash").exists()
    assert not fake.tmpdirs[0].exists()  # its temp folder is gone after a failure too (T38)


@pytest.mark.skipif(
    os.environ.get("HIVEWOOD_RENDER") != "1", reason="real Remotion render: HIVEWOOD_RENDER=1"
)
def test_real_render_of_a_two_second_fixture(tmp_path):
    """Runs Remotion for real (CI job `render`, or locally after `npm ci` in animation/)."""
    root, timeline = make_root(tmp_path)
    (root / "animation").symlink_to(REPO / "animation")
    video, rendered = render.render(timeline, root)
    assert rendered and video.stat().st_size > 10_000
    if shutil.which("ffprobe"):
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,pix_fmt"]
            + ["-show_entries", "format=duration", "-of", "json", str(video)],
            capture_output=True,
            text=True,
            check=True,
        )
        info = json.loads(probe.stdout)
        streams = {s["codec_name"]: s for s in info["streams"]}
        assert streams["h264"]["width"] == 1080 and streams["h264"]["height"] == 1920
        assert streams["h264"]["pix_fmt"] == "yuv420p"
        assert "aac" in streams
        assert abs(float(info["format"]["duration"]) - 2.0) < 0.1


def test_private_tmp_is_removed_even_after_an_error():
    from hivewood.scratch import private_tmp

    with pytest.raises(RuntimeError), private_tmp() as env:
        folder = Path(env["TMPDIR"])
        (folder / "bundle").mkdir()
        assert env["TMP"] == env["TEMP"] == str(folder)
        raise RuntimeError
    assert not folder.exists()
