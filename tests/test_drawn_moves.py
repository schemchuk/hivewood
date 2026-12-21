"""T48: the movements after walk (wave, sit, carry, look_around, hands_on_hips, head_shake) as
`cycles` in characters/rig.drawn.yaml, for every hero that can do them."""

import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import heroes

ROOT = Path(__file__).resolve().parent.parent
HUMANS = ("opanas", "stepan", "odarka", "hryts", "chort")
HOLDERS = ("hryts", "chort")  # a hand is busy with a prop: arm-back never turns


@pytest.fixture(scope="module")
def rig():
    return heroes.load(ROOT, drawn=True, guests=False)  # the jar (T81) is not the rig file's


def _copy(tmp_path: Path) -> Path:
    for rel in ("characters", "animation/src/heroes", "art/drawn", "scenes", "sounds"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    return tmp_path


def _edit(root: Path, change) -> None:
    path = root / heroes.RIG_DRAWN_YAML
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


@pytest.mark.parametrize("who", HUMANS)
def test_every_human_has_a_cycle_for_each_movement_it_lists(rig, who):
    hero = rig.heroes[who]
    assert set(heroes.MOVES_T48) <= set(hero.poses)
    assert hero.cycles is not None
    assert set(hero.cycles) - set(heroes.OWN_MOVES) == set(heroes.MOVES_T48)
    for name, cycle in hero.cycles.items():
        assert cycle["cycle"] >= len(cycle["phases"]) >= 2, name
        assert len({tuple(p.values()) for p in cycle["phases"]}) >= 2, name  # it moves


def test_a_horse_walks_idles_and_shakes_its_head_only(rig):
    hnidko = rig.heroes["hnidko"]
    assert set(hnidko.poses) == {"idle", "talking", "walk", "head_shake"}
    assert hnidko.cycles is not None and set(hnidko.cycles) == {"head_shake", "swish"}


@pytest.mark.parametrize("who", HOLDERS)
def test_a_hero_that_holds_a_prop_never_turns_the_back_arm(rig, who):
    cycles = rig.heroes[who].cycles
    assert cycles is not None
    assert all("arm-back" not in p for c in cycles.values() for p in c["phases"])


def test_the_movements_do_what_their_names_say(rig):
    c = rig.heroes["opanas"].cycles
    assert c is not None
    wave = [p["arm-front"] for p in c["wave"]["phases"]]
    assert max(wave) < -100 and len(set(wave)) > 1  # the arm is up and swings
    assert all(p["lift"] < 0 for p in c["sit"]["phases"])  # the figure is lower
    looks = [p["turn"] for p in c["look_around"]["phases"]]
    assert min(looks) < 0 < max(looks)  # both sides
    shakes = [p["turn"] for p in c["head_shake"]["phases"]]
    assert min(shakes) < 0 < max(shakes)
    assert all(p["arm-front"] < 0 < p["arm-back"] for p in c["hands_on_hips"]["phases"])
    assert all(p["arm-front"] > 0 > p["arm-back"] for p in c["carry"]["phases"])


def test_the_json_carries_the_cycles_the_yaml_gives(rig):
    text = (ROOT / heroes.RIG_DRAWN_JSON).read_text(encoding="utf-8")
    assert '"cycles"' in text
    assert text == heroes.rig_json(rig)


def test_a_rig_lists_each_movement_the_adapter_draws(rig):
    assert set(heroes.MOVES_T48) <= set(rig.draws)


@pytest.mark.parametrize(
    ("who", "change", "match"),
    [
        ("opanas", lambda h: h["cycles"].pop("sit"), "moves has sit but there is no cycle"),
        ("opanas", lambda h: h.update(moves=["idle", "walk"]), "cycles.wave: a cycle is given"),
        (
            "opanas",
            lambda h: h["cycles"]["wave"].update(phases=[{"head": 1}]),
            "phases must be a list of at",
        ),
        (
            "opanas",
            lambda h: h["cycles"]["wave"]["phases"][1].pop("head"),
            r"phases\[1\] must give the same fields",
        ),
        (
            "opanas",
            lambda h: h["cycles"]["wave"]["phases"][1].update({"head": "x"}),
            r"phases\[1\].head must be a number",
        ),
        (
            "opanas",
            lambda h: h["cycles"]["wave"].update(cycle=1),
            "cycle must be a whole number of frames",
        ),
        (
            "opanas",
            lambda h: h["cycles"]["wave"].update(phases=[{"head": 1}, {"head": 1}]),
            "the phases must differ",
        ),
        (
            "opanas",
            lambda h: h["cycles"].update(dance=h["cycles"]["wave"]),
            "cycles.dance: not a movement",
        ),
        (
            "opanas",
            lambda h: h["cycles"]["wave"]["phases"][0].update(tail=1),
            "tail cannot turn here",
        ),
        (
            "hryts",
            lambda h: [p.update({"arm-back": 3}) for p in h["cycles"]["wave"]["phases"]],
            "arm-back cannot turn here .it holds a prop.",
        ),
        (
            "hnidko",
            lambda h: (h["moves"].append("wave"), h["cycles"].update(wave={})),
            "a quadruped cannot wave",
        ),
    ],
)
def test_a_bad_cycle_fails_by_name(tmp_path, who, change, match):
    root = _copy(tmp_path)
    _edit(root, lambda d: change(d["heroes"][who]))
    with pytest.raises(heroes.HeroError, match=match):
        heroes.load(root, drawn=True)


def test_a_movement_the_adapter_does_not_draw_is_refused(tmp_path):
    root = _copy(tmp_path)
    _edit(root, lambda d: d["draws"].remove("wave"))
    with pytest.raises(heroes.HeroError, match="does not draw wave"):
        heroes.load(root, drawn=True)


def test_the_assembly_check_asks_about_every_movement_of_every_hero(rig, tmp_path, monkeypatch):
    """T48: `heroes --style drawn --assembly` writes assets/v1.5 with one act per movement and
    hands it to `assembly check`; what assembly names is what is left to build there."""
    root = _copy(tmp_path)
    asked = {}

    class Fake:
        def capabilities(self):
            from hivewood.assembly import Capabilities

            return Capabilities(
                adapter="remotion-2d",
                sizes=(),
                angles=(),
                moves=(),
                transitions=(),
                poses=("idle", "talking", "point", "shrug", "laugh"),
            )

        def run(self, *args):
            asked["plan"] = yaml.safe_load(Path(args[1]).read_text(encoding="utf-8"))
            asked["assets"] = yaml.safe_load(Path(args[2]).read_text(encoding="utf-8"))

    assert heroes.check_with_assembly(root, Fake(), drawn=True) == []
    acts = {(a["hero"], a["move"]) for a in asked["assets"]["acts"]}
    for key, hero in rig.heroes.items():
        for move in hero.poses:
            if move in heroes.CYCLES:
                assert (key, move) in acts
    assert asked["assets"]["contract"] == "assets/v1.5"
    assert ("hnidko", "wave") not in acts
    assert len(asked["plan"]["shots"]) == len(acts)


def test_every_drawn_svg_keeps_its_ground_shadow_apart_from_the_figure():
    """T48: the shadow is a group of its own, so a lowered figure (sit) leaves it on the ground."""
    for svg in (ROOT / "art/drawn/heroes").glob("*.svg"):
        assert 'id="shadow"' in svg.read_text(encoding="utf-8"), svg.name


def test_a_head_turn_is_a_field_a_movement_may_give(rig):
    c = rig.heroes["opanas"].cycles
    assert c is not None and "turn" in c["look_around"]["phases"][0]
    assert "turn" in (rig.heroes["hnidko"].cycles or {})["head_shake"]["phases"][0]
