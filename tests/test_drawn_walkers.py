"""T44: Степан, Одарка and Гриць Якович in the drawn style, each with a front, a side and a back
view (T53 shape), all walking."""

import re
import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import heroes

ROOT = Path(__file__).resolve().parent.parent
WALKERS = ("opanas", "stepan", "odarka", "hryts")
BODY = ("leg-back", "arm-back", "body", "head", "leg-front", "arm-front")
FACE = ("eyes-open", "eyes-closed", "mouth-closed", "mouth-open", "mouth-wide")


@pytest.fixture(scope="module")
def rig():
    return heroes.load(ROOT, drawn=True)


def ids(path: str) -> set[str]:
    return set(re.findall(r'\bid="([^"]+)"', (ROOT / path).read_text(encoding="utf-8")))


@pytest.mark.parametrize("who", WALKERS)
def test_every_walker_has_three_views_each_with_a_walk(rig, who):
    hero = rig.heroes[who]
    assert hero.walk is not None and hero.views is not None
    assert set(hero.views) == {"side", "back"}
    for view in hero.views.values():
        assert view.walk is not None and view.legs is not None
        assert len({tuple(p.values()) for p in view.walk["phases"]}) == 4


@pytest.mark.parametrize("who", WALKERS)
def test_every_view_svg_has_the_body_parts_and_the_faces_have_the_face(rig, who):
    hero = rig.heroes[who]
    for svg, face in (
        (hero.svg, True),
        (hero.views["side"].svg, True),
        (hero.views["back"].svg, False),
    ):
        found = ids(svg)
        assert set(BODY) <= found, svg
        assert set(FACE) <= found if face else not (set(FACE) & found), svg
        assert 'viewBox="0 0 300 400"' in (ROOT / svg).read_text(encoding="utf-8")


@pytest.mark.parametrize("who", WALKERS)
def test_a_view_keeps_the_heros_head_and_hips(rig, who):
    """Head and hips are where the front art has them, so the hero does not jump when it turns."""
    hero = rig.heroes[who]
    for view in hero.views.values():
        assert view.neck == hero.neck
        assert view.legs["leg-front"]["hip"][1] == hero.legs["leg-front"]["hip"][1]
        assert view.legs["leg-front"]["knee"][1] == hero.legs["leg-front"]["knee"][1]


def test_the_heroes_agree_in_scale(rig):
    """One canvas, feet on the ground, hips and neck in the band every hero shares; Гриць Якович
    is the lowest, Опанас and Степан the tallest."""
    neck = {w: rig.heroes[w].neck[1] for w in WALKERS}
    hip = {w: rig.heroes[w].legs["leg-front"]["hip"][1] for w in WALKERS}
    assert all(140 <= y <= 175 for y in neck.values()), neck
    assert all(270 <= y <= 295 for y in hip.values()), hip
    assert neck["hryts"] == max(neck.values())  # the stoutest, the lowest head


def test_gryts_holds_a_stick_in_every_view(rig):
    hryts = rig.heroes["hryts"]
    assert hryts.holds and all(v.holds for v in hryts.views.values())
    for svg in (hryts.svg, hryts.views["side"].svg, hryts.views["back"].svg):
        text = (ROOT / svg).read_text(encoding="utf-8")
        arm_back = text[text.index('id="arm-back"') : text.index('id="body"')]
        assert "#7a4a2a" in arm_back, svg  # the stick is part of arm-back, so it stays put
    for who in ("opanas", "stepan", "odarka"):
        assert not rig.heroes[who].holds


@pytest.mark.parametrize("who", WALKERS[1:])
def test_a_walker_without_its_side_view_is_refused_by_name(tmp_path, who):
    for rel in ("characters", "animation/src/heroes", "art/drawn"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    path = tmp_path / heroes.RIG_DRAWN_YAML
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    del data["heroes"][who]["views"]["side"]["walk"]
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    with pytest.raises(heroes.HeroError, match=f"hero {who}: view side: walk is missing"):
        heroes.load(tmp_path, drawn=True)


def test_assets_carry_every_walker_with_its_views(tmp_path):
    out = heroes.entries(ROOT, tmp_path, list(WALKERS), drawn=True)
    assert [h["id"] for h in out] == list(WALKERS)
    for hero in out:
        assert hero["facing"] == "front" and set(hero["views"]) == {"side", "back"}
        for name, view in hero["views"].items():
            assert (tmp_path / view["svg"]).is_file() and view["svg"].endswith(f"-{name}.svg")
            assert set(view["moves"]) == {"walk"}
    held = {h["id"]: h["rig"].get("holds", False) for h in out}
    assert held == {"opanas": False, "stepan": False, "odarka": False, "hryts": True}
    assert all(v["rig"].get("holds") for v in out[3]["views"].values())
