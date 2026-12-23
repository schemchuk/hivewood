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
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import yaml

SCENES_YAML = Path("scenes/scenes.yaml")
SCENES_DRAWN_YAML = Path("scenes/scenes.drawn.yaml")
DRAWN_DIR = Path("art/drawn/scenes")
DRAWN_FINGERPRINT = DRAWN_DIR / "fingerprint"
IMAGES = Path("assets/scenes")
FINGERPRINT = IMAGES / "fingerprint"
ANIMATION = Path("animation")
COMPOSITION = "SceneStill"
# What the picture of a scene is made of; a change here means the images are stale.
DRAWING = ("src/scenes", "src/Scene.tsx", "src/SceneStill.tsx", "src/theme.ts")
RIGHTS = ("source", "licence", "commercial", "ai_generated")
LAYER = re.compile(r"layer-\d+-.+\.svg")  # a drawn scene's layer, far (1) to near


class SceneError(Exception):
    pass


def read(root: Path) -> dict[str, Any]:
    return yaml.safe_load((root / SCENES_YAML).read_text(encoding="utf-8"))


def scene_ids(root: Path) -> list[str]:
    return list(read(root)["scenes"])


def read_drawn(root: Path) -> dict[str, Any]:
    """`scenes/scenes.drawn.yaml` (T42): the scene ids of the drawn style, with their rights."""
    try:
        data = yaml.safe_load((root / SCENES_DRAWN_YAML).read_text(encoding="utf-8"))
    except OSError as e:
        raise SceneError(f"{SCENES_DRAWN_YAML}: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), dict):
        raise SceneError(f"{SCENES_DRAWN_YAML}: expected a mapping with `scenes`")
    return data


def scene_names(root: Path, drawn: bool = False) -> dict[str, str]:
    """Scene id -> its name in the show, for the active style."""
    block = read_drawn(root) if drawn else read(root)
    return dict(block["scenes"])


def drawn_fingerprint(root: Path) -> str:
    """sha256 over every drawn scene's layers and still, by their path."""
    base = root / DRAWN_DIR
    h = hashlib.sha256()
    for path in sorted(p for p in base.rglob("*") if p.is_file() and p.name != "fingerprint"):
        h.update(path.relative_to(base).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return h.hexdigest()


def drawn_problems(root: Path) -> list[str]:
    """Every reason the drawn scenes are not whole: an id without its layers or still, a folder
    without an id, missing rights, or art changed after its fingerprint (T42)."""
    try:
        data = read_drawn(root)
    except SceneError as e:
        return [str(e)]
    found = []
    missing = [k for k in RIGHTS if k not in (data.get("rights") or {})]
    if missing:
        found.append(f"{SCENES_DRAWN_YAML}: rights miss {', '.join(missing)}")
    for scene, own in (data.get("rights_by_scene") or {}).items():
        gaps = [k for k in RIGHTS if k not in (own or {})]
        if gaps:
            found.append(f"{SCENES_DRAWN_YAML}: rights_by_scene {scene} miss {', '.join(gaps)}")
    ids = set(data["scenes"])
    for scene in sorted(ids):
        folder = root / DRAWN_DIR / scene
        # his places have one layer, `layer-1-back`; the factory's (T80) several, far to near
        layers = list(folder.glob("layer-*.svg"))
        found += [
            f"scene {scene}: {DRAWN_DIR / scene / p.name} is not named layer-<n>-<name>.svg"
            for p in layers
            if not LAYER.fullmatch(p.name)
        ]
        if not layers:
            found.append(f"scene {scene}: {DRAWN_DIR / scene} has no layer-<n>-*.svg")
        if not (folder / "still.png").is_file():
            found.append(f"scene {scene}: {DRAWN_DIR / scene / 'still.png'} is missing")
    base = root / DRAWN_DIR
    for folder in sorted(base.iterdir()) if base.is_dir() else []:
        if folder.is_dir() and folder.name not in ids:
            found.append(f"{DRAWN_DIR / folder.name}: not listed in {SCENES_DRAWN_YAML}")
    stamp = root / DRAWN_FINGERPRINT
    if not stamp.is_file():
        found.append(f"{DRAWN_FINGERPRINT}: missing, run `python3 tools/drawn_locations.py`")
    elif stamp.read_text(encoding="utf-8").strip() != drawn_fingerprint(root):
        found.append(f"{DRAWN_DIR}: the art changed after its fingerprint, run the drawing tool")
    return found


def drawn_entry(root: Path, base: Path, scene: str) -> dict[str, Any]:
    """A drawn scene for assets/v1.5: its still and its layers far to near, copied to
    `base/scenes/` (assembly reads only files inside the yaml's folder). Equal depth steps."""
    folder = root / DRAWN_DIR / scene
    still = folder / "still.png"
    layers = sorted(folder.glob("layer-*.svg"), key=lambda p: int(p.name.split("-")[1]))
    if not still.is_file() or not layers:
        raise SceneError(f"scene {scene}: {DRAWN_DIR / scene} lacks still.png or layer-<n>-*.svg")
    out = base / "scenes" / scene
    out.mkdir(parents=True, exist_ok=True)
    for path in (still, *layers):
        shutil.copyfile(path, out / path.name)
    return {
        "id": scene,
        "image": f"scenes/{scene}/{still.name}",
        "layers": [{"image": f"scenes/{scene}/{p.name}"} for p in layers],
    } | rights(root, drawn=True, scene=scene)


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


def rights(root: Path, drawn: bool = False, scene: str | None = None) -> dict[str, Any]:
    """The rights every scene image carries (assets/v1 `rights`); a drawn place drawn by need
    (T85) has its own, under `rights_by_scene`."""
    file = SCENES_DRAWN_YAML if drawn else SCENES_YAML
    data = read_drawn(root) if drawn else read(root)
    block = (data.get("rights_by_scene") or {}).get(scene) or data.get("rights") or {}
    missing = [key for key in RIGHTS if key not in block]
    if missing:
        raise SceneError(f"{file}: rights miss {', '.join(missing)}")
    if block["commercial"] is not True:
        raise SceneError(f"{file}: rights.commercial must be true (assembly refuses false)")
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
