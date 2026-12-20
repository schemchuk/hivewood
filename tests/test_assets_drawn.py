"""T51: the drawn style in assets.yaml (assets/v1.5): every field comes from the rig and scene
files, the classic file stays what it was."""

import hashlib
import json
import shutil
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from hivewood import assets, audio, heroes, scenes, style
from hivewood.assets import AssetsError
from hivewood.voices import load_voices, voice_episode
from test_timing import FakeEngine, wav_seconds, write_wav

REPO = Path(__file__).resolve().parents[1]
PILOT = "pilot/900-opanas-u-khati"
SCHEMA = json.loads((REPO / "tests/fixtures/assembly/assets.v1.json").read_text("utf-8"))
# sha256 of the classic reel's assets.yaml of episodes/000-sample, made before T51.
# T75: the sample's alarm became ElevenLabs' (the old synthesized sound is gone)
CLASSIC_SHA = "02f74d130d34069badbe522e4513723b197239fddd8c3538aeb770ae0860eda8"


@pytest.fixture
def root(tmp_path, monkeypatch):
    dirs = ("characters", "scenes", "sounds", "assets", "consent", "animation/src/heroes")
    for sub in (*dirs, "art/drawn", PILOT, "episodes/000-sample"):
        shutil.copytree(REPO / sub, tmp_path / sub)
    shutil.copy(REPO / "tests/fixtures/growth.yaml", tmp_path / "growth.yaml")
    (tmp_path / "recordings").mkdir()
    write_wav(tmp_path / "recordings/volodymyr.wav", 0.5)
    write_wav(tmp_path / "recordings/wife.wav", 0.5)
    monkeypatch.setattr(audio, "finish", lambda src, dst, fx: shutil.copy(src, dst))
    monkeypatch.setattr(audio, "duration", wav_seconds)
    return tmp_path


@pytest.fixture(autouse=True)
def pilot_style():
    """The run's pilot style, as `hivewood build --style drawn` sets it (T39); cleared after."""
    style.set_pilot("drawn")
    yield
    style.set_pilot(None)


def voiced(root: Path, rel: str) -> Path:
    path = root / rel
    episode = yaml.safe_load((path / "episode.yaml").read_text("utf-8"))
    out = root / "work" / episode["id"] / "voices"
    voice_episode(episode, load_voices(root), out, root, FakeEngine(1.0), log=lambda m: 0)
    return path


def drawn(root: Path, plan: dict | None = None) -> tuple[Path, dict]:
    path = voiced(root, PILOT)
    plan_path = None
    if plan is not None:
        plan_path = root / "plan.json"
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
    out, _ = assets.write(root, path, plan_path, style_override="drawn")
    return out, yaml.safe_load(out.read_text("utf-8"))


def walk_plan(move: str = "walk") -> dict:
    shot = {"id": "s1", "frame": [{"who": "opanas", "where": "left"}]}
    return {
        "format": {"aspect": "9:16"},
        "shots": [shot | {"moves": [{"who": "opanas", "move": move}]}],
    }


def rig_edit(root: Path, change) -> None:
    path = root / heroes.RIG_DRAWN_YAML
    data = yaml.safe_load(path.read_text("utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), "utf-8")


def test_the_drawn_file_is_v15_and_validates(root):
    out, doc = drawn(root, walk_plan())
    assert doc["contract"] == "assets/v1.5"
    Draft202012Validator(SCHEMA).validate(doc)
    assert doc["acts"] == [{"hero": "opanas", "move": "walk", "shot": "s1"}]
    hero = doc["heroes"][0]
    assert (out.parent / hero["svg"]).is_file()
    # T48: the front art has its legs cut at the knee; the views walk whole
    assert hero["parts"] == [
        "leg-back", "shin-back", "arm-back", "body", "head", "leg-front", "shin-front", "arm-front",
    ]  # fmt: skip
    assert set(hero["poses"]) == {"idle", "talking", "point", "shrug", "laugh"}
    # T53: the hero faces the viewer and has a side and a back view, each with its own walk
    assert hero["facing"] == "front" and set(hero["views"]) == {"side", "back"}
    for name, view in hero["views"].items():
        assert (out.parent / view["svg"]).is_file() and view["svg"].endswith(f"-{name}.svg")
        flat = [p for p in hero["parts"] if not p.startswith("shin-")]
        assert view["parts"] == flat and set(view["moves"]) == {"walk"}
        assert view["rig"]["viewbox"] == hero["rig"]["viewbox"]
    scene = doc["scenes"][0]
    assert scene["id"] == "hata-morning"
    assert (out.parent / scene["image"]).is_file()
    assert [Path(layer["image"]).name for layer in scene["layers"]] == ["layer-1-back.svg"]
    assert all((out.parent / layer["image"]).is_file() for layer in scene["layers"])
    assert scene["ai_generated"] is True


def test_hero_fields_come_from_the_rig_file(root):
    _, doc = drawn(root)
    rig = yaml.safe_load((root / heroes.RIG_DRAWN_YAML).read_text("utf-8"))
    src = rig["heroes"]["opanas"]
    hero = doc["heroes"][0]
    assert hero["rig"]["viewbox"] == rig["viewbox"]
    assert hero["rig"]["neck"] == src["neck"]
    assert hero["rig"]["points"]["leg-front"] == {
        "pivot": src["legs"]["leg-front"]["hip"],
        "knee": src["legs"]["leg-front"]["knee"],
    }
    assert hero["moves"]["walk"] == src["walk"]


def test_changing_the_rig_changes_the_output(root):
    def change(data):
        walk = data["heroes"]["opanas"]["walk"]
        walk["cycle"] = 36
        walk["phases"][0]["leg-front"] = -20
        data["heroes"]["opanas"]["legs"]["leg-back"]["hip"] = [140, 280]

    rig_edit(root, change)
    _, doc = drawn(root)
    hero = doc["heroes"][0]
    assert hero["moves"]["walk"]["cycle"] == 36
    assert hero["moves"]["walk"]["phases"][0]["leg-front"] == -20
    assert hero["rig"]["points"]["leg-back"]["pivot"] == [140, 280]


def test_changing_a_scene_layer_changes_the_output(root):
    folder = root / "art/drawn/scenes/hata-morning"
    shutil.copy(folder / "layer-1-back.svg", folder / "layer-2-fog.svg")
    stamp = root / scenes.DRAWN_FINGERPRINT  # the art changed on purpose: stamp it again
    stamp.write_text(scenes.drawn_fingerprint(root) + "\n", encoding="utf-8")
    out, doc = drawn(root)
    names = [Path(x["image"]).name for x in doc["scenes"][0]["layers"]]
    assert names[-1] == "layer-2-fog.svg"
    assert len(names) == 2
    assert (out.parent / "scenes/hata-morning/layer-2-fog.svg").is_file()


def test_a_movement_the_rig_lacks_fails_by_name(root):
    rig_edit(root, lambda d: d["heroes"]["opanas"]["cycles"].pop("wave"))
    with pytest.raises(heroes.HeroError, match="moves has wave but there is no cycle"):
        heroes.load(root, drawn=True)
    # T64: the episode check reads the drawn rig too, so it names the break first.
    with pytest.raises((heroes.HeroError, ValueError), match="moves has wave"):
        drawn(root)


def test_a_plan_movement_the_hero_lacks_is_named(root):
    with pytest.raises(AssetsError, match="shot s1: opanas has no movement 'moonwalk'"):
        drawn(root, walk_plan("moonwalk"))


@pytest.mark.parametrize("move", heroes.MOVES_T48)
def test_every_movement_of_t48_reaches_assembly_and_matches_the_own_render(root, move):
    """T48: a plan asks for the movement, the act and the hero's `moves` carry the cycle, and it
    is the very cycle the own render reads from rig.drawn.json."""
    _, doc = drawn(root, walk_plan(move))
    Draft202012Validator(SCHEMA).validate(doc)
    assert doc["acts"] == [{"hero": "opanas", "move": move, "shot": "s1"}]
    own = json.loads((REPO / heroes.RIG_DRAWN_JSON).read_text("utf-8"))["heroes"]["opanas"]
    assert doc["heroes"][0]["moves"][move] == own["cycles"][move]
    assert move not in doc["heroes"][0]["poses"]


def test_no_plan_no_acts(root):
    _, doc = drawn(root)
    assert "acts" not in doc


def test_classic_assets_are_byte_identical(root):
    style.set_pilot(None)
    path = voiced(root, "episodes/000-sample")
    out, _ = assets.write(root, path)
    assert hashlib.sha256(out.read_bytes()).hexdigest() == CLASSIC_SHA
    # T75: the sample's alarm is ElevenLabs' (assets/v1.4), no longer a synthesized sound
    assert yaml.safe_load(out.read_text("utf-8"))["contract"] == "assets/v1.4"


# --- T54: the walk has a direction ---


def crossing_plan(**where: str) -> dict:
    plan = walk_plan()
    plan["shots"][0]["moves"][0].update(where)
    return plan


def test_a_walk_direction_reaches_the_act_and_validates(root):
    _, doc = drawn(root, crossing_plan(**{"from": "left", "to": "right"}))
    Draft202012Validator(SCHEMA).validate(doc)
    assert doc["acts"] == [
        {"hero": "opanas", "move": "walk", "shot": "s1", "from": "left", "to": "right"}
    ]
    assert doc["heroes"][0]["facing"] == "front"  # so assembly picks the side view for it


def test_a_walk_in_place_has_no_direction_in_the_act(root):
    _, doc = drawn(root, walk_plan())
    assert doc["acts"] == [{"hero": "opanas", "move": "walk", "shot": "s1"}]


def test_both_renders_read_the_same_walk_numbers(root):
    """T43/T54: assembly (assets.yaml) and the own render (rig.drawn.json) walk the same:
    every view's cycle and phases are the numbers of rig.drawn.yaml."""
    _, doc = drawn(root, crossing_plan(**{"from": "left", "to": "right"}))
    own = json.loads((REPO / heroes.RIG_DRAWN_JSON).read_text("utf-8"))["heroes"]["opanas"]
    hero = doc["heroes"][0]
    assert hero["moves"]["walk"] == own["walk"]
    for name, view in hero["views"].items():
        assert view["moves"]["walk"] == own["views"][name]["walk"]
        assert (
            view["rig"]["points"]["leg-front"]["pivot"]
            == own["views"][name]["legs"]["leg-front"]["hip"]
        )
