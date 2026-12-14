"""T39: the style switch (ADR 008) and the reference art's rights."""

import shutil
from pathlib import Path

import pytest
import yaml

from hivewood import style
from hivewood.cli import main
from hivewood.episode import validate_path

REPO = Path(__file__).resolve().parents[1]
EP = "episodes/000-sample"


@pytest.fixture
def root(tmp_path):
    for sub in ("characters", "scenes", "sounds", "animation/src/heroes", EP):
        shutil.copytree(REPO / sub, tmp_path / sub)
    shutil.copy(REPO / "tests/fixtures/growth.yaml", tmp_path / "growth.yaml")
    return tmp_path


def set_style(root: Path, text: str) -> None:
    (root / style.STYLE_YAML).write_text(text, encoding="utf-8")


def add_drawn_art(root: Path) -> None:
    (root / "art/drawn/heroes").mkdir(parents=True)
    (root / "art/drawn/heroes/opanas.svg").write_text("<svg/>")
    shutil.copytree(REPO / "art/drawn/scenes", root / "art/drawn/scenes")
    (root / style.DRAWN_RIG).write_text("heroes: {}\n")


@pytest.mark.shipped_style
def test_the_shipped_switch_is_drawn_for_both():
    """T49: the daily release is drawn; going back is one word in the file."""
    assert style.load(REPO) == style.Style("drawn", "drawn")
    style.require(REPO)  # the art it names is all there


def test_a_missing_file_means_classic(root):
    (root / style.STYLE_YAML).unlink(missing_ok=True)
    assert style.load(root) == style.Style("classic", "classic")
    assert style.require(root) == style.Style()


@pytest.mark.parametrize("heroes", style.STYLES)
@pytest.mark.parametrize("scenes", style.STYLES)
def test_each_value_is_read_on_its_own(root, heroes, scenes):
    set_style(root, f"heroes: {heroes}\nscenes: {scenes}\n")
    assert style.load(root) == style.Style(heroes, scenes)


def test_a_key_left_out_is_classic(root):
    set_style(root, "heroes: drawn\n")
    assert style.load(root) == style.Style("drawn", "classic")


def test_a_wrong_value_or_key_is_refused_by_name(root):
    set_style(root, "heroes: cartoon\n")
    with pytest.raises(style.StyleError, match="heroes is 'cartoon'"):
        style.load(root)
    set_style(root, "heros: drawn\n")
    with pytest.raises(style.StyleError, match="unknown key heros"):
        style.load(root)
    set_style(root, "- drawn\n")
    with pytest.raises(style.StyleError, match="must be a mapping"):
        style.load(root)


def test_the_override_replaces_both_and_must_be_known(root):
    assert style.load(root, "drawn") == style.Style("drawn", "drawn")
    with pytest.raises(style.StyleError, match="must be one of"):
        style.load(root, "neon")


def test_drawn_with_no_drawn_art_fails_by_name(root):
    (root / style.DRAWN_RIG).unlink(missing_ok=True)  # the repo ships Опанас's rig since T40
    set_style(root, "heroes: drawn\nscenes: drawn\n")
    with pytest.raises(style.StyleError) as e:
        style.require(root)
    text = str(e.value)
    assert "art/drawn/heroes has no SVG" in text
    assert "characters/rig.drawn.yaml is missing" in text
    assert "art/drawn/scenes has no scene layers" in text


def test_drawn_with_its_art_passes(root):
    add_drawn_art(root)
    assert style.require(root, "drawn") == style.Style("drawn", "drawn")


def test_validate_reads_the_switch_on_every_run(root):
    assert validate_path(root / EP, root) == []
    set_style(root, "heroes: nope\n")
    assert any("heroes is 'nope'" in e for e in validate_path(root / EP, root))
    set_style(root, "scenes: drawn\n")
    assert any("art/drawn/scenes" in e for e in validate_path(root / EP, root))


def test_assets_and_render_refuse_drawn_without_art(root):
    from hivewood import assets
    from hivewood.render import RenderError, run

    with pytest.raises(assets.AssetsError, match="art/drawn/heroes has no SVG"):
        assets.build(root, root / EP, style_override="drawn")
    with pytest.raises(RenderError, match="art/drawn/heroes has no SVG"):
        run(root / EP, root, style_override="drawn")


def test_build_style_drawn_fails_by_name_before_any_stage(root, capsys):
    code = main(["build", str(root / EP), "--root", str(root), "--style", "drawn"])
    assert code == 1
    assert "art/drawn/heroes has no SVG" in capsys.readouterr().err


# --- reference art and its rights (F29) ---------------------------------------------------


def reference_files() -> set[str]:
    ref = REPO / "art/reference"
    return {
        p.relative_to(ref).as_posix()
        for p in ref.rglob("*")
        if p.is_file() and p.name != "rights.yaml"
    }


def test_rights_cover_every_reference_file_and_nothing_else():
    data = yaml.safe_load((REPO / "art/reference/rights.yaml").read_text("utf-8"))
    assert set(data["files"]) == reference_files()
    assert len(data["files"]) == 26  # six sheets and twenty pictures
    assert data["rights"]["ai_generated"] is True
    assert data["rights"]["commercial"] is True


def test_every_hero_has_a_sheet_and_every_drawn_scene_id_a_picture():
    files = reference_files()
    for hero in ("opanas", "stepan", "odarka", "hryts", "chort", "hnidko"):
        assert f"heroes/{hero}.jpg" in files
    times = ("dawn", "morning", "golden-evening", "starry-night")
    stems = {Path(f).stem for f in files if f.startswith("scenes/")}
    for place in ("hata", "river", "well", "fence"):
        assert {f"{place}-{t}" for t in times} <= stems
    assert {"tavern", "garage", "forge", "fair"} <= stems


def test_the_style_page_names_what_the_art_tasks_need():
    page = (REPO / "docs/art/drawn-style.md").read_text("utf-8")
    for word in (
        "300 x 400",
        "hip",
        "knee",
        "neck",
        "leg-front",
        "leg-back",
        "layer-",
        "dawn",
        "morning",
        "golden-evening",
        "starry-night",
        "palette",
    ):
        assert word in page, word
