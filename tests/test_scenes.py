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
