"""The locations of the drawn style (T42, T47, ADR 009): хата, річка, колодязь, тин (each in four
times of day), шинок, гараж, кузня, ярмарок.

    python3 tools/drawn_locations.py        # Pillow, not `uv run`; writes art/drawn/scenes/<id>/

His pictures (art/reference/scenes/, 1376 x 768) are the art: each is scaled up, cropped to the
1080 px around its centre of interest, set on the 1080 x 1920 canvas, and the sky above and the
ground below are carried on from its own top and bottom (stretched, blurred, feathered into the
picture), so the action sits in the middle two thirds. One layer each, `layer-1-back.svg` (the
picture inside the SVG), and a flattened `still.png`. The хата is made the same way from his
four pictures (it was drawn by hand in four layers until 2026-12-11).
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from hivewood import place_art  # noqa: E402  (the canvas, shared with new places, T85)

REF = ROOT / place_art.REF
OUT = ROOT / "art/drawn/scenes"

TIMES = ("dawn", "morning", "golden-evening", "starry-night")
# scene id -> (picture file, centre of interest as a fraction of the picture's width)
PLACES = {"hata": 0.38, "river": 0.46, "well": 0.30, "fence": 0.5}
# where the open sky is at the top edge of a picture whose roof reaches it
SKY = {"hata": (0.6, 1.0)}
SINGLES = {
    "tavern": ("tavern.jpeg", 0.5),
    "garage": ("garage.jpeg", 0.5),
    "forge": ("forge.jpg", 0.55),
    "fair": ("fair.jpeg", 0.45),
}


def sources() -> dict[str, tuple[Path, float]]:
    found = {}
    for place, centre in PLACES.items():
        for time in TIMES:
            found[f"{place}-{time}"] = (REF / f"{place}-{time}.jpeg", centre)
    for scene, (name, centre) in SINGLES.items():
        found[scene] = (REF / name, centre)
    return found


def write(scene: str, path: Path, centre: float, sky: tuple[float, float] | None = None) -> None:
    title = f"{scene} (his picture, carried on above and below)"
    place_art.write(OUT / scene, path, centre, title, sky)


def fingerprint() -> str:
    h = hashlib.sha256()
    for p in sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "fingerprint"):
        h.update(p.relative_to(OUT).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def main() -> int:
    for scene, (path, centre) in sources().items():
        write(scene, path, centre, SKY.get(scene.split("-")[0]))
        print(scene)
    (OUT / "fingerprint").write_text(fingerprint() + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
