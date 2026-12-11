"""T55: a held part and a part with its own movement, from `characters/rig.drawn.yaml` into
`assets.yaml` (assets/v1.5 `rig.points[part].parent` and `.own`) and into the own render's json."""

import json
import shutil
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from hivewood import heroes

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "tests/fixtures/assembly/assets.v1.json").read_text("utf-8"))


@pytest.fixture(scope="module")
def rig():
    return heroes.load(ROOT, drawn=True)


def _copy(tmp_path: Path) -> Path:
    for rel in ("characters", "animation/src/heroes", "art/drawn", "scenes", "sounds"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    return tmp_path


def _edit(root: Path, change) -> None:
    path = root / heroes.RIG_DRAWN_YAML
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _entries(root: Path, tmp_path: Path) -> dict:
    out = tmp_path / "out"
    return {h["id"]: h for h in heroes.entries(root, out, ["chort", "hnidko", "opanas"], True)}


def test_the_trident_follows_the_back_hand_and_both_tails_swish(tmp_path):
    out = _entries(ROOT, tmp_path)
    chort = out["chort"]["rig"]["points"]
    assert chort["trident"] == {"parent": "arm-back"}
    assert chort["tail"] == {"pivot": [156, 272], "own": "swish"}
    assert out["hnidko"]["rig"]["points"]["tail"] == {"pivot": [150, 236], "own": "swish"}
    assert "swish" in out["chort"]["moves"] and "swish" in out["hnidko"]["moves"]
    assert "swish" not in out["chort"]["poses"]  # an own movement is not a pose of the hero
    assert "tail" not in out["opanas"]["rig"]["points"]


def test_every_view_swishes_the_tail_and_holds_the_trident(tmp_path):
    out = _entries(ROOT, tmp_path)
    for who in ("chort", "hnidko"):
        for name, view in out[who]["views"].items():
            assert view["rig"]["points"]["tail"]["own"] == "swish", (who, name)
            assert "swish" in view["moves"] and "walk" in view["moves"], (who, name)
    for view in out["chort"]["views"].values():
        assert view["rig"]["points"]["trident"] == {"parent": "arm-back"}


def test_the_assets_hold_against_assembly_schema(tmp_path):
    out = _entries(ROOT, tmp_path)
    doc = {
        "contract": "assets/v1.5",
        "project": "hivewood",
        "profiles": {"9:16": {"aspect": "9:16", "width": 1080, "height": 1920, "fps": 30}},
        "heroes": list(out.values()),
    }
    Draft202012Validator(SCHEMA).validate(doc)


def test_the_own_render_reads_the_same_links_and_cycles(rig):
    data = json.loads((ROOT / heroes.RIG_DRAWN_JSON).read_text("utf-8"))["heroes"]
    assert data["chort"]["links"] == {"tail": {"own": "swish"}, "trident": {"parent": "arm-back"}}
    assert data["hnidko"]["cycles"]["swish"] == rig.heroes["hnidko"].cycles["swish"]
    assert data["chort"]["views"]["side"]["links"]["tail"] == {"own": "swish"}


def test_changing_the_swish_changes_the_output(tmp_path):
    root = _copy(tmp_path / "repo")
    _edit(root, lambda d: d["heroes"]["hnidko"]["cycles"]["swish"].update(cycle=60))
    assert _entries(root, tmp_path)["hnidko"]["moves"]["swish"]["cycle"] == 60


@pytest.mark.parametrize(
    ("who", "change", "match"),
    [
        (
            "chort",
            lambda h: h["points"]["trident"].update(parent="wing"),
            "points.trident.parent is not another part",
        ),
        (
            "chort",
            lambda h: h["points"]["tail"].update(own="wag"),
            "points.tail.own is not an own movement",
        ),
        (
            "chort",
            lambda h: h["points"]["tail"].pop("pivot"),
            "points.tail.own needs points.tail.pivot",
        ),
        (
            "chort",
            lambda h: h["points"]["tail"].update(extra=1),
            "points.tail is .pivot, parent, own.",
        ),
        (
            "chort",
            lambda h: h["points"]["tail"].pop("own"),
            "cycles.swish is no part's own movement",
        ),
        (
            "chort",
            lambda h: h["cycles"].pop("swish"),
            "points name own 'swish' but cycles has no swish",
        ),
        (
            "chort",
            lambda h: h["cycles"]["swish"].update(
                phases=[{"tail": 3, "head": 1}, {"tail": -3, "head": 1}]
            ),
            "phases.0.: head cannot turn here",
        ),
        (
            "chort",
            lambda h: h["points"].update(trident={"pivot": [1, 2], "own": "swish"}),
            "does not turn 'trident'",
        ),
        (
            "chort",
            lambda h: h["views"]["side"]["points"]["tail"].pop("own"),
            "cycles.swish is no part's own movement",
        ),
    ],
)
def test_a_bad_link_fails_by_name(tmp_path, who, change, match):
    root = _copy(tmp_path)
    _edit(root, lambda d: change(d["heroes"][who]))
    with pytest.raises(heroes.HeroError, match=match):
        heroes.load(root, drawn=True)


def test_the_drawn_script_walks_only_who_comes_and_goes():
    from hivewood import beats

    told = beats.context("шинок", True)
    assert "walk" in told and "Ніколи всі разом" in told and "кожен виходить у кадр" not in told
    assert beats.context("шинок") == (
        "Плітківці, українське село. Місце: шинок. Мультфільм 2D, вертикальне відео."
    )


def test_a_hero_the_script_moves_but_the_plan_never_walks_is_named():
    from hivewood import assets

    def shot(sid, who, moves):
        return {"id": sid, "frame": [{"who": who, "where": "center"}], "moves": moves}

    plan = {
        "shots": [
            shot("s1", "chort", [{"who": "chort", "move": "walk", "from": "left", "to": "center"}]),
            shot("s2", "hnidko", []),
            shot("s3", "odarka", [{"who": "odarka", "move": "walk"}]),  # on the spot
        ]
    }
    assert assets.unwalked(plan, ["chort", "odarka"]) == ["odarka"]
    assert assets.unwalked(plan, []) == []  # standing heroes are meant to stand (T58)
    assert [a["to"] for a in assets.plan_acts(plan) if "to" in a] == ["center"]
