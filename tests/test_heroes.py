"""T34: heroes for assembly. characters/rig.yaml is the one rig; rig.json, the SVGs, the cast
and the validator agree with it."""

import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import heroes
from hivewood.assembly import AssemblyError, Capabilities
from hivewood.episode import World, validate

ROOT = Path(__file__).resolve().parent.parent
DRAWS = ("idle", "talking", "point", "shrug", "laugh")


def _copy(tmp_path: Path) -> Path:
    for rel in ("characters", "animation/src/heroes", "scenes", "sounds"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    return tmp_path


def _edit_rig(root: Path, change) -> None:
    path = root / heroes.RIG_YAML
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def test_repo_heroes_are_ready():
    cast = set(World.load(ROOT).heroes)
    assert heroes.problems(ROOT, cast) == []


def test_rig_carries_rights_and_drawn_poses():
    rig = heroes.load(ROOT)
    assert rig.rights["commercial"] is True
    assert rig.rights["ai_generated"] is True
    assert rig.draws == DRAWS
    assert rig.heroes["hryts"].holds is True
    assert all(set(h.poses) <= set(rig.draws) for h in rig.heroes.values())


def test_stale_rig_json_is_named(tmp_path):
    root = _copy(tmp_path)
    _edit_rig(root, lambda d: d["heroes"]["opanas"].update(blink=5))
    assert any("rig.json: differs" in p for p in heroes.problems(root))
    heroes.write(root)
    assert heroes.problems(root) == []


def test_svg_without_a_part_is_named(tmp_path):
    root = _copy(tmp_path)
    svg = root / "animation/src/heroes/chort.svg"
    svg.write_text(svg.read_text(encoding="utf-8").replace('id="mouth-wide"', 'id="x"'), "utf-8")
    assert heroes.problems(root) == [
        "hero chort: animation/src/heroes/chort.svg lacks part ids mouth-wide"
    ]


def test_cast_and_rig_must_name_the_same_heroes(tmp_path):
    root = _copy(tmp_path)
    found = heroes.problems(root, {"opanas", "stepan", "odarka", "hryts", "chort", "baba"})
    assert "hero baba: in the cast but not in characters/rig.yaml" in found
    assert "hero hnidko: in characters/rig.yaml but not in the cast" in found


def test_a_pose_the_adapter_cannot_draw_is_refused(tmp_path):
    root = _copy(tmp_path)
    _edit_rig(root, lambda d: d["heroes"]["stepan"]["poses"].append("dance"))
    with pytest.raises(heroes.HeroError, match="hero stepan: the adapter does not draw dance"):
        heroes.load(root)


def test_validate_refuses_an_action_the_hero_cannot_take(tmp_path):
    root = _copy(tmp_path)
    _edit_rig(root, lambda d: d["heroes"]["hnidko"].update(poses=["idle", "talking"]))
    world = World.load(root)
    episode = yaml.safe_load((ROOT / "episodes/000-sample/episode.yaml").read_text("utf-8"))
    episode["lines"][0].update(who="hnidko", action="laugh")
    errors = validate(episode, world)
    assert any("hero 'hnidko' cannot take pose 'laugh'" in e for e in errors)
    episode["lines"][0]["action"] = "talking"
    assert not any("cannot take pose" in e for e in validate(episode, world))


def test_broken_rig_breaks_the_world(tmp_path):
    root = _copy(tmp_path)
    _edit_rig(root, lambda d: d["heroes"]["odarka"].pop("neck"))
    with pytest.raises(ValueError, match="hero odarka: neck must be"):
        World.load(root)


def test_entries_copy_svgs_next_to_the_yaml(tmp_path):
    base = tmp_path / "out"
    found = heroes.entries(ROOT, base, ["hryts"])
    assert found == [
        {
            "id": "hryts",
            "svg": "heroes/hryts.svg",
            "rig": {
                "viewbox": [300, 400],
                "neck": [150, 162],
                "front": [184, 188],
                "back": [116, 188],
                "blink": 19,
                "holds": True,
            },
            "poses": list(DRAWS),
            "source": "drawn by Claude for Hivewood (animation/src/heroes/)",
            "licence": "own",
            "commercial": True,
            "ai_generated": True,
        }
    ]
    assert (base / "heroes/hryts.svg").read_bytes() == (
        ROOT / "animation/src/heroes/hryts.svg"
    ).read_bytes()


class FakeAssembly:
    def __init__(self, poses=DRAWS, adapter="remotion-2d", fail=None):
        self.caps = Capabilities(adapter, (), (), (), (), tuple(poses))
        self.fail = fail
        self.calls = []

    def capabilities(self):
        return self.caps

    def run(self, *args, timeout=0):
        self.calls.append(args)
        if self.fail:
            raise AssemblyError(self.fail)
        return "ok"


def test_check_with_assembly_writes_a_plan_and_assets(tmp_path):
    root = _copy(tmp_path)
    fake = FakeAssembly()
    assert heroes.check_with_assembly(root, fake) == []
    (args,) = fake.calls
    assert args[0] == "check"
    assets = yaml.safe_load(Path(args[2]).read_text(encoding="utf-8"))
    assert [h["id"] for h in assets["heroes"]] == list(heroes.load(root).heroes)
    assert all((Path(args[2]).parent / h["svg"]).is_file() for h in assets["heroes"])


def test_check_with_assembly_names_its_problems(tmp_path):
    root = _copy(tmp_path)
    fake = FakeAssembly(fail="assembly check: hero 'chort': SVG lacks part ids legs")
    assert heroes.check_with_assembly(root, fake) == [
        "assembly check: hero 'chort': SVG lacks part ids legs"
    ]


def test_adapter_that_draws_less_is_named(tmp_path):
    root = _copy(tmp_path)
    found = heroes.check_with_assembly(root, FakeAssembly(poses=("idle", "talking")))
    assert len(found) == 1 and "assembly has remotion-2d drawing idle, talking" in found[0]
