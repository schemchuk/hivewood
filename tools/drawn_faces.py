"""Faces cut straight from his character sheets (art/reference/heroes/*.jpg) and set on the
drawn heroes of T45 and T46: the background removed, the crop embedded in the SVG as a data URI so
the hero SVG stays one file. Used by `tools/drawn_creatures.py`."""

from __future__ import annotations

import base64
import io
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "art/reference/heroes"
SCALE = 2  # the sheets are small: cut at 2x with Lanczos so the strokes stay smooth


def cut(
    sheet: str,
    box: tuple[int, int, int, int],
    mirror: bool = False,
    low: int = 0,
    fade: int = 0,
    fade_x: float = 1.0,
) -> Image.Image:
    """The box of the sheet as RGBA with the cream background made clear (flood from the edge).
    `low`: rows of the crop to clear at the bottom (a collar or a neck that is the body's job);
    `fade`: rows above that edge over which the cut fades out, so a neck blends into the body, only
    left of `fade_x` (a fraction of the width, after the mirror) so a muzzle keeps its edge."""
    im = Image.open(REF / sheet).convert("RGB").crop(box)
    im = im.resize((im.width * SCALE, im.height * SCALE), Image.LANCZOS)
    mark = (255, 0, 255)
    flood = im.copy()
    w, h = flood.size
    for seed in [
        (0, 0),
        (w - 1, 0),
        (0, h - 1),
        (w - 1, h - 1),
        (w // 2, 0),
        (0, h // 2),
        (w - 1, h // 2),
    ]:
        if flood.getpixel(seed) != mark:
            ImageDraw.floodfill(flood, seed, mark, thresh=38)
    alpha = Image.new("L", flood.size, 255)
    px = flood.load()
    ap = alpha.load()
    for y in range(h):
        for x in range(w):
            if px[x, y] == mark:
                ap[x, y] = 0
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    if low or fade:
        edge = h - low * SCALE
        ap = alpha.load()
        for y in range(max(0, edge - fade * SCALE), h):
            k = 0.0 if y >= edge else (edge - y) / (fade * SCALE)
            for x in range(w):
                if x < fade_x * w:
                    ap[x, y] = int(ap[x, y] * k)
    out = im.convert("RGBA")
    out.putalpha(ImageChops.multiply(alpha, out.getchannel("A")))
    if mirror:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    return out


def tag(im: Image.Image, x: float, y: float, width: float) -> str:
    """An <image> of the cut at (x, y) with the given width; the height keeps the ratio."""
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    height = width * im.height / im.width
    return (
        f'<image x="{x:g}" y="{y:g}" width="{width:g}" height="{height:.1f}" '
        f'href="data:image/png;base64,{data}" preserveAspectRatio="none"/>'
    )
