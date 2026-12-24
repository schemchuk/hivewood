"""Places rotate (his button 2026-12-23, spec F38, T84)."""

import datetime as dt
import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import places
from hivewood.cli import main

REPO = Path(__file__).resolve().parent.parent


def made(root: Path, *scenes: str, **extra) -> None:
    for n, scene in enumerate(scenes, start=1):
        path = root / "episodes" / f"{n:03}-x" / "episode.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump({"id": f"{n:03}-x", "scene": scene} | extra), "utf-8")


@pytest.mark.parametrize(
    ("a", "b", "same"),
    [
        ("hata-dawn", "hata-golden-evening", True),
        ("hut", "hata-starry-night", True),
        ("river-morning", "river", True),
        ("apiary", "pylyp-hut", False),
        ("fence-dawn", "well-dawn", False),
    ],
)
def test_a_time_of_day_is_the_same_place(a, b, same):
    assert (places.place(a) == places.place(b)) is same


def test_a_script_at_a_place_of_the_two_before_goes_back(tmp_path):
    made(tmp_path, "fence-morning", "hata-golden-evening")
    (problem,) = places.problems(tmp_path, {"id": "003-x", "scene": "hata-dawn"})
    assert "place of episode 002-x (hata-golden-evening)" in problem
    assert places.problems(tmp_path, {"id": "003-x", "scene": "fence-dawn"})  # two before
    assert places.problems(tmp_path, {"id": "003-x", "scene": "apiary"}) == []


def test_three_before_is_free_and_later_episodes_do_not_count(tmp_path):
    made(tmp_path, "fence", "well", "river", "fence")
    assert places.problems(tmp_path, {"id": "004-x", "scene": "fence"}) == []
    assert places.before(tmp_path, "003-x") == [("001-x", "fence"), ("002-x", "well")]


def test_the_sample_and_the_sunday_episode_do_not_count(tmp_path):
    made(tmp_path, "fence")
    sample = tmp_path / "episodes" / "000-sample" / "episode.yaml"
    sample.parent.mkdir()
    sample.write_text(yaml.safe_dump({"scene": "well"}), "utf-8")
    long = tmp_path / "episodes" / "002-x" / "episode.yaml"
    long.parent.mkdir()
    long.write_text(yaml.safe_dump({"scene": "river", "format": "long"}), "utf-8")
    assert places.before(tmp_path, "003-x") == [("001-x", "fence")]


def test_the_note_names_the_places_taken(tmp_path):
    assert places.note(tmp_path, "001-x") == ""
    made(tmp_path, "hata-dawn", "river-morning")
    note = places.note(tmp_path, "003-x")
    assert "002-x at `river-morning`" in note and "`hata`, `river`" in note


@pytest.mark.shipped_style
def test_validate_checks_episodes_from_the_rule_on(tmp_path, capsys):
    """`hata-dawn` after `hata-golden-evening` goes back; released reels are not re-checked."""
    for part in ("characters", "scenes", "sounds", "episodes"):
        shutil.copytree(REPO / part, tmp_path / part)
    shutil.copy(REPO / "tests/fixtures/growth.yaml", tmp_path / "growth.yaml")
    (tmp_path / "art").symlink_to(REPO / "art")  # the drawn style reads its art
    for later in (tmp_path / "episodes").glob("*"):  # the real 026 and on came after this test
        if later.name[:3].isdigit() and later.name > "026":
            shutil.rmtree(later)
    old = tmp_path / "episodes" / "025-20261223"
    assert main(["validate", str(old), "--root", str(tmp_path)]) == 0  # 023-025 in the хата
    episode = yaml.safe_load((old / "episode.yaml").read_text(encoding="utf-8"))
    new = tmp_path / "episodes" / "026-20261224"
    new.mkdir()
    for scene, want in (("hata-dawn", 1), ("river-morning", 0)):
        doc = episode | {"id": new.name, "date": dt.date(2026, 12, 24), "scene": scene}
        (new / "episode.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True), "utf-8")
        assert main(["validate", str(new), "--root", str(tmp_path)]) == want
    assert "place of episode 025-20261223" in capsys.readouterr().err
