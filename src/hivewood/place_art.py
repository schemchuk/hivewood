"""A place's picture on the 1080 x 1920 canvas of the drawn style (T47, T85).

His pictures (art/reference/scenes/, 1376 x 768) and the places drawn by need (T85) are set the
same way: scaled up, cropped to the 1080 px around their centre of interest, set on the canvas,
and the sky above and the ground below carried on from their own top and bottom (stretched,
blurred, feathered into the picture), so the action sits in the middle two thirds. One layer,
`layer-1-back.svg` (the picture inside the SVG), and a flattened `still.png`.
`tools/drawn_locations.py` makes his places with it; `new_place.add` a new one.
"""

from __future__ import annotations

import base64
import io
from pathlib import Path

from PIL import Image

REF = Path("art/reference/scenes")
W, H = 1080, 1920
BAND_TOP, BAND_H = 560, 1100  # where the picture sits on the canvas (feet of the heroes: y = 1360)
FEATHER = 90


def carry(edge: Image.Image, rows: int) -> Image.Image:
    """The edge strip of the picture as a smooth wash of its colours, `rows` tall."""
    row = edge.resize((W // 120, 1), Image.BOX)
    return row.resize((W, rows), Image.BICUBIC)


def compose(path: Path, centre: float, sky: tuple[float, float] | None = None) -> Image.Image:
    pic = Image.open(path).convert("RGB")
    scale = BAND_H / pic.height
    pic = pic.resize((max(round(pic.width * scale), W), BAND_H), Image.LANCZOS)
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


def write(
    folder: Path, path: Path, centre: float, title: str, sky: tuple[float, float] | None = None
) -> list[Path]:
    """The place's one layer and still in `folder`; the files written."""
    folder.mkdir(parents=True, exist_ok=True)
    im = compose(path, centre, sky)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=86, optimize=True)
    data = base64.b64encode(buf.getvalue()).decode()
    layer, still = folder / "layer-1-back.svg", folder / "still.png"
    layer.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">\n'
        f"<title>{title}</title>\n"
        f'<image width="{W}" height="{H}" href="data:image/jpeg;base64,{data}"/>\n</svg>\n',
        encoding="utf-8",
    )
    im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(
        still, optimize=True
    )
    return [layer, still]
