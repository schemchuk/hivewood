"""T45, T46: чорт (a human build with a tail and a trident) and Гнідко (a quadruped) in the drawn
style, each with a front, a side and a back view, all walking."""

import re
import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import heroes

ROOT = Path(__file__).resolve().parent.parent
FACE = ("eyes-open", "eyes-closed", "mouth-closed", "mouth-open", "mouth-wide")


@pytest.fixture(scope="module")
def rig():
    return heroes.load(ROOT, drawn=True)


def ids(path: str) -> set[str]:
    return set(re.findall(r'\bid="([^"]+)"', (ROOT / path).read_text(encoding="utf-8")))


@pytest.mark.parametrize("who", ["chort", "hnidko"])
def test_each_creature_has_three_views_and_every_view_has_its_parts(rig, who):
    hero = rig.heroes[who]
    assert hero.views is not None and set(hero.views) == {"side", "back"}
    assert set(hero.parts) <= ids(hero.svg)
    for view in hero.views.values():
        # T48: the front art has its legs cut at the knee, the side and back views walk whole
        flat = tuple(q for q in hero.parts if q not in heroes.SHINS.values())
        assert view.kind == hero.kind and view.parts == flat
        assert set(view.parts) <= ids(view.svg)
        assert len({tuple(p.values()) for p in view.walk["phases"]}) == 4
        assert view.points and "tail" in view.points


def test_chort_is_a_human_with_a_tail_and_a_trident_held_in_the_back_hand(rig):
    hero = rig.heroes["chort"]
    assert hero.kind == "human" and hero.holds is True
    assert {"tail", "trident"} <= set(hero.parts)
    assert set(FACE) <= ids(hero.svg)


def test_hnidko_is_a_quadruped_that_walks_a_four_beat_gait(rig):
    """T55, his word: each leg a quarter cycle after the one before, so the four legs never
    step together in pairs and every leg's series differs."""
    hero = rig.heroes["hnidko"]
    assert hero.kind == "quadruped"
    assert set(hero.legs) == set(heroes.QUAD_LEGS)
    order = ("leg-back-a", "leg-front-a", "leg-back-b", "leg-front-b")
    for view in (hero, *hero.views.values()):
        phases = view.walk["phases"]
        assert len(phases) == 4
        series = [[p[leg] for p in phases] for leg in order]
        assert len({tuple(s) for s in series}) == 4
        for before, after in zip(series, series[1:], strict=False):
            assert after == [before[-1], *before[:-1]]  # one phase (a quarter cycle) later
        assert "head" in phases[0]
    assert hero.poses == ("idle", "talking", "walk", "head_shake")  # T48 added the last


def test_a_quadruped_without_a_leg_is_refused_by_name(tmp_path):
    for rel in ("characters", "animation/src/heroes", "art/drawn"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    path = tmp_path / heroes.RIG_DRAWN_YAML
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    del data["heroes"]["hnidko"]["legs"]["leg-back-b"]
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    with pytest.raises(heroes.HeroError, match="leg-back-b"):
        heroes.load(tmp_path, drawn=True)


def test_a_part_list_must_hold_every_part_of_the_kind(tmp_path):
    for rel in ("characters", "animation/src/heroes", "art/drawn"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    path = tmp_path / heroes.RIG_DRAWN_YAML
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["heroes"]["chort"]["parts"].remove("body")
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    with pytest.raises(heroes.HeroError, match="parts lacks body"):
        heroes.load(tmp_path, drawn=True)


def test_assets_carry_both_with_their_parts_and_the_tail_pivot(tmp_path):
    out = {h["id"]: h for h in heroes.entries(ROOT, tmp_path, ["chort", "hnidko"], drawn=True)}
    assert out["hnidko"]["parts"] == list(heroes.KIND_PARTS["quadruped"])
    assert out["hnidko"]["rig"]["points"]["tail"]["pivot"] == [150, 236]
    assert "trident" in out["chort"]["parts"]
    assert out["chort"]["rig"].get("holds") is True
    for hero in out.values():
        assert set(hero["views"]) == {"side", "back"}


def test_no_hero_carries_a_raster_face():
    """T70: the photo faces of the чорт and Гнідко read as real public figures (a TikTok strike
    risk); every drawn hero is vectors only."""
    svgs = sorted((ROOT / "art/drawn/heroes").glob("*.svg"))
    assert len(svgs) == 33  # six heroes of his, five of the factory (T80)
    for svg in svgs:
        assert "<image" not in svg.read_text(encoding="utf-8"), svg.name
