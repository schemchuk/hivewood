"""T80: the beekeeper factory's heroes and places come to Плітківці (his word 2026-12-21, F34).
The cast and scenes load, every hero has a rig and a voice, every place a picture."""

import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import heroes, scenes, voices
from hivewood.episode import World
from test_voices import write_wav

ROOT = Path(__file__).resolve().parent.parent
NEW = ("pylyp", "bzynka", "medunko", "siryi", "koliuchka")


def _cast() -> dict:
    return yaml.safe_load((ROOT / "characters/cast.yaml").read_text(encoding="utf-8"))


@pytest.fixture
def root(tmp_path):
    for rel in ("characters", "animation/src/heroes", "scenes", "art/drawn/heroes"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    (tmp_path / "recordings").mkdir()
    write_wav(tmp_path / "recordings/volodymyr.wav")
    return tmp_path


def _edit(path: Path, change) -> None:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def test_the_new_heroes_are_in_the_cast_and_nobodys_kum():
    cast = _cast()["heroes"]
    for key in NEW:
        assert cast[key]["name"] and cast[key]["who"]
        assert "кум" not in cast[key]["who"]
    assert set(NEW) <= World.load(ROOT).heroes


def test_every_hero_has_a_drawn_rig_with_its_art():
    rig = heroes.load(ROOT, drawn=True, guests=False)  # the jar's guests (T81) come on top
    assert set(_cast()["heroes"]) == set(rig.heroes)
    cast = set(World.load(ROOT).heroes)
    assert heroes.problems(ROOT, cast, drawn=True) == []
    assert heroes.problems(ROOT, cast, drawn=False) == []  # drawn only: no classic art needed


def test_every_hero_has_a_voice_and_the_new_ones_their_audition_pick(root):
    found = voices.load_voices(root)
    assert set(_cast()["heroes"]) <= set(found)
    roles = _cast()["roles"]
    for key in NEW:
        assert found[key].base.presets == tuple(roles[key]["voice"]["base"]["presets"])


def test_a_hero_with_a_voice_and_a_role_is_refused(root):
    path = root / "characters/cast.yaml"
    _edit(path, lambda d: d["heroes"]["pylyp"].update(voice={"base": "mix_wolf"}))
    with pytest.raises(voices.CastError, match="role pylyp is also a hero"):
        voices.load_voices(root)


def test_bzynka_flies_without_legs_and_her_wings_beat():
    bee = heroes.load(ROOT, drawn=True).heroes["bzynka"]
    assert bee.kind == "flyer" and bee.legs == {} and bee.walk is None
    assert "fly" in bee.poses and "walk" not in bee.poses
    assert bee.links["wing-front"] == {"own": "flap"}
    spec = heroes.drawn_spec(heroes.load(ROOT, drawn=True), bee)
    assert {"fly", "flap"} <= set(spec["moves"]) and "walk" not in spec["moves"]
    assert not any(p.startswith("leg") for p in spec["rig"]["points"])
    assert spec["rig"]["head_width"] == 44
    for view in spec["views"].values():
        assert set(view["moves"]) == {"fly", "flap"}


def test_a_flyer_with_legs_is_refused(root):
    path = root / heroes.RIG_DRAWN_YAML
    leg = {"hip": [150, 300], "knee": [150, 350]}
    _edit(path, lambda d: d["heroes"]["bzynka"].update(legs={"leg-front": leg, "leg-back": leg}))
    with pytest.raises(heroes.HeroError, match="a flyer has no legs"):
        heroes.load(root, drawn=True)


def test_a_view_may_give_only_own_movements(root):
    path = root / heroes.RIG_DRAWN_YAML
    wave = heroes.load(ROOT, drawn=True).heroes["bzynka"].cycles["wave"]
    _edit(path, lambda d: d["heroes"]["bzynka"]["views"]["side"]["cycles"].update(wave=wave))
    with pytest.raises(heroes.HeroError, match="only own movements"):
        heroes.load(root, drawn=True)


def test_kolyuchka_takes_only_the_poses_a_hedgehog_has():
    """The pose check of T64 holds for the new heroes: no arms, no shrug."""
    rig = heroes.load(ROOT, drawn=True).heroes
    poses = set(_cast()["poses"])
    assert poses & set(rig["koliuchka"].poses) == {"idle", "talking"}
    assert "shrug" in rig["pylyp"].poses and "fly" not in rig["medunko"].poses


def test_every_new_place_has_a_picture_and_a_ukrainian_name():
    names = scenes.scene_names(ROOT, drawn=True)
    new = ("apiary", "queen-lab", "wintering-cellar", "workshop", "veranda")
    for scene in (*new, "pylyp-hut", "honey-stall", "den"):
        assert names[scene] and not names[scene].isascii()
        assert (ROOT / "art/drawn/scenes" / scene / "still.png").is_file()
