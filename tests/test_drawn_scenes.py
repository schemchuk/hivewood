"""T42, T47: the drawn locations (хата first), in times of day, their layers, ids and rights."""

import shutil
import struct
from pathlib import Path

import pytest
import yaml

from hivewood import scenes, style
from hivewood.episode import validate_path

ROOT = Path(__file__).resolve().parent.parent
TIMES = ("dawn", "morning", "golden-evening", "starry-night")
EP = "episodes/000-sample"


@pytest.fixture
def root(tmp_path):
    for sub in ("characters", "scenes", "sounds", "animation/src/heroes", "art/drawn", EP):
        shutil.copytree(ROOT / sub, tmp_path / sub)
    shutil.copy(ROOT / "tests/fixtures/growth.yaml", tmp_path / "growth.yaml")
    return tmp_path


def drawn(root: Path) -> None:
    (root / style.STYLE_YAML).write_text("heroes: classic\nscenes: drawn\n", encoding="utf-8")


def set_scene(root: Path, scene: str) -> None:
    path = root / EP / "episode.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["scene"] = scene
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


PLACES = ("hata", "river", "well", "fence")
SINGLES = ("tavern", "garage", "forge", "fair")
# T80: the beekeeper factory's places, several layers each, far to near
FACTORY = (
    "apiary",
    "queen-lab",
    "wintering-cellar",
    "workshop",
    "veranda",
    "pylyp-hut",
    "honey-stall",
    "den",
)


def test_twenty_eight_ids_are_listed_with_rights():
    """T47: four places in four times of day, four places with one picture; T80: the factory's
    eight places."""
    names = scenes.scene_names(ROOT, drawn=True)
    expected = {f"{p}-{t}" for p in PLACES for t in TIMES} | set(SINGLES) | set(FACTORY)
    assert set(names) == expected
    assert len(names) == 4 * 4 + 4 + 8
    assert scenes.drawn_problems(ROOT) == []


@pytest.mark.parametrize("scene", FACTORY)
def test_each_factory_place_has_layers_and_a_still(scene):
    folder = ROOT / "art/drawn/scenes" / scene
    assert list(folder.glob("layer-*.svg"))
    assert (folder / "still.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


@pytest.mark.parametrize("scene", [f"{p}-{t}" for p in PLACES[1:] for t in TIMES] + list(SINGLES))
def test_each_new_location_is_one_layer_and_a_still_of_his_picture(scene):
    folder = ROOT / "art/drawn/scenes" / scene
    assert [p.name for p in folder.glob("layer-*.svg")] == ["layer-1-back.svg"]
    text = (folder / "layer-1-back.svg").read_text(encoding="utf-8")
    assert 'viewBox="0 0 1080 1920"' in text and "data:image/jpeg;base64," in text
    png = (folder / "still.png").read_bytes()
    assert struct.unpack(">II", png[16:24]) == (1080, 1920)


def test_the_times_of_one_place_differ():
    for place in PLACES[1:]:
        stills = {
            (ROOT / "art/drawn/scenes" / f"{place}-{t}" / "still.png").read_bytes() for t in TIMES
        }
        assert len(stills) == 4


def test_a_new_location_without_its_layer_is_named(root):
    folder = root / "art/drawn/scenes/well-dawn"
    (folder / "layer-1-back.svg").unlink()
    assert any("well-dawn" in p and "has no layer-" in p for p in scenes.drawn_problems(root))


@pytest.mark.parametrize("time", TIMES)
def test_each_hata_id_has_its_layer_and_a_1080_x_1920_still(time):
    folder = ROOT / "art/drawn/scenes" / f"hata-{time}"
    text = (folder / "layer-1-back.svg").read_text(encoding="utf-8")
    assert 'viewBox="0 0 1080 1920"' in text
    png = (folder / "still.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", png[16:24]) == (1080, 1920)


def test_the_four_times_differ():
    skies = {
        (ROOT / "art/drawn/scenes" / f"hata-{t}" / "layer-1-back.svg").read_text() for t in TIMES
    }
    assert len(skies) == 4


def test_a_layer_without_its_number_is_named(root):
    folder = root / "art/drawn/scenes/apiary"
    (folder / "layer-sky.svg").write_text("<svg/>", encoding="utf-8")
    assert any("layer-sky.svg is not named" in p for p in scenes.drawn_problems(root))


def test_a_missing_layer_or_still_is_named(root):
    folder = root / "art/drawn/scenes/hata-dawn"
    (folder / "layer-1-back.svg").unlink()
    (folder / "still.png").unlink()
    found = scenes.drawn_problems(root)
    assert any("hata-dawn" in p and "has no layer-" in p for p in found)
    assert any("hata-dawn" in p and "still.png is missing" in p for p in found)


def test_art_changed_after_the_fingerprint_is_named(root):
    path = root / "art/drawn/scenes/hata-morning/layer-1-back.svg"
    path.write_text(path.read_text() + "<!-- edit -->", encoding="utf-8")
    assert any("changed after its fingerprint" in p for p in scenes.drawn_problems(root))


def test_a_folder_without_an_id_is_named(root):
    (root / "art/drawn/scenes/hata-noon").mkdir()
    assert any("hata-noon" in p and "not listed" in p for p in scenes.drawn_problems(root))


def test_a_scene_missing_in_the_active_style_fails_validate_by_name(root):
    set_scene(root, "hata-morning")
    assert any("unknown scene 'hata-morning'" in e for e in validate_path(root / EP, root))
    drawn(root)
    assert validate_path(root / EP, root) == []
    set_scene(root, "hut")
    assert any("unknown scene 'hut'" in e for e in validate_path(root / EP, root))


def test_the_writer_lists_the_scene_ids_of_the_active_style(root):
    from hivewood import writers

    assert "hut:" in writers.world_block(root) and "hata-dawn" not in writers.world_block(root)
    drawn(root)
    block = writers.world_block(root)
    assert "hata-golden-evening" in block and "\n  hut:" not in block


def test_a_pilot_build_reads_the_drawn_ids_without_changing_style_yaml(root):
    set_scene(root, "hata-starry-night")
    style.set_pilot("drawn")
    try:
        assert validate_path(root / EP, root) == []
    finally:
        style.set_pilot(None)
    assert validate_path(root / EP, root) != []
