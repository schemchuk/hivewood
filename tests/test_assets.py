"""T35: a reel's assets.yaml for assembly, valid against assembly's assets/v1 schema."""

import json
import shutil
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from hivewood import assets, audio, style
from hivewood.assets import AssetsError, sound_id
from hivewood.cli import main
from hivewood.voices import load_voices, voice_episode
from test_timing import FakeEngine, wav_seconds, write_wav

REPO = Path(__file__).resolve().parents[1]
EP = "episodes/000-sample"
SCHEMA = json.loads((REPO / "tests/fixtures/assembly/assets.v1.json").read_text("utf-8"))
OURS = ["alarm", "bell", "thud", "splash", "boing", "whistle", "creak", "crash", "pop"]


@pytest.fixture
def root(tmp_path, monkeypatch):
    return make_root(tmp_path, monkeypatch)


def make_root(tmp_path, monkeypatch):
    """A repo copy with the sample episode and recordings (also for test_eleven)."""
    for sub in ("characters", "scenes", "sounds", "assets", "consent", "animation/src/heroes", EP):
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


def voice(root: Path) -> None:
    out = root / "work/000-sample/voices"
    voice_episode(episode(root), load_voices(root), out, root, FakeEngine(1.0), log=lambda m: 0)


def plan(*shots: dict) -> dict:
    return {"contract": "shotplan/v1", "format": {"aspect": "9:16"}, "shots": list(shots)}


def written(root: Path, plan_doc: dict | None = None) -> tuple[Path, dict, list[str]]:
    plan_path = None
    if plan_doc is not None:
        plan_path = root / "plan.json"
        plan_path.write_text(json.dumps(plan_doc), encoding="utf-8")
    path, lost = assets.write(root, root / EP, plan_path)
    return path, yaml.safe_load(path.read_text("utf-8")), lost


def test_sound_id_spells_as_assembly():
    assert sound_id("Door creaks!") == "door-creaks"
    assert sound_id("plate scrape") == "plate-scrape"
    assert sound_id("рипить") == ""


def test_the_file_validates_and_carries_every_line(root):
    voice(root)
    path, doc, lost = written(root)
    assert path == root / "out/000-sample/assets.yaml"
    Draft202012Validator(SCHEMA).validate(doc)
    lines = episode(root)["lines"]
    assert [v["id"] for v in doc["voice"]] == [f"l{i}" for i in range(len(lines))]
    for entry, line in zip(doc["voice"], lines, strict=True):
        assert entry["who"] == line["who"]
        assert entry["text"] == line["ua"].strip()
        assert entry["pose"] == line["action"]
        assert (path.parent / entry["audio"]).is_file()
        assert set(entry["mouth"]["levels"]) <= set("012")
    assert {h["id"] for h in doc["heroes"]} == {line["who"] for line in lines}
    assert doc["scenes"][0]["id"] == "fence"
    assert (path.parent / doc["scenes"][0]["image"]).is_file()
    assert [s["id"] for s in doc["sounds"]] == ["alarm"]
    assert doc["sounds"][0]["audio"] == "generated/sfx/alarm.wav"  # ElevenLabs', still to come
    for asset in doc["heroes"] + doc["scenes"] + doc["voice"]:
        assert asset["commercial"] is True
        assert (path.parent / asset.get("svg", asset.get("image", asset.get("audio")))).is_file()
    assert lost == []


def test_a_cloned_voice_names_its_consent(root):
    voice(root)
    _, doc, _ = written(root)
    opanas = next(v for v in doc["voice"] if v["who"] == "opanas")
    assert "consent/volodymyr.md" in opanas["source"]
    stepan = next(v for v in doc["voice"] if v["who"] == "stepan")
    assert "preset" in stepan["source"]


def test_a_clone_without_consent_is_refused(root):
    voice(root)
    (root / "consent/volodymyr.md").unlink()
    with pytest.raises(AssetsError, match="consent/volodymyr.md missing"):
        written(root)


def test_plan_sounds_are_the_catalogue_s_or_made_from_their_own_text(root):
    voice(root)
    shots = plan(
        {"id": "s1", "frame": [], "sound": "creak"},
        {"id": "s2", "frame": [], "sound": "door creaks"},
        {"id": "s3", "frame": [], "sound": "distant thunder"},
    )
    path, doc, lost = written(root, shots)
    Draft202012Validator(SCHEMA).validate(doc)
    by_id = {s["id"]: s["audio"] for s in doc["sounds"]}
    assert by_id["creak"] == "generated/sfx/creak.wav"  # the catalogue's tuned prompt
    assert by_id["door-creaks"] == "generated/sfx/door-creaks.wav"  # T76: its own words
    assert by_id["distant-thunder"] == "generated/sfx/distant-thunder.wav"  # T75: made new
    assert lost == []
    assert all(not a.startswith("sounds/") for a in by_id.values())  # no synthesized sound


def test_a_hero_the_plan_draws_is_in_the_assets(root):
    voice(root)
    shots = plan({"id": "s1", "frame": [{"who": "chort", "where": "left"}]})
    _, doc, _ = written(root, shots)
    assert "chort" in {h["id"] for h in doc["heroes"]}


def test_a_line_without_a_clip_is_named(root):
    with pytest.raises(AssetsError, match="run `hivewood voices` first"):
        written(root)


def test_a_stale_clip_is_named(root):
    voice(root)
    path = root / EP / "episode.yaml"
    data = episode(root)
    data["lines"][0]["ua"] = "Зовсім інші слова."
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), "utf-8")
    with pytest.raises(AssetsError, match=r"lines\[0\] opanas: text or voice changed"):
        written(root)


def test_an_unknown_pose_is_named(root, monkeypatch):
    voice(root)
    monkeypatch.setattr(assets, "validate_path", lambda path, root: [])
    path = root / EP / "episode.yaml"
    data = episode(root)
    data["lines"][1]["action"] = "dance"
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), "utf-8")
    with pytest.raises(AssetsError, match=r"lines\[1\] stepan: unknown pose 'dance'"):
        written(root)


def test_cli_writes_and_reports_problems(root, capsys):
    assert main(["assets", str(root / EP), "--root", str(root)]) == 1
    assert "hivewood voices" in capsys.readouterr().err
    voice(root)
    assert main(["assets", str(root / EP), "--root", str(root)]) == 0
    assert capsys.readouterr().out.strip().endswith("out/000-sample/assets.yaml")
    assert main(["assets", str(root / EP), "--root", str(root), "--check"]) == 2


def test_classic_output_does_not_depend_on_the_switch(root):
    """T39: no style.yaml, `classic` and an explicit classic override build the same reel."""
    voice(root)
    (root / style.STYLE_YAML).unlink(missing_ok=True)
    path, _, _ = written(root)
    bare = path.read_bytes()
    (root / style.STYLE_YAML).write_text("heroes: classic\nscenes: classic\n")
    assets.write(root, root / EP)
    assert path.read_bytes() == bare
    assets.write(root, root / EP, style_override="classic")
    assert path.read_bytes() == bare


def test_the_narrator_is_heard_never_drawn(root):  # T78
    ep = episode(root)
    ep["lines"] = (
        [{"who": "narrator", "ua": "Опанас біля тину."}]
        + ep["lines"]
        + [{"who": "narrator", "ua": "Так і живуть."}]
    )
    (root / EP / "episode.yaml").write_text(yaml.safe_dump(ep, allow_unicode=True), "utf-8")
    voice(root)
    _, doc, _ = written(root)
    Draft202012Validator(SCHEMA).validate(doc)
    first, last = doc["voice"][0], doc["voice"][-1]
    for entry in (first, last):
        assert "who" not in entry and "pose" not in entry and "mouth" not in entry
        assert entry["commercial"] is True
    assert first["text"] == "Опанас біля тину."
    assert "narrator" not in {h["id"] for h in doc["heroes"]}
