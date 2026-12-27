"""T103: the music is made melodies played in turn; a reel makes no call for it."""

import hashlib
import json
import shutil

import pytest
import yaml

from hivewood import audio, growth, melodies
from test_assets import make_root
from test_eleven import Quota, sidecar, tone

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A repo copy with two short melodies."""
    root = make_root(tmp_path, monkeypatch)
    for name in ("playful-1", "playful-2"):
        melody(root, name)
    return root


def melody(root, name, seconds=30.0):
    wav = root / melodies.BANK / f"{name}.wav"
    tone(wav, seconds)
    sidecar(wav, "music", 0.0)


def reel(root, episode_id, **more):
    """A reel's bed put together; the ids of its melodies."""
    folder = root / "out" / episode_id
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "assets.yaml").write_text("contract: assets/v1.3\n", "utf-8")
    engine = Quota(left=9000)
    plan = folder / "shotplan.json"
    assert melodies.add(engine, root, plan, folder / "assets.yaml", {"id": episode_id, **more})
    assert engine.calls == []  # no call, no credits
    return melodies.heard(folder)


def test_reels_play_the_melodies_in_turn(root):
    days = [f"{n:03d}-202701{n:02d}" for n in range(1, 4)]
    assert [reel(root, day) for day in days] == [["playful-1"], ["playful-2"], ["playful-1"]]
    assert reel(root, days[1]) == ["playful-2"]  # built again: the same one
    melody(root, "playful-3")
    assert reel(root, "004-20270104") == ["playful-3"]  # a new one is heard first
    assert reel(root, "005-20270105") == ["playful-2"]  # then the one not heard the longest


def test_a_bed_is_longer_than_the_longest_reel_and_costs_nothing(root):
    folder = root / "out" / "001-20270101"
    reel(root, folder.name)
    wav = folder / "generated/music/bed.wav"
    longest = growth.load(root).max_s
    assert audio.duration(wav) == pytest.approx(longest + melodies.SPARE_S, abs=0.1)
    side = json.loads(melodies.side_of(wav).read_text("utf-8"))
    assert (side["credits"], side["credits_measured"], side["id"]) == (0.0, False, "bed")
    assert side["sha256"] == hashlib.sha256(wav.read_bytes()).hexdigest()
    assets = yaml.safe_load((folder / "assets.yaml").read_text("utf-8"))
    assert assets["contract"] == "assets/v1.4"
    assert assets["music"][0]["audio"] == "generated/music/bed.wav"
    assert (assets["music"][0]["gain_db"], assets["music"][0]["duck_db"]) == (-6.0, -4.0)


def test_sunday_plays_the_melodies_of_its_week(root):
    melody(root, "playful-3")
    reel(root, "001-20270101")
    reel(root, "002-20270102")
    short = root / "out" / "002-20270102-short"  # Sunday tells the short versions (T100)
    shutil.copytree(root / "out" / "002-20270102", short)
    told = [{"kind": "opening"}, {"reel": short.name}, {"reel": "001-20270101"}]
    assert reel(root, "007-20270103", format="long", parts=told) == ["playful-2", "playful-1"]
    bed = root / "out/007-20270103/generated/music/bed.wav"
    assert audio.duration(bed) == pytest.approx(370, abs=0.1)
    assert reel(root, "008-20270104") == ["playful-3"]  # Sunday takes no turn
    # reels from before T103 name no melody: all there are
    old = [{"reel": "000-20261201"}]
    assert len(reel(root, "014-20270110", format="long", parts=old)) == 3


def test_the_first_melody_of_a_new_machine_is_made_and_kept(root):
    shutil.rmtree(root / melodies.BANK)
    (root / ".env").write_text("ELEVENLABS_API_KEY=fixture\n")
    folder = root / "out" / "001-20270101"
    folder.mkdir(parents=True)
    (folder / "assets.yaml").write_text("contract: assets/v1.3\n", "utf-8")
    paths = (folder / "shotplan.json", folder / "assets.yaml")
    engine = Quota(left=9000)
    assert melodies.add(engine, root, *paths, {"id": folder.name})
    assert [c[0] for c in engine.calls] == ["music"] and engine.env_seen
    assert not (folder / ".env").exists()
    kept = json.loads((root / melodies.BANK / "playful-1.gen.json").read_text("utf-8"))
    made = json.loads((folder / melodies.BANK / "playful-1.gen.json").read_text("utf-8"))
    assert (kept["credits"], made["credits"]) == (0.0, 900.0)  # counted once
    assert reel(root, "002-20270102") == ["playful-1"]


def test_a_broken_melody_never_stops_the_reel(root, caplog):
    for wav in (root / melodies.BANK).glob("*.wav"):
        wav.write_bytes(b"not a sound")
    folder = root / "out" / "001-20270101"
    folder.mkdir(parents=True)
    (folder / "assets.yaml").write_text("contract: assets/v1.3\n", "utf-8")
    paths = (folder / "shotplan.json", folder / "assets.yaml")
    assert melodies.add(Quota(left=0), root, *paths, {"id": folder.name}) is False
    assert "no music" in caplog.text
    assert "music" not in yaml.safe_load((folder / "assets.yaml").read_text("utf-8"))
