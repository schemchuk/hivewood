import json
import math
import shutil
import struct
import wave
from pathlib import Path

import pytest
import yaml

from hivewood import audio, timing
from hivewood.cli import main
from hivewood.timing import FPS, ClipInfo, TimingError, build_timeline, frames
from hivewood.voices import load_voices, voice_episode

REPO = Path(__file__).resolve().parents[1]
EP = "episodes/000-sample"


def write_wav(path: Path, seconds: float, rate: int = 24000, loud: bool = True) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        amp = 8000 if loud else 0
        tone = (
            int(amp * math.sin(2 * math.pi * 220 * n / rate)) for n in range(int(seconds * rate))
        )
        w.writeframes(b"".join(struct.pack("<h", v) for v in tone))


def wav_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


class FakeEngine:
    """Every line lasts `seconds`, so a test can make an episode short or long."""

    def __init__(self, seconds: float):
        self.seconds = seconds

    def say(self, text, base, root, dst, speed=1.0):
        write_wav(dst, self.seconds)


@pytest.fixture
def root(tmp_path, monkeypatch):
    for sub in ("characters", "scenes", "sounds", EP):
        shutil.copytree(REPO / sub, tmp_path / sub)
    shutil.copy(REPO / "tests/fixtures/growth.yaml", tmp_path / "growth.yaml")
    (tmp_path / "recordings").mkdir()
    write_wav(tmp_path / "recordings/volodymyr.wav", 0.5)
    write_wav(tmp_path / "recordings/wife.wav", 0.5)
    monkeypatch.setattr(audio, "finish", lambda src, dst, fx: shutil.copy(src, dst))
    monkeypatch.setattr(audio, "duration", wav_seconds)
    return tmp_path


def episode(root: Path) -> dict:
    return yaml.safe_load((root / EP / "episode.yaml").read_text("utf-8"))


def voice(root: Path, seconds: float) -> None:
    out = root / "work/000-sample/voices"
    voice_episode(episode(root), load_voices(root), out, root, FakeEngine(seconds), log=lambda m: 0)


def test_frames_round_up_and_ignore_float_noise():
    assert frames(1.0) == 30
    assert frames(1.01) == 31
    assert frames(0.1 * 3) == 9
    assert frames(0) == 0


def test_lines_follow_each_other_with_breath_and_pause():
    ep = {
        "id": "x",
        "title": "t",
        "scene": "fence",
        "lines": [
            {"who": "opanas", "ua": "Раз.", "action": "point"},
            {"who": "stepan", "ua": "Два.", "sfx": "alarm"},
            {"who": "odarka", "ua": "Три.", "pause": 0.4},
        ],
    }
    clips = {
        0: ClipInfo("opanas", "00.wav", "a", 2.0),
        1: ClipInfo("stepan", "01.wav", "b", 1.01),
        2: ClipInfo("odarka", "02.wav", "c", 3.0, stand_in=True),
    }
    tl = build_timeline(ep, clips, "work/x/voices")
    starts = [(line["start"], line["end"]) for line in tl["lines"]]
    gap = frames(timing.GAP)
    assert starts[0] == (0, 60)
    assert starts[1] == (60 + gap, 60 + gap + 31)
    s2 = 60 + gap + 31 + gap + frames(0.4)
    assert starts[2] == (s2, s2 + 90)
    assert tl["duration"] == s2 + 90  # no breath after the last line
    assert tl["lines"][1]["sfx"] == [{"name": "alarm", "start": 60 + gap}]
    assert tl["lines"][0]["audio"] == "work/x/voices/00.wav"
    assert tl["stand_in"] == ["odarka"]


def test_sample_episode_gets_a_timeline(root, capsys):
    voice(root, 3.0)
    made = root / "generated/sfx"  # T75: the alarm ElevenLabs made (no synthesized sounds)
    made.mkdir(parents=True)
    write_wav(made / "alarm.wav", 1.5)
    (made / "alarm.gen.json").write_text("{}")
    assert main(["timing", str(root / EP), "--root", str(root)]) == 0
    tl = json.loads((root / "out/000-sample/timeline.json").read_text("utf-8"))
    assert tl["fps"] == FPS and tl["episode"] == "000-sample" and len(tl["lines"]) == 4
    assert [line["who"] for line in tl["lines"]] == ["opanas", "stepan", "odarka", "hryts"]
    assert all(len(line["mouth"]) == line["end"] - line["start"] for line in tl["lines"])
    assert set(tl["lines"][0]["mouth"]) <= {"1", "2"}  # a steady tone keeps the mouth open
    assert 10 <= tl["seconds"] <= 30
    assert "4 lines" in capsys.readouterr().out
    [alarm] = tl["lines"][3]["sfx"]
    assert alarm == {
        "name": "alarm",
        "start": tl["lines"][3]["start"],
        "audio": "work/000-sample/sfx/alarm.wav",
    }
    assert wav_seconds(root / alarm["audio"]) > 1


def test_a_sound_not_made_is_left_out_of_the_timeline(root):
    voice(root, 3.0)
    assert main(["timing", str(root / EP), "--root", str(root)]) == 0
    tl = json.loads((root / "out/000-sample/timeline.json").read_text("utf-8"))
    assert all(line["sfx"] == [] for line in tl["lines"])  # no old synthesized alarm
    assert not (root / "work/000-sample/sfx").exists()


def test_too_long_episode_fails_with_its_length(root, capsys):
    voice(root, 8.0)  # 4 x 8 s + breaths > 30 s
    assert main(["timing", str(root / EP), "--root", str(root)]) == 1
    err = capsys.readouterr().err
    assert "episode lasts 33.2 s, longer than 30 s" in err
    assert (root / "out/000-sample/timeline.json").exists()  # written to look at


def test_too_short_episode_fails(root, capsys):
    voice(root, 1.0)
    assert main(["timing", str(root / EP), "--root", str(root)]) == 1
    assert "shorter than 10 s" in capsys.readouterr().err


def test_missing_voices_say_what_to_run(root, capsys):
    assert main(["timing", str(root / EP), "--root", str(root)]) == 1
    assert "run `hivewood voices` first" in capsys.readouterr().err


def test_changed_line_needs_new_voices(root, capsys):
    voice(root, 3.0)
    path = root / EP / "episode.yaml"
    path.write_text(path.read_text("utf-8").replace("Золота думка", "Срібна думка"), "utf-8")
    assert main(["timing", str(root / EP), "--root", str(root)]) == 1
    assert "lines[1] stepan: text or voice changed" in capsys.readouterr().err


def test_deleted_clip_is_reported(root):
    voice(root, 3.0)
    next((root / "work/000-sample/voices").glob("02-*.wav")).unlink()
    with pytest.raises(TimingError, match=r"lines\[2\] odarka: .* is missing"):
        timing.run(root / EP, root)


def test_silent_clip_keeps_the_mouth_shut(tmp_path):
    wav = tmp_path / "quiet.wav"
    write_wav(wav, 1.0, loud=False)
    assert timing.mouth_levels(wav, 35) == "0" * 35


def test_length_comes_from_growth(root, capsys):
    voice(root, 8.0)  # 33.2 s: too long for today's 30 s, fine under a 40 s lever
    growth = yaml.safe_load((root / "growth.yaml").read_text("utf-8"))
    growth["length"]["max_s"] = 40
    (root / "growth.yaml").write_text(yaml.safe_dump(growth), "utf-8")
    assert main(["timing", str(root / EP), "--root", str(root)]) == 0
