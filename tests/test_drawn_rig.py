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
    assert text == heroes.rig_json(heroes.load(ROOT, drawn=True, guests=False))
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
    shutil.copy(ROOT / "tests/fixtures/growth.yaml", root / "growth.yaml")
    shutil.copytree(ROOT / "episodes/000-sample", root / "episodes/000-sample")
    (root / heroes.RIG_DRAWN_JSON).unlink()
    assert main(["heroes", "--root", str(root), "--style", "drawn"]) == 1
    assert main(["heroes", "--root", str(root), "--style", "drawn", "--write"]) == 0
    assert "heroes ok: opanas" in capsys.readouterr().out


# --- T41: the walk cycle ---


def test_opanas_walks_in_four_distinct_phases():
    walk = heroes.load(ROOT, drawn=True).heroes["opanas"].walk
    assert walk is not None and "walk" in heroes.load(ROOT, drawn=True).heroes["opanas"].poses
    assert len(walk["phases"]) == 4
    assert len({tuple(p.values()) for p in walk["phases"]}) == 4
    assert walk["cycle"] % 4 == 0


def test_the_walk_loops_and_legs_never_cross():
    walk = heroes.load(ROOT, drawn=True).heroes["opanas"].walk
    # the fifth phase is the first again: the render takes phase (i + 1) % 4, so the cycle
    # closes; no phase has the front leg turned further left than the back leg
    for p in walk["phases"]:
        assert p["leg-front"] <= p["leg-back"]
    # arms swing against the legs: where the front leg is out, the back arm is out
    first, third = walk["phases"][0], walk["phases"][2]
    assert first["leg-front"] < third["leg-front"] and first["arm-back"] > third["arm-back"]


def test_walk_json_carries_the_cycle():
    text = (ROOT / heroes.RIG_DRAWN_JSON).read_text(encoding="utf-8")
    assert '"walk"' in text and '"phases"' in text


@pytest.mark.parametrize(
    ("change", "match"),
    [
        (lambda h: h.pop("walk"), "moves has walk but there is no walk cycle"),
        (lambda h: h.update(moves=["idle"]), "a walk cycle is given but moves lacks walk"),
        (lambda h: h["walk"]["phases"].pop(), "walk.phases must have 4 phases"),
        (lambda h: h["walk"]["phases"][1].pop("lift"), r"walk.phases\[1\].lift must be a number"),
        (
            lambda h: h["walk"]["phases"].__setitem__(1, dict(h["walk"]["phases"][0])),
            "the 4 walk phases must differ",
        ),
        (lambda h: h["walk"].update(cycle=2), "walk.cycle must be a whole number"),
    ],
)
def test_a_bad_walk_fails_by_name(tmp_path, change, match):
    root = _copy(tmp_path)
    _edit(root, lambda d: change(d["heroes"]["opanas"]))
    with pytest.raises(heroes.HeroError, match=match):
        heroes.load(root, drawn=True)


def test_a_hero_without_leg_parts_cannot_walk(tmp_path):
    root = _copy(tmp_path)
    svg = root / "art/drawn/heroes/opanas.svg"
    svg.write_text(svg.read_text().replace('id="leg-front"', 'id="x"'), encoding="utf-8")
    assert any("lacks part ids leg-front" in p for p in heroes.problems(root, drawn=True))


# --- T53: the side and back views of a hero (no crab walks) ---


def test_opanas_has_a_side_and_a_back_view_each_with_its_own_walk():
    opanas = heroes.load(ROOT, drawn=True).heroes["opanas"]
    assert opanas.views is not None and set(opanas.views) == {"side", "back"}
    for view in opanas.views.values():
        assert view.walk is not None and view.legs is not None
        assert view.walk["phases"] != opanas.walk["phases"]
    # the side view swings the legs wider than the front view does
    side = opanas.views["side"].walk["phases"][0]
    assert abs(side["leg-front"]) > abs(opanas.walk["phases"][0]["leg-front"])


def test_the_views_reach_the_own_render_json():
    text = (ROOT / heroes.RIG_DRAWN_JSON).read_text(encoding="utf-8")
    assert '"views": {"side"' in text and '"back"' in text


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda v: v.pop("side"), None),  # one view alone is allowed
        (lambda v: v["side"].pop("walk"), "view side: walk is missing"),
        (lambda v: v["back"].update(wings=[1]), "view back: unknown fields wings"),
        (lambda v: v.update(front={"svg": "x"}), "views is a mapping of side, back"),
    ],
)
def test_a_bad_view_fails_by_name(tmp_path, change, message):
    root = _copy(tmp_path)
    _edit(root, lambda d: change(d["heroes"]["opanas"]["views"]))
    if message is None:
        heroes.load(root, drawn=True)
        return
    with pytest.raises(heroes.HeroError, match=message):
        heroes.load(root, drawn=True)


def test_a_view_svg_without_a_body_part_is_named(tmp_path):
    root = _copy(tmp_path)
    path = root / "art/drawn/heroes/opanas-side.svg"
    path.write_text(path.read_text(encoding="utf-8").replace('id="leg-back"', 'id="x"'))
    found = heroes.problems(root, drawn=True)
    assert any("view side" in p and "lacks part ids leg-back" in p for p in found)
