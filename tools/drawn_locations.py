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

import base64
import hashlib
import io
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "art/reference/scenes"
OUT = ROOT / "art/drawn/scenes"
W, H = 1080, 1920
BAND_TOP, BAND_H = 560, 1100  # where his picture sits on the canvas (feet of the heroes: y = 1360)
FEATHER = 90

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


def carry(edge: Image.Image, rows: int) -> Image.Image:
    """The edge strip of the picture as a smooth wash of its colours, `rows` tall."""
    row = edge.resize((W // 120, 1), Image.BOX)
    return row.resize((W, rows), Image.BICUBIC)


def compose(path: Path, centre: float, sky: tuple[float, float] | None = None) -> Image.Image:
    pic = Image.open(path).convert("RGB")
    scale = BAND_H / pic.height
    pic = pic.resize((round(pic.width * scale), BAND_H), Image.LANCZOS)
    left = min(max(round(centre * pic.width - W / 2), 0), pic.width - W)
    band = pic.crop((left, 0, left + W, BAND_H))
    canvas = Image.new("RGB", (W, H))
    # above and below, the picture's own edge stretched and blurred carries it on
    up = BAND_TOP + FEATHER
    down = H - BAND_TOP - BAND_H + FEATHER
    if sky:  # the roof reaches the top edge: the sky above comes from the open part of the sky
        strip = band.crop((round(sky[0] * W), 0, round(sky[1] * W), 50))
        top = strip.resize((1, 1), Image.BOX).resize((W, up))
    else:
        top = carry(band.crop((0, 0, W, 50)), up)
    bottom = carry(band.crop((0, BAND_H - 50, W, BAND_H)), down)
    canvas.paste(top, (0, 0))
    canvas.paste(bottom, (0, BAND_TOP + BAND_H - FEATHER))
    # the picture is feathered into the carried-on colour at its top and bottom edge
    mask = Image.new("L", (W, BAND_H), 255)
    px = mask.load()
    for y in range(FEATHER):
        v = round(255 * y / FEATHER)
        for x in range(W):
            px[x, y] = v
            px[x, BAND_H - 1 - y] = v
    canvas.paste(band, (0, BAND_TOP), mask)
    return canvas


def write(scene: str, path: Path, centre: float, sky: tuple[float, float] | None = None) -> None:
    folder = OUT / scene
    folder.mkdir(parents=True, exist_ok=True)
    im = compose(path, centre, sky)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=86, optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    (folder / "layer-1-back.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n'
        f"<title>{scene} (his picture, carried on above and below)</title>\n"
        f'<image width="{W}" height="{H}" href="data:image/jpeg;base64,{data}"/>\n</svg>\n',
        encoding="utf-8",
    )
    im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(
        folder / "still.png", optimize=True
    )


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
