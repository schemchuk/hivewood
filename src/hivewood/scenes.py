"""Scenes as images (task T33, assembly consumers part 2).

The seven scenes are drawn in code (`animation/src/scenes/`, T13). The shared renderer
assembly takes a scene as an image file, so `hivewood scenes export` renders each scene id of
`scenes/scenes.yaml` once as the Remotion still `SceneStill` into `assets/scenes/<id>.png`
(committed). The fingerprint of the drawing sources is kept next to them; `problems` names a
scene with no image, and images older than the drawing.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import yaml

SCENES_YAML = Path("scenes/scenes.yaml")
IMAGES = Path("assets/scenes")
FINGERPRINT = IMAGES / "fingerprint"
ANIMATION = Path("animation")
COMPOSITION = "SceneStill"
# What the picture of a scene is made of; a change here means the images are stale.
DRAWING = ("src/scenes", "src/Scene.tsx", "src/SceneStill.tsx", "src/theme.ts")
RIGHTS = ("source", "licence", "commercial", "ai_generated")


class SceneError(Exception):
    pass


def read(root: Path) -> dict[str, Any]:
    return yaml.safe_load((root / SCENES_YAML).read_text(encoding="utf-8"))


def scene_ids(root: Path) -> list[str]:
    return list(read(root)["scenes"])


def image_path(root: Path, scene: str) -> Path:
    return root / IMAGES / f"{scene}.png"


def fingerprint(root: Path) -> str:
    """sha256 over the drawing sources, by their path inside `animation/`."""
    animation = root / ANIMATION
    files: list[Path] = []
    for name in DRAWING:
        path = animation / name
        files += sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]
    h = hashlib.sha256()
    for path in files:
        h.update(path.relative_to(animation).as_posix().encode() + b"\0")
        h.update(path.read_bytes() if path.is_file() else b"<missing>")
        h.update(b"\0")
    return h.hexdigest()


def rights(root: Path) -> dict[str, Any]:
    """The rights every scene image carries (assets/v1 `rights`)."""
    block = read(root).get("rights") or {}
    missing = [key for key in RIGHTS if key not in block]
    if missing:
        raise SceneError(f"{SCENES_YAML}: rights miss {', '.join(missing)}")
    if block["commercial"] is not True:
        raise SceneError(f"{SCENES_YAML}: rights.commercial must be true (assembly refuses false)")
    return {key: block[key] for key in RIGHTS}


def problems(root: Path) -> list[str]:
    """Every reason the exported images do not match the scenes; empty when they do."""
    found = [
        f"{IMAGES / (scene + '.png')}: missing, run `hivewood scenes export`"
        for scene in scene_ids(root)
        if not image_path(root, scene).is_file()
    ]
    stamp = root / FINGERPRINT
    if not stamp.is_file():
        found.append(f"{FINGERPRINT}: missing, run `hivewood scenes export`")
    elif stamp.read_text(encoding="utf-8").strip() != fingerprint(root):
        found.append(
            f"{IMAGES}: the drawing changed after the export, run `hivewood scenes export`"
        )
    return found


def command(scene: str, out: Path) -> list[str]:
    return [
        "npx",
        "--no-install",
        "remotion",
        "still",
        COMPOSITION,
        str(out.resolve()),
        f"--props={json.dumps({'scene': scene})}",
        "--image-format=png",
    ]


def export(root: Path) -> list[Path]:
    """Render every scene to its PNG and write the fingerprint; returns the images."""
    animation = root / ANIMATION
    if not (animation / "node_modules").is_dir():
        raise SceneError(f"{animation}/node_modules missing, run `npm ci` in {animation}")
    rights(root)  # refuse to export images we could not hand over
    (root / IMAGES).mkdir(parents=True, exist_ok=True)
    written = []
    for scene in scene_ids(root):
        out = image_path(root, scene)
        done = subprocess.run(command(scene, out), cwd=animation, capture_output=True, text=True)
        if done.returncode != 0:
            tail = (done.stderr or done.stdout).strip().splitlines()[-5:]
            raise SceneError(f"scene {scene}: remotion still failed: " + " | ".join(tail))
        written.append(out)
    (root / FINGERPRINT).write_text(fingerprint(root) + "\n", encoding="utf-8")
    return written
