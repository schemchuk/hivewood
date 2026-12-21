import json
import math
import shutil
import struct
import wave
from pathlib import Path

import pytest
import yaml

from hivewood import audio, guests, voices
from hivewood.cli import main
from hivewood.voices import Base, CastError, Voice, clip_key, load_voices, voice_episode

REPO = Path(__file__).resolve().parents[1]


def write_wav(path: Path, seconds: float = 0.5, rate: int = 24000) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        tone = (
            int(8000 * math.sin(2 * math.pi * 220 * n / rate)) for n in range(int(seconds * rate))
        )
        w.writeframes(b"".join(struct.pack("<h", v) for v in tone))


class FakeEngine:
    def __init__(self):
        self.said: list[tuple[str, str]] = []

    def say(self, text, base, root, dst, speed=1.0):
        self.said.append((text, base.name))
        write_wav(dst)


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A repo copy with the real cast and scenes and a fake recording of Volodymyr."""
    for sub in ("characters", "scenes", "sounds", "episodes/000-sample"):
        shutil.copytree(REPO / sub, tmp_path / sub)
    (tmp_path / "recordings").mkdir()
    write_wav(tmp_path / "recordings/volodymyr.wav")
    # No ffmpeg in unit tests: post-processing copies, duration is fixed.
    monkeypatch.setattr(audio, "finish", lambda src, dst, fx: shutil.copy(src, dst))
    monkeypatch.setattr(audio, "duration", lambda path: 1.25)
    return tmp_path


def sample(root: Path) -> dict:
    return yaml.safe_load((root / "episodes/000-sample/episode.yaml").read_text("utf-8"))


def test_every_hero_has_a_voice(root):
    found = load_voices(root)
    roles = set(
        yaml.safe_load((root / "characters/cast.yaml").read_text("utf-8")).get("roles") or ()
    )
    jar = set(guests.load(root))  # the guests (T81) have voices of their own
    assert set(found) - roles - jar == {"opanas", "stepan", "odarka", "hryts", "chort", "hnidko"}
    assert found["opanas"].base.clone == "recordings/volodymyr.wav"
    assert found["stepan"].base.name == "mix_wolf" and found["stepan"].hoarse == 0.3
    assert found["hryts"].base.name == "mix_bear" and found["hryts"].speed == 0.85
    assert found["odarka"].speed == 1.2
    assert found["chort"].base.presets and not found["chort"].stand_in


def test_missing_wife_recording_uses_the_stand_in(root):
    odarka = load_voices(root)["odarka"]
    assert odarka.stand_in and odarka.base.name == "mix_odarka"
    write_wav(root / "recordings/wife.wav")
    odarka = load_voices(root)["odarka"]
    assert not odarka.stand_in and odarka.base.name == "wife"


def test_missing_recording_without_stand_in_fails(root):
    (root / "recordings/volodymyr.wav").unlink()
    with pytest.raises(CastError, match="recordings/volodymyr.wav is missing"):
        load_voices(root)


def test_bad_cast_fails_clearly(root):
    cast = root / "characters/cast.yaml"
    data = yaml.safe_load(cast.read_text("utf-8"))
    data["heroes"]["chort"]["voice"]["fx"]["growl"] = 1
    cast.write_text(yaml.safe_dump(data, allow_unicode=True), "utf-8")
    with pytest.raises(CastError, match="unknown fx growl"):
        load_voices(root)


def test_sample_episode_is_voiced_then_cached(root):
    engine, found, out = FakeEngine(), load_voices(root), root / "work/000-sample/voices"
    clips = voice_episode(sample(root), found, out, root, engine, log=lambda _: None)
    assert [c.who for c in clips] == ["opanas", "stepan", "odarka", "hryts"]
    assert len(engine.said) == 4 and not any(c.cached for c in clips)
    assert all((out / c.file).is_file() for c in clips)
    index = json.loads((out / "voices.json").read_text("utf-8"))
    assert index[2]["who"] == "odarka" and index[2]["stand_in"] is True

    again = voice_episode(sample(root), found, out, root, engine, log=lambda _: None)
    assert len(engine.said) == 4  # a second run synthesises nothing
    assert all(c.cached for c in again)


def test_one_changed_line_revoices_one_line_and_drops_the_old_clip(root):
    engine, found, out = FakeEngine(), load_voices(root), root / "work/000-sample/voices"
    first = voice_episode(sample(root), found, out, root, engine, log=lambda _: None)
    episode = sample(root)
    episode["lines"][1]["ua"] = "Ні, куме, будильник мій."
    second = voice_episode(episode, found, out, root, engine, log=lambda _: None)
    assert engine.said[-1] == ("Ні, куме, будильник мій.", "mix_wolf")
    assert len(engine.said) == 5
    assert not (out / first[1].file).exists()
    assert len(list(out.glob("*.wav"))) == 4 and second[1].file != first[1].file


def test_key_follows_text_fx_and_recording(root):
    base = Base("volodymyr", clone="recordings/volodymyr.wav")
    plain = Voice("opanas", base)
    key = clip_key("Добрий день", plain, root)
    assert key == clip_key("Добрий день", plain, root)
    assert key != clip_key("Добрий вечір", plain, root)
    assert key != clip_key("Добрий день", Voice("stepan", base, pitch=-2), root)
    assert key != clip_key("Добрий день", Voice("opanas", base, speed=1.1), root)
    write_wav(root / "recordings/volodymyr.wav", seconds=0.7)  # a new recording
    assert key != clip_key("Добрий день", plain, root)


def test_fx_filters():
    assert audio.fx_filters() == []
    assert audio.fx_filters(pitch=-12) == ["rubberband=pitch=0.5000:tempo=1.0000"]
    assert audio.fx_filters(tempo=0.85)[0].endswith("tempo=0.8500")
    assert audio.fx_filters(hoarse=0.4)[0].startswith("aexciter=")


def test_cli_voices(root, monkeypatch, capsys):
    monkeypatch.setattr(voices, "Holos", FakeEngine)
    assert main(["voices", str(root / "episodes/000-sample"), "--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "4 lines, 4 synthesised, 0 from cache" in out
    assert "stand-in voices, not for publishing: odarka" in out
    assert main(["voices", str(root / "episodes/000-sample"), "--root", str(root)]) == 0
    assert "0 synthesised, 4 from cache" in capsys.readouterr().out


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_finish_writes_48k_mono(tmp_path):
    src, dst = tmp_path / "raw.wav", tmp_path / "out.wav"
    write_wav(src, seconds=1.0)
    audio.finish(src, dst, audio.fx_filters(pitch=-2, tempo=0.9, hoarse=0.4))
    with wave.open(str(dst)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (48000, 1, 2)


def test_the_bot_voices_in_a_child_and_hears_its_errors(tmp_path):
    """T74: `run_apart` voices in a spawned child (torch never enters the bot) and a
    CastError there reaches the bot as a CastError."""
    with pytest.raises(CastError, match="episode is not valid"):
        voices.run_apart(tmp_path / "missing" / "episode.yaml", REPO)
