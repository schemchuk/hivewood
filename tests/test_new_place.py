"""A new place drawn by need (his button 2026-12-23, spec F38, T85)."""

import json
import shutil
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from PIL import Image

from hivewood import assets, audio, episode, new_place, scenes, style, writers
from hivewood.build import make
from test_timing import FakeEngine, wav_seconds, write_wav

REPO = Path(__file__).resolve().parents[1]
PILOT = "pilot/900-opanas-u-khati"
SCHEMA = json.loads((REPO / "tests/fixtures/assembly/assets.v1.json").read_text("utf-8"))
MILL = {
    "key": "mill",
    "name": "водяний млин",
    "look": "an old wooden watermill by a quiet pond, a mossy wheel, willows",
    "instead": "river-morning",
}


@pytest.fixture
def root(tmp_path, monkeypatch):
    dirs = ("characters", "scenes", "sounds", "assets", "consent", "animation/src/heroes")
    for sub in (*dirs, "art/drawn", "art/reference/scenes", PILOT):
        shutil.copytree(REPO / sub, tmp_path / sub)
    shutil.copy(REPO / "tests/fixtures/growth.yaml", tmp_path / "growth.yaml")
    (tmp_path / "recordings").mkdir()
    write_wav(tmp_path / "recordings/volodymyr.wav", 0.5)
    write_wav(tmp_path / "recordings/wife.wav", 0.5)
    monkeypatch.setattr(audio, "finish", lambda src, dst, fx: shutil.copy(src, dst))
    monkeypatch.setattr(audio, "duration", wav_seconds)
    style.set_pilot("drawn")
    yield tmp_path
    style.set_pilot(None)


def with_place(root: Path, spec=MILL, scene: str | None = None) -> Path:
    path = root / PILOT / "episode.yaml"
    ep = yaml.safe_load(path.read_text("utf-8"))
    ep["new_place"] = spec
    ep["scene"] = scene or (spec["key"] if isinstance(spec, dict) else "mill")
    path.write_text(yaml.safe_dump(ep, allow_unicode=True, sort_keys=False), "utf-8")
    return path


def painter(calls: list | None = None):
    def engine(prompt: str, style: list[Path], out: Path) -> Path:
        if calls is not None:
            calls.append((prompt, style))
        Image.new("RGB", (1344, 768), (120, 160, 90)).save(out)
        return out

    return engine


def broken(prompt: str, style: list[Path], out: Path) -> Path:
    raise RuntimeError("out of memory")


def problems(root: Path, path: Path) -> list[str]:
    return episode.validate(yaml.safe_load(path.read_text("utf-8")), episode.World.load(root))


def test_a_script_with_a_new_place_is_valid_before_it_is_drawn(root):
    assert problems(root, with_place(root)) == []


def test_a_fake_engine_draws_the_place_into_the_list_and_the_art(root):
    path, calls = with_place(root), []
    said = new_place.draw(root, path, painter(calls))
    assert said.startswith("🆕 нове місце: водяний млин (mill)")
    assert new_place.note(root, "900-opanas-u-khati") == said
    ((prompt, refs),) = calls
    assert prompt.startswith("an old wooden watermill") and "no text" in prompt
    assert refs and all(p.is_file() and p.parent.name == "scenes" for p in refs)
    assert scenes.scene_names(root, drawn=True)["mill"] == "водяний млин"
    folder = root / scenes.DRAWN_DIR / "mill"
    assert Image.open(folder / "still.png").size == (1080, 1920)
    assert (folder / "layer-1-back.svg").read_text("utf-8").startswith("<svg")
    assert scenes.drawn_problems(root) == []  # listed, whole, fingerprint written anew
    assert new_place.drawn_block(root)["mill"]["since"] == "900-opanas-u-khati"
    assert problems(root, path) == []  # its own episode still holds new_place
    assert set(map(str, new_place.paths(root))) >= {str(folder / "still.png")}
    # a second build draws nothing again
    assert new_place.draw(root, path, broken) == ""


def test_the_drawn_place_reaches_assets_with_its_own_rights(root):
    path = with_place(root)
    new_place.draw(root, path, painter())
    out = root / "work" / "900-opanas-u-khati" / "voices"
    ep = yaml.safe_load(path.read_text("utf-8"))
    from hivewood.voices import load_voices, voice_episode

    voice_episode(ep, load_voices(root), out, root, FakeEngine(1.0), log=lambda m: 0)
    yaml_path, _ = assets.write(root, path.parent, None, style_override="drawn")
    doc = yaml.safe_load(yaml_path.read_text("utf-8"))
    Draft202012Validator(SCHEMA).validate(doc)
    (scene,) = doc["scenes"]
    assert scene["id"] == "mill" and "Stable Diffusion 1.5" in scene["source"]
    assert scene["commercial"] is True and scene["ai_generated"] is True
    assert (yaml_path.parent / scene["image"]).is_file()
    # every other place keeps his pictures' rights
    assert "redrawn" in scenes.rights(root, drawn=True, scene="apiary")["source"]


def test_a_failing_engine_falls_back_to_the_listed_place(root):
    path = with_place(root)
    said = new_place.draw(root, path, broken)
    assert said.startswith("⚠️ нове місце «водяний млин» не намалювалось (RuntimeError")
    ep = yaml.safe_load(path.read_text("utf-8"))
    assert ep["scene"] == "river-morning" and "new_place" not in ep
    assert "mill" not in scenes.scene_names(root, drawn=True)
    assert not (root / scenes.DRAWN_DIR / "mill").exists()
    assert problems(root, path) == []


def test_make_draws_first_and_falls_back_without_a_stop(root):
    path = with_place(root)
    seen = []

    def own(episode_path: Path, root_: Path) -> None:
        seen.append(yaml.safe_load((episode_path / "episode.yaml").read_text("utf-8"))["scene"])

    make(root, path.parent, "own", own=own, place_engine=broken)
    assert seen == ["river-morning"]


def test_two_new_places_are_refused(root):
    found = problems(root, with_place(root, [MILL, MILL | {"key": "church"}]))
    assert "new_place: at most one new place per reel (F38)" in found


@pytest.mark.parametrize(
    ("spec", "scene", "said"),
    [
        (MILL | {"key": "apiary"}, "apiary", "is a place of the list already"),
        (MILL, "hata-morning", "scene must be the new place 'mill'"),
        (MILL | {"instead": "moon"}, None, "instead 'moon' is not a place of the list"),
        (MILL | {"look": "старий млин"}, None, "look must be in English"),
        (MILL | {"key": "Млин"}, None, "must be a short latin slug"),
        ({"key": "mill"}, None, "missing name, look, instead"),
    ],
)
def test_a_wrong_new_place_is_refused(root, spec, scene, said):
    found = problems(root, with_place(root, spec, scene))
    assert any(said in p for p in found), found


def test_a_new_place_needs_the_drawn_style(root):
    style.set_pilot(None)
    data = {"id": "x", "scene": "mill", "new_place": MILL}
    assert new_place.problems(data, {}, {}, style=False) == [
        "new_place: a new place is drawn only in the drawn style"
    ]


def test_the_list_keeps_its_comments_and_order(root):
    file = root / scenes.SCENES_DRAWN_YAML
    before = file.read_text("utf-8")
    new_place.draw(root, with_place(root), painter())
    after = file.read_text("utf-8")
    comments = [ln for ln in before.splitlines() if ln.startswith("#")]
    assert all(c in after for c in comments)
    assert list(yaml.safe_load(after)["scenes"])[-2:] == ["den", "mill"]
    assert after.index("  mill: водяний млин") < after.index("\nrights:")
    # a second place goes under the first, the blocks at the end stay one each
    text = new_place.listed_with(after, "church", "церква", {"look": "a church", "since": "y"})
    data = yaml.safe_load(text)
    assert list(data["new_places"]) == ["mill", "church"] and text.count("new_places:") == 1


def test_the_instead_place_rotates_like_any_scene(root):
    for n, scene in enumerate(("river-dawn", "fence-morning"), start=1):
        path = root / "episodes" / f"00{n}-x" / "episode.yaml"
        path.parent.mkdir(parents=True)
        path.write_text(yaml.safe_dump({"id": f"00{n}-x", "scene": scene}), "utf-8")
    (found,) = writers._instead(root, {"id": "003-x", "scene": "mill", "new_place": MILL})
    assert found.startswith("new_place: instead: scene: river-morning is the place of episode")


def test_the_answer_schemas_offer_a_new_place():
    for name in ("script", "rework"):
        schema = json.loads((REPO / f"prompts/{name}.schema.json").read_text(encoding="utf-8"))
        props = schema["properties"]["new_place"]
        assert props["properties"]["key"]["pattern"] == new_place.KEY.pattern
        assert props["required"] == list(new_place.FIELDS)
        assert props["properties"]["look"]["maxLength"] == new_place.LOOK_MAX


def test_the_writer_is_told_of_new_places_in_the_drawn_style():
    assert "`instead`" in new_place.prompt_block() and "one `new_place`" in new_place.prompt_block()


def test_our_own_render_gets_the_new_places_layers(root, tmp_path):
    from hivewood import render
    from test_render import make_root

    new_place.draw(root, with_place(root), painter())
    (tmp_path / "reel").mkdir()
    reel, timeline = make_root(tmp_path / "reel")
    for rel in ("scenes", "art/drawn/scenes"):
        shutil.copytree(root / rel, reel / rel)
    timeline["scene"] = "mill"
    props_path, public = render.stage(reel, timeline, style.Style(heroes="classic", scenes="drawn"))
    props = json.loads(props_path.read_text("utf-8"))
    assert props["scene_layers"] == ["place-mill-layer-1-back.svg"]
    assert (public / "place-mill-layer-1-back.svg").read_text("utf-8").startswith("<svg")
    # a place imported by animation/src takes no layers from the props
    timeline["scene"] = "apiary"
    props_path, _ = render.stage(reel, timeline, style.Style(heroes="classic", scenes="drawn"))
    assert "scene_layers" not in json.loads(props_path.read_text("utf-8"))


def test_a_failure_after_the_list_was_written_leaves_it_as_it_was(root, monkeypatch):
    listing = (root / scenes.SCENES_DRAWN_YAML).read_bytes()
    stamp = (root / scenes.DRAWN_FINGERPRINT).read_bytes()

    def no_stamp(root_):
        raise OSError("disk full")

    monkeypatch.setattr(scenes, "drawn_fingerprint", no_stamp)
    path = with_place(root)
    assert new_place.draw(root, path, painter()).startswith("⚠️")
    assert (root / scenes.SCENES_DRAWN_YAML).read_bytes() == listing
    assert (root / scenes.DRAWN_FINGERPRINT).read_bytes() == stamp
    assert not (root / scenes.DRAWN_DIR / "mill").exists()


def test_a_new_place_without_its_key_falls_back_instead_of_stopping(root):
    path = with_place(root, {"name": "млин", "instead": "river-morning"}, scene="mill")
    assert new_place.draw(root, path, painter()).startswith("⚠️ нове місце «млин»")
    assert yaml.safe_load(path.read_text("utf-8"))["scene"] == "river-morning"
