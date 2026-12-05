"""T13: every scene an episode may name is drawn, and every drawing is listed."""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_scenes_yaml_matches_the_drawings():
    text = (ROOT / "scenes/scenes.yaml").read_text(encoding="utf-8")
    listed = set(yaml.safe_load(text)["scenes"])
    index = (ROOT / "animation/src/scenes/index.ts").read_text(encoding="utf-8")
    block = index.split("SCENES: Record<string, React.FC> = {", 1)[1].split("};", 1)[0]
    drawn = set(re.findall(r"^\s*(\w+):", block, re.M))
    assert listed == drawn


# T33: every scene exported as a still image for assembly, and not older than its drawing.


def test_every_scene_has_a_fresh_image():
    from hivewood.scenes import problems

    assert problems(ROOT) == []


def test_scene_images_carry_rights():
    from hivewood.scenes import rights

    block = rights(ROOT)
    assert block["commercial"] is True
    assert block["ai_generated"] is True


def _copy_world(tmp_path: Path) -> Path:
    import shutil

    for rel in ("scenes", "assets/scenes", "animation/src"):
        shutil.copytree(ROOT / rel, tmp_path / rel)
    return tmp_path


def test_a_missing_image_is_named(tmp_path):
    from hivewood.scenes import problems

    root = _copy_world(tmp_path)
    (root / "assets/scenes/well.png").unlink()
    assert problems(root) == ["assets/scenes/well.png: missing, run `hivewood scenes export`"]


def test_a_changed_drawing_makes_the_images_stale(tmp_path):
    from hivewood.scenes import problems

    root = _copy_world(tmp_path)
    with (root / "animation/src/scenes/outdoor.tsx").open("a", encoding="utf-8") as f:
        f.write("\n// a new stroke\n")
    assert problems(root) == [
        "assets/scenes: the drawing changed after the export, run `hivewood scenes export`"
    ]


def test_rights_without_commercial_use_are_refused(tmp_path):
    import pytest

    from hivewood.scenes import SceneError, rights

    root = _copy_world(tmp_path)
    path = root / "scenes/scenes.yaml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("commercial: true", "commercial: false")
    )
    with pytest.raises(SceneError, match="commercial"):
        rights(root)


def test_export_asks_remotion_for_one_still_per_scene(tmp_path, monkeypatch):
    import subprocess

    from hivewood import scenes

    root = _copy_world(tmp_path)
    (root / "animation/node_modules").mkdir()
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        Path(cmd[5]).write_bytes(b"png")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(scenes.subprocess, "run", fake_run)
    written = scenes.export(root)
    assert [p.stem for p in written] == scenes.scene_ids(root)
    assert calls[0][3:5] == ["still", "SceneStill"]
    assert calls[0][6] == '--props={"scene": "hut"}'
    assert scenes.problems(root) == []


def test_a_failing_still_names_the_scene(tmp_path, monkeypatch):
    import subprocess

    import pytest

    from hivewood import scenes

    root = _copy_world(tmp_path)
    (root / "animation/node_modules").mkdir()
    monkeypatch.setattr(
        scenes.subprocess,
        "run",
        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, "", "boom"),
    )
    with pytest.raises(scenes.SceneError, match="scene hut: remotion still failed: boom"):
        scenes.export(root)
