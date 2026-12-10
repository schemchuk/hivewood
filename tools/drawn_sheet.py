"""A still sheet of a drawn hero in the five poses of the classic rig (T40).

    uv run python tools/drawn_sheet.py opanas [out.png]

Reads `characters/rig.drawn.yaml` and the hero's SVG, turns the parts the way
`animation/src/heroes/pose.ts` does at a fixed frame, and screenshots one row of figures with
headless chromium. A look at the art, not a test of the render.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CHROMIUM = "chromium"

# name: (mouth id, eyes closed, head deg, front deg, back deg, lift)
POSES = {
    "idle": ("mouth-closed", False, 0, 0, 0, 0),
    "talking": ("mouth-open", False, 3, -8, 0, 0),
    "point": ("mouth-open", False, -4, -112, 0, 0),
    "shrug": ("mouth-open", False, 8, -52, 52, 4),
    "laugh": ("mouth-wide", True, 4, -18, 14, 4),
}
MOUTHS = ("mouth-closed", "mouth-open", "mouth-wide")


def _turn(svg: str, part: str, deg: float, around: list[float]) -> str:
    if not deg:
        return svg
    return svg.replace(
        f'<g id="{part}"', f'<g id="{part}" transform="rotate({deg} {around[0]} {around[1]})"', 1
    )


def figure(svg: str, rig: dict, pose: str) -> str:
    mouth, closed, head, front, back, lift = POSES[pose]
    if rig.get("holds"):  # the back hand holds a prop: the arm stays put
        back = 0
    svg = _turn(svg, "head", head, rig["neck"])
    svg = _turn(svg, "arm-front", front, rig["front"])
    svg = _turn(svg, "arm-back", back, rig["back"])
    for m in MOUTHS:  # one mouth shows
        svg = re.sub(
            rf'(<g id="{m}")( style="display:none")?',
            rf"\1{'' if m == mouth else ' style="display:none"'}",
            svg,
        )
    for e, shown in (("eyes-open", not closed), ("eyes-closed", closed)):
        svg = re.sub(
            rf'(<g id="{e}")( style="display:none")?',
            rf"\1{'' if shown else ' style="display:none"'}",
            svg,
        )
    if lift:
        svg = re.sub(
            r"(<svg[^>]*>)", rf'\1<g transform="translate(0 {-lift})">', svg, count=1
        ).replace("</svg>", "</g></svg>")
    return svg.replace("<svg ", '<svg width="300" height="400" ', 1)


def main() -> int:
    who = sys.argv[1] if len(sys.argv) > 1 else "opanas"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "art/drawn/sheets" / f"{who}.png"
    rig = yaml.safe_load((ROOT / "characters/rig.drawn.yaml").read_text())["heroes"][who]
    svg = (ROOT / rig["svg"]).read_text()
    cells = "".join(
        f'<div style="text-align:center;font:14px sans-serif">{figure(svg, rig, p)}<br>{p}</div>'
        for p in POSES
    )
    html = (
        '<html><body style="margin:0;background:#fff">'
        f'<div style="display:flex">{cells}</div></body></html>'
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "sheet.html"
        page.write_text(html, encoding="utf-8")
        subprocess.run(
            [
                CHROMIUM,
                "--headless",
                "--no-sandbox",
                "--disable-gpu",
                "--hide-scrollbars",
                f"--screenshot={out}",
                "--window-size=1500,540",
                f"file://{page}",
            ],
            check=True,
            capture_output=True,
        )
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
