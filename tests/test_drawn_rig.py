"""T40: the drawn rig of Опанас (ADR 009): rig.drawn.yaml = rig.drawn.json = the SVG's parts."""

import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import heroes
from hivewood.cli import main
from hivewood.episode import World

ROOT = Path(__file__).resolve().parent.parent


def _copy(tmp_path: Path) -> Path:
    for rel in ("characters", "animation/src/heroes", "art/drawn", "scenes", "sounds"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    return tmp_path


def _edit(root: Path, change) -> None:
    path = root / heroes.RIG_DRAWN_YAML
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def test_the_shipped_drawn_rig_is_ready():
    cast = set(World.load(ROOT).heroes)
    assert heroes.problems(ROOT, cast, drawn=True) == []


def test_opanas_has_every_part_and_both_legs_jointed():
    rig = heroes.load(ROOT, drawn=True)
    opanas = rig.heroes["opanas"]
    assert rig.parts[0] == "leg-back" and rig.parts[-1] == "arm-front"
    assert opanas.legs is not None
    assert set(opanas.legs) == {"leg-front", "leg-back"}
    assert set(opanas.legs["leg-front"]) == {"hip", "knee"}
    assert opanas.poses[:5] == ("idle", "talking", "point", "shrug", "laugh")


def test_the_classic_rig_is_untouched():
    assert heroes.problems(ROOT, set(World.load(ROOT).heroes)) == []
    assert not (heroes.load(ROOT).drawn)


def test_drawn_json_is_what_the_yaml_gives():
    text = (ROOT / heroes.RIG_DRAWN_JSON).read_text(encoding="utf-8")
    assert text == heroes.rig_json(heroes.load(ROOT, drawn=True))
    assert '"legs"' in text


def test_stale_drawn_json_is_named_and_written_again(tmp_path):
    root = _copy(tmp_path)
    _edit(root, lambda d: d["heroes"]["opanas"].update(blink=9))
    assert any("rig.drawn.json: differs" in p for p in heroes.problems(root, drawn=True))
    heroes.write(root, drawn=True)
    assert heroes.problems(root, drawn=True) == []


@pytest.mark.parametrize("leg", ["leg-front", "leg-back"])
@pytest.mark.parametrize("joint", ["hip", "knee"])
def test_a_missing_joint_fails_by_name(tmp_path, leg, joint):
    root = _copy(tmp_path)
    _edit(root, lambda d: d["heroes"]["opanas"]["legs"][leg].pop(joint))
    with pytest.raises(heroes.HeroError, match=f"legs.{leg}.{joint} is missing"):
        heroes.load(root, drawn=True)


def test_a_missing_leg_part_in_the_svg_fails_by_name(tmp_path):
    root = _copy(tmp_path)
    svg = root / "art/drawn/heroes/opanas.svg"
    svg.write_text(svg.read_text().replace('id="leg-back"', 'id="legs-x"'), encoding="utf-8")
    found = heroes.problems(root, drawn=True)
    assert any("lacks part ids leg-back" in p for p in found)


def test_every_part_id_is_in_the_svg():
    text = (ROOT / "art/drawn/heroes/opanas.svg").read_text(encoding="utf-8")
    ids = set(heroes.SVG_ID.findall(text))
    assert set(heroes.PARTS_DRAWN) <= ids


def test_the_move_must_be_one_the_adapter_draws(tmp_path):
    root = _copy(tmp_path)
    _edit(root, lambda d: d["heroes"]["opanas"].update(moves=["idle", "moonwalk"]))
    with pytest.raises(heroes.HeroError, match="does not draw moonwalk"):
        heroes.load(root, drawn=True)


def test_cli_checks_and_writes_the_drawn_rig(capsys, tmp_path):
    root = _copy(tmp_path)
    shutil.copy(ROOT / "growth.yaml", root / "growth.yaml")
    shutil.copytree(ROOT / "episodes/000-sample", root / "episodes/000-sample")
    (root / heroes.RIG_DRAWN_JSON).unlink()
    assert main(["heroes", "--root", str(root), "--style", "drawn"]) == 1
    assert main(["heroes", "--root", str(root), "--style", "drawn", "--write"]) == 0
    assert "heroes ok: opanas" in capsys.readouterr().out
