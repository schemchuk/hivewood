"""Cut the legs of the five drawn humans at the knee (T48): each `leg-front` / `leg-back` group
keeps the thigh and a copy of its art, clipped below the knee, becomes `shin-front` / `shin-back`
right after it. A movement then bends the leg at the knee (sit). Run with `python3`; safe to run
again (a hero that already has its shins is left alone), and to run after `drawn_humans.py` or
`drawn_creatures.py` have written their files again. The knee heights come from
`characters/rig.drawn.yaml`; no Pillow needed."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
HUMANS = ("opanas", "stepan", "odarka", "hryts", "chort")
LEGS = ("front", "back")


def cut(svg: str, knees: dict[str, float]) -> str:
    if 'id="shin-front"' in svg:
        return svg
    defs = []
    for side in LEGS:
        y = knees[side]
        thigh = f'<rect x="0" y="0" width="300" height="{y + 0.5}"/>'
        shin = f'<rect x="0" y="{y}" width="300" height="400"/>'
        defs.append(f'<clipPath id="thigh-{side}">{thigh}</clipPath>')
        defs.append(f'<clipPath id="shin-clip-{side}">{shin}</clipPath>')
    for side in LEGS:
        pattern = re.compile(rf'(<g id="leg-{side}")([^>]*>)(.*?)(</g>)', re.S)
        found = pattern.search(svg)
        assert found, f"leg-{side} not found"
        head, attrs, body, tail = found.groups()
        thigh = f'{head} clip-path="url(#thigh-{side})"{attrs}{body}{tail}'
        shin = f'<g id="shin-{side}" clip-path="url(#shin-clip-{side})"{attrs}{body}{tail}'
        svg = svg[: found.start()] + thigh + "\n" + shin + svg[found.end() :]
    return re.sub(r"(<svg[^>]*>)", r"\1\n<defs>" + "".join(defs) + "</defs>", svg, count=1)


def main() -> None:
    rig = yaml.safe_load((ROOT / "characters/rig.drawn.yaml").read_text(encoding="utf-8"))
    for who in HUMANS:
        legs = rig["heroes"][who]["legs"]
        knees = {side: legs[f"leg-{side}"]["knee"][1] for side in LEGS}
        path = ROOT / rig["heroes"][who]["svg"]
        path.write_text(cut(path.read_text(encoding="utf-8"), knees), encoding="utf-8")
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
