"""The drawn location хата in four times of day (T42, ADR 009).

    uv run python tools/drawn_hata.py          # writes art/drawn/scenes/hata-<time>/

One generator, four palettes: it writes `layer-1-sky.svg`, `layer-2-hut.svg`,
`layer-3-trees-fence.svg` and `layer-4-road.svg` for each time of day, all on the same
1080 x 1920 canvas (far to near, so assembly can move them for parallax), and flattens them to
`still.png` with headless chromium. Redrawn as SVG over his pictures in art/reference/scenes/,
the same outline and flat fills with one shade tone as the heroes. Seeded, so a rerun gives
the same files.
"""

from __future__ import annotations

import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "art/drawn/scenes"
W, H = 1080, 1920
LINE = "#3a2a1e"  # the outline colour of the heroes

# One palette per time of day, read from his four pictures.
PALETTES: dict[str, dict[str, str]] = {
    "dawn": dict(
        sky_top="#8f86b8",
        sky_mid="#e8a7b5",
        sky_low="#f7d9b0",
        sun="#fff0c8",
        hill="#a89ac0",
        hill2="#8c82ae",
        meadow="#7fa07a",
        meadow2="#6a8a68",
        wall="#efe6ef",
        wall_shade="#c9bcd0",
        thatch="#b89a6a",
        thatch_dark="#8a6f4a",
        blue="#4a6aa8",
        glass="#ffd98a",
        door="#3f5f9c",
        bloom_a="#f3c6d6",
        bloom_b="#fbe9ee",
        trunk="#6a4a3a",
        road="#c9a98d",
        road2="#b08f78",
        fence="#6a4e3e",
        step="#9a95a8",
        pot="#9a6a50",
        wash="#f7a8b8",
        wash_a="0.10",
        lit="1",
        glow="0.0",
    ),
    "morning": dict(
        sky_top="#5fb0ea",
        sky_mid="#9bd0f2",
        sky_low="#d7ecf5",
        sun="#fffbe0",
        hill="#8fb88a",
        hill2="#79a678",
        meadow="#7cc455",
        meadow2="#5fae3f",
        wall="#fbf8f2",
        wall_shade="#d9d3c6",
        thatch="#cdb06a",
        thatch_dark="#9f8446",
        blue="#2f7fcf",
        glass="#7fa8c4",
        door="#2d78c2",
        bloom_a="#f3b7cc",
        bloom_b="#fdf1f3",
        trunk="#6a4a38",
        road="#d2a77a",
        road2="#b98c62",
        fence="#6a4e3a",
        step="#a8a8a4",
        pot="#a8643f",
        wash="#ffffff",
        wash_a="0.0",
        lit="0",
        glow="0.0",
    ),
    "golden-evening": dict(
        sky_top="#d98a4a",
        sky_mid="#f0b266",
        sky_low="#fbe0a4",
        sun="#fff2b8",
        hill="#b88a58",
        hill2="#9a7448",
        meadow="#a8a850",
        meadow2="#8c9040",
        wall="#f7e6c6",
        wall_shade="#d4b484",
        thatch="#c9964a",
        thatch_dark="#94672c",
        blue="#3a6aa8",
        glass="#ffcf6a",
        door="#355f9c",
        bloom_a="#f0a99a",
        bloom_b="#f9dcc0",
        trunk="#5c3f2e",
        road="#d8a066",
        road2="#bb7f48",
        fence="#5c3f2e",
        step="#b0a088",
        pot="#a05a34",
        wash="#ff9a3a",
        wash_a="0.16",
        lit="1",
        glow="0.25",
    ),
    "starry-night": dict(
        sky_top="#0e1740",
        sky_mid="#1a2a5e",
        sky_low="#2a3f78",
        sun="#f4f1e2",
        hill="#1c2c4e",
        hill2="#16233f",
        meadow="#27402f",
        meadow2="#1e3326",
        wall="#b8bedc",
        wall_shade="#8890b8",
        thatch="#5a5a4c",
        thatch_dark="#3c3c32",
        blue="#2a4ca0",
        glass="#ffd466",
        door="#2a4a98",
        bloom_a="#9a86b8",
        bloom_b="#c9bde0",
        trunk="#2e2430",
        road="#59607c",
        road2="#454c68",
        fence="#2e2430",
        step="#6a708a",
        pot="#5a4048",
        wash="#0a1030",
        wash_a="0.10",
        lit="1",
        glow="0.55",
    ),
}


def head(name: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" id="{name}">\n'
        f'<g stroke="{LINE}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">\n'
    )


TAIL = "</g>\n</svg>\n"


def sky(p: dict[str, str], time: str) -> str:
    rnd = random.Random("sky-" + time)
    out = head("sky")
    out += (
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{p["sky_top"]}"/><stop offset=".55" stop-color="{p["sky_mid"]}"/>'
        f'<stop offset="1" stop-color="{p["sky_low"]}"/></linearGradient></defs>\n'
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#g)" stroke="none"/>\n'
    )
    if time == "starry-night":
        for _ in range(70):
            x, y, r = rnd.randint(10, W - 10), rnd.randint(10, 820), rnd.choice((1.5, 2, 2, 3))
            out += f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff6d6" stroke="none"/>\n'
        out += f'<path d="M820 190 A62 62 0 1 0 862 290 A50 50 0 1 1 820 190 Z" fill="{p["sun"]}" stroke="none"/>\n'
    else:
        y = {"dawn": 930, "morning": 300, "golden-evening": 820}[time]
        x = {"dawn": 760, "morning": 820, "golden-evening": 640}[time]
        out += f'<circle cx="{x}" cy="{y}" r="70" fill="{p["sun"]}" stroke="none" opacity=".9"/>\n'
        for cx, cy, s in ((300, 360, 1.0), (760, 560, 1.3), (180, 700, 0.8)):
            if time == "morning" or time == "golden-evening":
                out += (
                    f'<g fill="#ffffff" opacity=".8" stroke="none">'
                    f'<ellipse cx="{cx}" cy="{cy}" rx="{110 * s}" ry="{20 * s}"/>'
                    f'<ellipse cx="{cx + 50 * s}" cy="{cy - 14 * s}" rx="{60 * s}" ry="{18 * s}"/></g>\n'
                )
    # far hills and a few small roofs of the village
    out += (
        f'<path d="M0 1010 Q180 900 420 960 T760 930 T1080 960 L1080 1120 L0 1120 Z"'
        f' fill="{p["hill"]}" stroke="none"/>\n'
        f'<path d="M0 1050 Q260 980 540 1030 T1080 1010 L1080 1140 L0 1140 Z"'
        f' fill="{p["hill2"]}" stroke="none"/>\n'
    )
    for i, x in enumerate((640, 700, 760, 820)):
        y = 1000 + (i % 2) * 8
        out += (
            f'<rect x="{x}" y="{y}" width="26" height="16" fill="{p["wall"]}" stroke="none"/>'
            f'<path d="M{x - 4} {y} L{x + 13} {y - 12} L{x + 30} {y} Z" fill="{p["thatch"]}" stroke="none"/>\n'
        )
        if p["lit"] == "1" and time != "dawn":
            out += f'<rect x="{x + 9}" y="{y + 5}" width="6" height="6" fill="{p["glass"]}" stroke="none"/>\n'
    out += f'<rect x="0" y="1080" width="{W}" height="{H - 1080}" fill="{p["meadow"]}" stroke="none"/>\n'
    return out + TAIL


def hut(p: dict[str, str], time: str) -> str:
    lit = p["lit"] == "1"
    glass = p["glass"] if lit else p["glass"]
    out = head("hut")
    # the wall, its plinth and its shade under the eave
    out += (
        f'<rect x="-20" y="560" width="660" height="560" fill="{p["wall"]}"/>\n'
        f'<rect x="-20" y="1090" width="660" height="50" fill="{p["wall_shade"]}"/>\n'
        f'<path d="M-20 560 L640 640 L640 700 L-20 640 Z" fill="{p["wall_shade"]}" stroke="none"/>\n'
        # worn plaster patches
        f'<path d="M40 1020 Q70 990 110 1010 L100 1060 L40 1060 Z" fill="{p["wall_shade"]}" stroke="none"/>\n'
        f'<path d="M560 980 Q600 960 620 1000 L610 1060 L570 1060 Z" fill="{p["wall_shade"]}" stroke="none"/>\n'
    )
    # the thatch: a thick roof, layered straw lines
    out += (
        f'<path d="M-20 250 L560 400 Q690 470 700 640 L660 690 L-20 590 Z" fill="{p["thatch"]}"/>\n'
        f'<path d="M-20 520 L640 640 L660 690 L-20 590 Z" fill="{p["thatch_dark"]}"/>\n'
    )
    for i in range(1, 9):
        y = 250 + i * 40
        out += (
            f'<path d="M-20 {y} L{540 + i * 14} {y + 150}" fill="none" stroke="{p["thatch_dark"]}"'
            f' stroke-width="2" opacity=".6"/>\n'
        )
    # the porch roof over the door and its two posts
    out += (
        f'<path d="M290 660 L470 700 L470 740 L290 706 Z" fill="{p["thatch"]}"/>\n'
        f'<rect x="300" y="700" width="22" height="430" fill="{p["blue"]}"/>\n'
        f'<rect x="452" y="710" width="20" height="420" fill="{p["blue"]}"/>\n'
    )
    # the door; at night and in the evening it stands open with the light of the room
    out += f'<rect x="320" y="740" width="132" height="390" fill="{p["door"]}"/>\n'
    if lit and time in ("starry-night", "golden-evening", "dawn"):
        out += (
            f'<rect x="338" y="758" width="96" height="372" fill="{p["glass"]}"/>\n'
            f'<path d="M320 740 L352 760 L352 1130 L320 1130 Z" fill="{p["door"]}"/>\n'
            f'<rect x="338" y="900" width="96" height="10" fill="#e8b46a" stroke="none"/>\n'
        )
    else:
        out += (
            f'<rect x="338" y="760" width="96" height="360" fill="none" stroke="{p["wall"]}" '
            f'stroke-width="3" opacity=".5"/>\n'
            f'<circle cx="438" cy="940" r="6" fill="#e8c46a"/>\n'
        )
    # the steps
    out += (
        f'<rect x="330" y="1110" width="240" height="30" fill="{p["step"]}"/>\n'
        f'<rect x="350" y="1140" width="230" height="30" fill="{p["step"]}"/>\n'
        f'<rect x="370" y="1170" width="220" height="30" fill="{p["step"]}"/>\n'
    )
    # the big window left, a small one right, each with carved frame and blue shutters
    for x, y, w, h in ((-10, 760, 130, 200), (500, 790, 90, 130)):
        out += (
            f'<rect x="{x - 18}" y="{y - 24}" width="{w + 36}" height="{h + 48}" rx="6" fill="{p["blue"]}"/>\n'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{glass}"/>\n'
            f'<path d="M{x + w / 2} {y} L{x + w / 2} {y + h} M{x} {y + h * 0.4} L{x + w} {y + h * 0.4}" '
            f'fill="none" stroke="{p["blue"]}" stroke-width="5"/>\n'
            f'<rect x="{x - 54}" y="{y - 6}" width="38" height="{h + 12}" fill="{p["blue"]}"/>\n'
            f'<rect x="{x + w + 16}" y="{y - 6}" width="38" height="{h + 12}" fill="{p["blue"]}"/>\n'
        )
    # the pot tree (a dry tree hung with clay pots) and the pot at its foot, between window and door
    out += (
        f'<path d="M250 1180 Q246 1010 240 900 M240 900 Q205 850 180 805 M240 900 Q275 850 292 812'
        f' M244 960 Q210 925 192 905 M246 990 Q282 955 298 935" fill="none" stroke="{p["trunk"]}"'
        f' stroke-width="8"/>\n'
    )
    for x, y, r in (
        (180, 795, 22),
        (292, 802, 22),
        (190, 895, 20),
        (302, 925, 20),
        (205, 850, 18),
        (270, 865, 18),
        (240, 785, 20),
        (250, 945, 18),
    ):
        out += f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * 0.8}" fill="{p["pot"]}"/>\n'
    out += f'<ellipse cx="290" cy="1170" rx="26" ry="32" fill="{p["pot"]}"/>\n'
    # the bench
    out += (
        f'<rect x="40" y="1160" width="260" height="24" fill="{p["fence"]}"/>\n'
        f'<rect x="60" y="1184" width="18" height="70" fill="{p["fence"]}"/>\n'
        f'<rect x="262" y="1184" width="18" height="70" fill="{p["fence"]}"/>\n'
    )
    return out + TAIL


def blossom(rnd: random.Random, cx: float, cy: float, r: float, a: str, b: str) -> str:
    out = ""
    for _ in range(int(r / 5)):
        x = cx + rnd.uniform(-r, r) * 0.9
        y = cy + rnd.uniform(-r, r) * 0.7
        if (x - cx) ** 2 / r**2 + (y - cy) ** 2 / (r * 0.8) ** 2 > 1:
            continue
        out += (
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.randint(14, 26)}" '
            f'fill="{rnd.choice((a, b))}" stroke="none"/>\n'
        )
    return out


def trees_fence(p: dict[str, str], time: str) -> str:
    rnd = random.Random("trees-" + time)
    out = head("trees-fence")
    # back row, the middle trees, then the near tall trees at the right edge
    for x, y, r, tw in ((700, 880, 130, 16), (850, 900, 110, 14), (610, 900, 90, 12)):
        out += f'<path d="M{x} 1040 L{x + 4} {y}" stroke="{p["trunk"]}" stroke-width="{tw}" fill="none"/>\n'
        out += blossom(rnd, x, y - 40, r, p["bloom_a"], p["bloom_b"])
    out += (
        f'<path d="M940 1060 Q930 860 960 640 L984 640 Q976 860 990 1060 Z" fill="{p["trunk"]}"/>\n'
        f'<path d="M980 760 Q1040 700 1080 680 M960 800 Q900 740 880 700" fill="none" '
        f'stroke="{p["trunk"]}" stroke-width="12"/>\n'
    )
    out += blossom(rnd, 960, 600, 240, p["bloom_a"], p["bloom_b"])
    out += blossom(rnd, 830, 740, 130, p["bloom_a"], p["bloom_b"])
    out += blossom(rnd, 1060, 800, 150, p["bloom_b"], p["bloom_a"])
    # the fence with pickets, two sections with a gate gap
    for x0, x1 in ((580, 880), (900, 1080)):
        out += f'<rect x="{x0}" y="1000" width="{x1 - x0}" height="10" fill="{p["fence"]}"/>\n'
        out += f'<rect x="{x0}" y="1040" width="{x1 - x0}" height="10" fill="{p["fence"]}"/>\n'
        x = x0
        while x < x1:
            out += f'<rect x="{x}" y="970" width="12" height="100" fill="{p["fence"]}"/>\n'
            x += 24
    return out + TAIL


def road(p: dict[str, str], time: str) -> str:
    rnd = random.Random("road-" + time)
    out = head("road")
    # the dusty road comes from the far gap between the fences and widens toward us
    out += (
        f'<path d="M0 1200 Q300 1130 560 1090 L900 1090 Q1000 1130 1080 1170 L1080 {H} L0 {H} Z"'
        f' fill="{p["road"]}" stroke="none"/>\n'
        f'<path d="M0 1480 Q400 1380 1080 1500 L1080 {H} L0 {H} Z" fill="{p["road2"]}" stroke="none"'
        f' opacity=".55"/>\n'
        # grass edges
        f'<path d="M0 1240 Q120 1230 260 1210 L330 1180 L0 1200 Z" fill="{p["meadow2"]}"/>\n'
        f'<path d="M0 1560 Q90 1540 190 1580 L0 1640 Z" fill="{p["meadow"]}"/>\n'
        f'<path d="M1080 1620 Q980 1650 900 1760 L1080 1800 Z" fill="{p["meadow"]}"/>\n'
        f'<path d="M780 1130 Q880 1170 1080 1220 L1080 1300 Q960 1250 780 1150 Z" fill="{p["meadow2"]}"/>\n'
    )
    # ruts and stones
    out += (
        f'<path d="M240 1900 Q420 1700 600 1620 M520 1920 Q640 1760 760 1680" fill="none"'
        f' stroke="{p["road2"]}" stroke-width="5"/>\n'
    )
    for _ in range(26):
        x, y = rnd.randint(40, W - 40), rnd.randint(1260, H - 30)
        out += (
            f'<ellipse cx="{x}" cy="{y}" rx="{rnd.randint(6, 14)}" ry="{rnd.randint(3, 6)}" '
            f'fill="{p["road2"]}" stroke-width="1.5"/>\n'
        )
    # the light from the open door falls on the road
    if float(p["glow"]) > 0:
        out += (
            f'<path d="M340 1130 L600 1130 L860 1500 L180 1500 Z" fill="{p["glass"]}" stroke="none"'
            f' opacity="{p["glow"]}"/>\n'
        )
    return out + TAIL


LAYERS = (
    ("layer-1-sky", sky),
    ("layer-2-hut", hut),
    ("layer-3-trees-fence", trees_fence),
    ("layer-4-road", road),
)


def flatten(layers: list[str], still: Path, p: dict[str, str]) -> None:
    """One page that stacks the layers, screenshotted at 1080 x 1920."""
    wash = f'<div style="position:absolute;inset:0;background:{p["wash"]};opacity:{p["wash_a"]}"></div>'
    body = "".join(
        f'<div style="position:absolute;inset:0">{svg.replace("<svg ", f'<svg width="{W}" height="{H}" ', 1)}</div>'
        for svg in layers
    )
    html = f'<html><body style="margin:0;position:relative;width:{W}px;height:{H}px;overflow:hidden">{body}{wash}</body></html>'
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "scene.html"
        page.write_text(html, encoding="utf-8")
        subprocess.run(
            [
                "chromium",
                "--headless",
                "--no-sandbox",
                "--disable-gpu",
                "--hide-scrollbars",
                f"--screenshot={still}",
                f"--window-size={W},{H + 200}",
                f"file://{page}",
            ],
            check=True,
            capture_output=True,
        )
    cropped = still.with_name("crop.png")  # the window is taller than the page, cut it back
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(still),
            "-vf",
            f"crop={W}:{H}:0:0",
            "-frames:v",
            "1",
            str(cropped),
        ],
        check=True,
    )
    cropped.replace(still)


def main() -> int:
    for time, p in PALETTES.items():
        folder = OUT / f"hata-{time}"
        folder.mkdir(parents=True, exist_ok=True)
        svgs = []
        for name, draw in LAYERS:
            svg = draw(p, time)
            (folder / f"{name}.svg").write_text(svg, encoding="utf-8")
            svgs.append(svg)
        flatten(svgs, folder / "still.png", p)
        print(folder)
    sys.path.insert(0, str(ROOT / "src"))
    from hivewood import scenes

    (OUT / "fingerprint").write_text(scenes.drawn_fingerprint(ROOT) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
