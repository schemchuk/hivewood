import wave
from pathlib import Path

import pytest
import yaml

from hivewood.sfx import LIBRARY, PEAK, RATE, write_sfx

REPO = Path(__file__).resolve().parents[1]


def test_every_listed_sound_has_a_synth_and_back():
    listed = yaml.safe_load((REPO / "sounds/sounds.yaml").read_text("utf-8"))["sounds"]
    assert set(listed) == set(LIBRARY)


@pytest.mark.parametrize("name", sorted(LIBRARY))
def test_each_sound_is_short_and_under_the_voices(name):
    samples = LIBRARY[name]()
    assert 0.05 < len(samples) / RATE <= 2.0
    assert max(abs(s) for s in samples) > 0


def test_write_sfx_is_deterministic_and_rejects_unknown(tmp_path):
    a = write_sfx({"alarm", "pop"}, tmp_path / "a")
    b = write_sfx({"alarm", "pop"}, tmp_path / "b")
    for name in a:
        assert a[name].read_bytes() == b[name].read_bytes()
        with wave.open(str(a[name])) as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2)
            frames = w.readframes(w.getnframes())
        peak = max(
            abs(int.from_bytes(frames[i : i + 2], "little", signed=True))
            for i in range(0, len(frames), 2)
        )
        assert peak <= 32767 * PEAK + 1
    with pytest.raises(KeyError, match="unknown sfx trumpet"):
        write_sfx({"trumpet"}, tmp_path / "c")
