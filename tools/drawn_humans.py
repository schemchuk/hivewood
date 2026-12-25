# ruff: noqa: E501, E731, F841
"""The other walkers of the drawn style in every view (T44, ADR 009): Степан, Одарка, Гриць Якович.

    uv run python tools/drawn_humans.py            # writes art/drawn/heroes/<id>[-side|-back].svg
    uv run python tools/drawn_humans.py --sheet    # also art/drawn/sheets/<id>-views.png

Redrawn as SVG over his turnarounds in art/reference/heroes/ (frontal, side profile, rear): the
same canvas (300 x 400, feet on y = 398), part ids, outline (#3a2a1e, 3 units) and flat fills with
one shade tone as `opanas.svg`. Each hero has its own skeleton (the numbers in `SPECS` are the
joints written to `characters/rig.drawn.yaml`), so they differ in height and build, and its own
costume per view. Parts back to front: leg-back, arm-back, body, head, leg-front, arm-front
(Гриць Якович's stick is in `arm-back`: the rig says `holds`). The side view looks right; the
engine mirrors it to walk left. Seeded by nothing: a rerun gives the same files.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEROES = ROOT / "art/drawn/heroes"
SHEETS = ROOT / "art/drawn/sheets"
LINE = "#3a2a1e"
ST = f'stroke="{LINE}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"'
SKIN, SKIN_SHADE = "#e8b88a", "#c98e63"
WHITE, WHITE_SHADE = "#f7f4ee", "#e6e2da"
LEATHER, LEATHER_SHADE = "#8a5a3a", "#6e4528"


def f(n: float) -> str:
    return f"{n:g}"


# The skeleton of each hero, front view. `neck` is the point the head turns around, `sy` the
# shoulder height, `sw` the half distance of the shoulders, `hy` the hip height, `hx` the half
# distance of the hips, `knee` the knee height; `ya` is where the trousers end (boots below).
SPECS = {
    "stepan": dict(
        neck=(150, 148),
        sy=178,
        sw=33,
        hy=276,
        hx=16,
        knee=326,
        ya=372,
        arm=72,
        head=(150, 96, 31, 43),
        tt=36,
        tb=37,
        ty=168,
        by=272,
        lw=26,
        wb=24,
        sd=28,
    ),
    "odarka": dict(
        neck=(150, 158),
        sy=186,
        sw=34,
        hy=280,
        hx=18,
        knee=330,
        ya=378,
        arm=68,
        head=(150, 110, 35, 41),
        tt=36,
        tb=45,
        ty=176,
        by=276,
        lw=29,
        wb=21,
        sd=31,
    ),
    "hryts": dict(
        neck=(150, 172),
        sy=200,
        sw=42,
        hy=292,
        hx=22,
        knee=338,
        ya=378,
        arm=62,
        head=(150, 126, 33, 38),
        tt=48,
        tb=52,
        ty=190,
        by=292,
        lw=46,
        wb=40,
        sd=40,
    ),
}
SIDE_X = (159, 147)  # hip x of the front and the back leg in the side view
SIDE_SH = 150  # shoulder x in the side view


def legs(key: str, view: str) -> dict[str, dict[str, tuple[float, float]]]:
    s = SPECS[key]
    if view == "side":
        return {
            "leg-front": {"hip": (SIDE_X[0], s["hy"]), "knee": (SIDE_X[0], s["knee"])},
            "leg-back": {"hip": (SIDE_X[1], s["hy"]), "knee": (SIDE_X[1], s["knee"])},
        }
    return {
        "leg-front": {"hip": (150 + s["hx"], s["hy"]), "knee": (150 + s["hx"], s["knee"])},
        "leg-back": {"hip": (150 - s["hx"], s["hy"]), "knee": (150 - s["hx"], s["knee"])},
    }


def shoulders(key: str, view: str) -> tuple[tuple[float, float], tuple[float, float]]:
    s = SPECS[key]
    if view == "side":
        return (SIDE_SH, s["sy"]), (SIDE_SH, s["sy"])
    return (150 + s["sw"], s["sy"]), (150 - s["sw"], s["sy"])


# ---- shared limbs ---------------------------------------------------------------------------


def shoe(x: float, kind: str, toe: int, fill: str, shade: str, ya: float) -> str:
    """A shoe or boot under a leg centred on x; `toe` is +1 (toe right), -1 (left), 0 (back)."""
    shaft = 28 if kind == "boot" else 22
    half = 14 if kind == "boot" else 11
    top = ya - shaft

    def ox(dx: float) -> float:
        return x + toe * dx

    if toe == 0:
        foot = (
            f"L{f(x + half)} {f(ya)} L{f(x + half + 3)} 392 "
            f"Q{f(x + half + 3)} 398 {f(x + half - 4)} 398 "
            f"L{f(x - half + 4)} 398 Q{f(x - half - 3)} 398 {f(x - half - 3)} 392 "
            f"L{f(x - half)} {f(ya)} Z"
        )
        path = f"M{f(x - half)} {f(top)} L{f(x + half)} {f(top)} {foot}"
    else:
        heel = f"{f(ox(-half - 2))} 398 Q{f(ox(-half - 5))} 396 {f(ox(-half - 3))} 388"
        path = (
            f"M{f(ox(-half))} {f(top)} L{f(ox(half))} {f(top)} L{f(ox(half))} {f(ya)} "
            f"L{f(ox(half + 14))} {f(ya + 9)} Q{f(ox(half + 18))} 398 "
            f"{f(ox(half + 10))} 398 L{heel} "
            f"L{f(ox(-half - 1))} {f(ya)} Z"
        )
    out = f'<path d="{path}" fill="{fill}"/>'
    out += f'<path d="M{f(x - half)} {f(top + 6)} L{f(x + half)} {f(top + 6)}" fill="none" stroke="{shade}" stroke-width="1.5"/>'
    if kind == "heel" and toe != 0:
        out += f'<path d="M{f(ox(-half - 3))} 388 L{f(ox(-half + 7))} 388 L{f(ox(-half + 7))} 398" fill="none" stroke-width="1.5"/>'
    return out


def leg(
    key: str,
    x: float,
    toe: int,
    *,
    side: bool,
    cloth: str,
    cloth_shade: str,
    boot: str,
    boot_shade: str,
    kind: str = "boot",
    wide: float = 0.0,
) -> str:
    s = SPECS[key]
    top, ya = s["hy"] - 8, s["ya"]
    wt = (s["lw"] * (0.78 if side else 1.0)) + wide
    wb = (s["wb"] * (0.85 if side else 1.0)) + wide * 0.6
    body = (
        f'<path d="M{f(x - wt / 2)} {f(top + 7)} Q{f(x - wt / 2)} {f(top)} {f(x - wt / 2 + 8)} {f(top)} '
        f"L{f(x + wt / 2 - 8)} {f(top)} Q{f(x + wt / 2)} {f(top)} {f(x + wt / 2)} {f(top + 7)} "
        f'L{f(x + wb / 2)} {f(ya)} L{f(x - wb / 2)} {f(ya)} Z" fill="{cloth}"/>'
        f'<path d="M{f(x + wt / 6)} {f(top + 2)} L{f(x + wb / 6)} {f(ya)}" fill="none" stroke="{cloth_shade}" stroke-width="1.5"/>'
    )
    return body + shoe(x, kind, toe, boot, boot_shade, ya)


def arm(
    key: str,
    which: str,
    *,
    sleeve: str,
    shade: str,
    cuff: str,
    hand: str,
    puff: float = 0.0,
    view: str = "front",
    extra: str = "",
) -> str:
    """`which` is 'front' (the viewer's right) or 'back'. Side view: a straight hanging arm."""
    s = SPECS[key]
    sx, sy = shoulders(key, view)[0 if which == "front" else 1]
    d = 1 if which == "front" else -1
    ln = s["arm"]
    p = puff
    if view == "side":
        off = 0 if which == "front" else 2
        sx = sx + off
        path = (
            f"M{f(sx - 12)} {f(sy - 10)} Q{f(sx - 22 - p)} {f(sy + 4)} {f(sx - 20 - p)} {f(sy + 30)} "
            f"L{f(sx - 18)} {f(sy + ln)} L{f(sx + 4)} {f(sy + ln)} L{f(sx + 6 + p)} {f(sy + 32)} "
            f"Q{f(sx + 10 + p)} {f(sy + 6)} {f(sx + 6)} {f(sy - 10)} Z"
        )
        cuff_box = f'<rect x="{f(sx - 19)}" y="{f(sy + ln - 6)}" width="24" height="9" rx="3" fill="{cuff}" stroke-width="1.5"/>'
        hand_p = (
            f'<path d="M{f(sx - 18)} {f(sy + ln + 3)} L{f(sx + 4)} {f(sy + ln + 3)} Q{f(sx + 10)} {f(sy + ln + 17)} '
            f'{f(sx)} {f(sy + ln + 25)} Q{f(sx - 14)} {f(sy + ln + 27)} {f(sx - 18)} {f(sy + ln + 13)} Z" fill="{hand}"/>'
        )
        return f'<path d="{path}" fill="{sleeve}"/>{cuff_box}{hand_p}{extra}'
    # front and back views: the sleeve slants out a little, the hand hangs at its end
    o = d
    path = (
        f"M{f(sx - 8 * o)} {f(sy - 10)} Q{f(sx + 14 * o + p * o)} {f(sy - 12)} {f(sx + 19 * o + p * o)} {f(sy + 16)} "
        f"L{f(sx + 21 * o + p * o)} {f(sy + ln)} L{f(sx + 3 * o)} {f(sy + ln + 2)} L{f(sx - 2 * o)} {f(sy + 34)} "
        f"Q{f(sx - 6 * o)} {f(sy + 12)} {f(sx - 16 * o)} {f(sy + 2)} Z"
    )
    x1, x2 = sorted((sx + 1 * o, sx + 22 * o + p * o))
    cuff_box = f'<rect x="{f(x1)}" y="{f(sy + ln - 5)}" width="{f(x2 - x1)}" height="9" rx="3" fill="{cuff}" stroke-width="1.5"/>'
    hp = (
        f'<path d="M{f(sx + 1 * o)} {f(sy + ln + 4)} L{f(sx + 21 * o + p * o)} {f(sy + ln + 5)} '
        f"Q{f(sx + 26 * o + p * o)} {f(sy + ln + 20)} {f(sx + 16 * o + p * o)} {f(sy + ln + 26)} "
        f'Q{f(sx + 6 * o)} {f(sy + ln + 28)} {f(sx + 1 * o)} {f(sy + ln + 18)} Z" fill="{hand}"/>'
    )
    return f'<path d="{path}" fill="{sleeve}"/>{cuff_box}{hp}{extra}'


def group(gid: str, content: str) -> str:
    return f'<g id="{gid}" {ST}>\n  {content}\n</g>\n'


def eyes_front(cx: float, y: float, gap: float, lash: bool = False) -> str:
    lx, r = cx - gap, cx + gap
    open_ = (
        f'<ellipse cx="{f(lx)}" cy="{f(y)}" rx="7" ry="6" fill="#fff"/>'
        f'<ellipse cx="{f(r)}" cy="{f(y)}" rx="7" ry="6" fill="#fff"/>'
        f'<circle cx="{f(lx + 1)}" cy="{f(y + 1)}" r="3.4" fill="{LINE}" stroke="none"/>'
        f'<circle cx="{f(r + 1)}" cy="{f(y + 1)}" r="3.4" fill="{LINE}" stroke="none"/>'
    )
    if lash:
        open_ += (
            f'<path d="M{f(lx - 8)} {f(y - 3)} L{f(lx - 11)} {f(y - 6)} M{f(r + 8)} {f(y - 3)} L{f(r + 11)} {f(y - 6)}" '
            f'fill="none" stroke-width="2"/>'
        )
    closed = (
        f'<path d="M{f(lx - 7)} {f(y + 1)} Q{f(lx)} {f(y + 7)} {f(lx + 7)} {f(y + 1)}"/>'
        f'<path d="M{f(r - 7)} {f(y + 1)} Q{f(r)} {f(y + 7)} {f(r + 7)} {f(y + 1)}"/>'
    )
    return f'<g id="eyes-open">{open_}</g>\n  <g id="eyes-closed" style="display:none" fill="none" stroke-width="3">{closed}</g>'


def mouths(cx: float, y: float, lips: str | None = None) -> str:
    closed_stroke = f' stroke="{lips}"' if lips else ""
    return (
        f'<g id="mouth-closed"><path d="M{f(cx - 10)} {f(y)} Q{f(cx)} {f(y + 5)} {f(cx + 10)} {f(y)}" '
        f'fill="none" stroke-width="3"{closed_stroke}/></g>\n  '
        f'<g id="mouth-open" style="display:none"><ellipse cx="{f(cx)}" cy="{f(y + 1)}" rx="9" ry="6" fill="#6b1f1f"/></g>\n  '
        f'<g id="mouth-wide" style="display:none">'
        f'<path d="M{f(cx - 14)} {f(y - 4)} Q{f(cx)} {f(y - 1)} {f(cx + 14)} {f(y - 4)} Q{f(cx + 12)} {f(y + 18)} {f(cx)} {f(y + 18)} Q{f(cx - 12)} {f(y + 18)} {f(cx - 14)} {f(y - 4)} Z" fill="#6b1f1f"/>'
        f'<path d="M{f(cx - 8)} {f(y + 11)} Q{f(cx)} {f(y + 6)} {f(cx + 8)} {f(y + 11)} Q{f(cx + 6)} {f(y + 17)} {f(cx)} {f(y + 17)} Q{f(cx - 6)} {f(y + 17)} {f(cx - 8)} {f(y + 11)} Z" fill="#e06666" stroke="none"/></g>'
    )


def svg(key: str, view: str, title: str, note: str, body: str) -> str:
    sid = key if view == "front" else f"{key}-{view}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 400" id="{sid}">\n'
        f"<title>{title} (drawn)</title>\n<!-- {note}\n     Parts as in docs/art/drawn-style.md; generated by tools/drawn_humans.py. -->\n"
        f'<g id="shadow"><ellipse cx="150" cy="397" rx="{66 if view != "side" else 60}" ry="6" fill="{LINE}" opacity=".22"/></g>\n\n'
        f"{body}</svg>\n"
    )


# ---- Степан ---------------------------------------------------------------------------------

# His word 2026-12-24: a grey coverall and a moustache, so Степан is never taken for Опанас
# (both wore goggles and a white shirt). The old look (shirt and apron) stays the base of the
# guests of his build: art/drawn/bases/stepan*.svg, frozen, read by hivewood.guest_art.
S_CLOTH, S_CLOTH_SHADE = "#8a9096", "#6c7278"  # the grey coverall
S_CLOTH_BACK = "#7c8288"  # its far leg and far sleeve
S_SEAM = "#5a6066"
S_BOOT, S_BOOT_SHADE = "#7a4a2e", "#5c3720"
S_HAIR = "#7a6548"
S_TACHE = "#5c4630"  # the moustache, darker than his hair


def stepan(view: str) -> str:
    s = SPECS["stepan"]
    cx, cy, rx, ry = s["head"]
    legf = leg(
        "stepan",
        150 + s["hx"] if view != "side" else SIDE_X[0],
        1 if view != "back" else 0,
        side=view == "side",
        cloth=S_CLOTH,
        cloth_shade=S_CLOTH_SHADE,
        boot=S_BOOT,
        boot_shade=S_BOOT_SHADE,
    )
    legb = leg(
        "stepan",
        150 - s["hx"] if view != "side" else SIDE_X[1],
        -1 if view == "front" else (1 if view == "side" else 0),
        side=view == "side",
        cloth=S_CLOTH_BACK if view == "side" else S_CLOTH,
        cloth_shade=S_CLOTH_SHADE,
        boot="#6a3f27" if view == "side" else S_BOOT,
        boot_shade=S_BOOT_SHADE,
    )
    ax = lambda w: arm(
        "stepan",
        w,
        sleeve=S_CLOTH if w == "front" else S_CLOTH_BACK,
        shade=S_CLOTH_SHADE,
        cuff=S_SEAM,
        hand=SKIN if w == "front" else SKIN_SHADE,
        puff=2,
        view=view,
    )  # noqa: E731
    belt = lambda x0, w: (  # noqa: E731
        f'<rect x="{f(x0)}" y="254" width="{f(w)}" height="10" fill="{S_SEAM}" stroke-width="2"/>'
    )
    if view == "front":
        torso = (
            f'<rect x="{f(cx - 10)}" y="144" width="20" height="26" fill="{SKIN_SHADE}"/>'
            f'<path d="M112 172 Q150 160 188 172 L187 280 L113 280 Z" fill="{S_CLOTH}"/>'
            # the collar: a V of skin and two grey points
            f'<path d="M138 166 L150 188 L162 166 Z" fill="{SKIN_SHADE}" stroke-width="1.5"/>'
            f'<path d="M136 164 L150 188 L140 194 L126 170 Z M164 164 L150 188 L160 194 L174 170 Z" fill="{S_CLOTH}" stroke-width="2"/>'
            # the placket with buttons down to the crotch
            f'<path d="M150 190 L150 278" fill="none" stroke="{S_SEAM}" stroke-width="2"/>'
            + "".join(
                f'<circle cx="150" cy="{y}" r="2.5" fill="{S_SEAM}" stroke="none"/>'
                for y in (204, 226, 244)
            )
            # a chest pocket with a pencil, the belt with a buckle
            + f'<rect x="164" y="198" width="7" height="14" rx="2" fill="#d4b24a" stroke-width="1.5"/>'
            f'<path d="M158 206 L180 206 L180 228 L158 228 Z" fill="{S_CLOTH_SHADE}" stroke-width="2"/>'
            f'<path d="M157 204 L181 204 L181 212 L169 215 L157 212 Z" fill="{S_CLOTH}" stroke-width="2"/>'
            + belt(113, 74)
            + f'<rect x="143" y="252" width="14" height="14" rx="2" fill="#c9b27a" stroke-width="2"/>'
            f'<path d="M150 266 L150 278" fill="none" stroke="{S_SEAM}" stroke-width="2"/>'
        )
    elif view == "side":
        torso = (
            f'<rect x="{f(142)}" y="142" width="20" height="28" fill="{SKIN_SHADE}"/>'
            f'<path d="M124 172 Q150 160 176 170 Q182 176 181 200 L180 280 L120 280 Q118 220 124 172 Z" fill="{S_CLOTH}"/>'
            f'<path d="M160 164 L178 172 L170 186 Z" fill="{S_CLOTH}" stroke-width="2"/>'
            f'<path d="M177 188 L178 276" fill="none" stroke="{S_SEAM}" stroke-width="2"/>'
            f'<rect x="162" y="192" width="6" height="12" rx="2" fill="#d4b24a" stroke-width="1.5"/>'
            f'<path d="M156 200 L176 200 L176 222 L156 222 Z" fill="{S_CLOTH_SHADE}" stroke-width="2"/>'
            + belt(120, 61)
        )
    else:
        torso = (
            f'<rect x="{f(cx - 10)}" y="144" width="20" height="26" fill="{SKIN_SHADE}"/>'
            f'<path d="M112 172 Q150 160 188 172 L187 280 L113 280 Z" fill="{S_CLOTH}"/>'
            f'<path d="M132 166 Q150 178 168 166" fill="none" stroke="{S_SEAM}" stroke-width="5"/>'
            f'<path d="M114 198 Q150 206 186 198" fill="none" stroke="{S_SEAM}" stroke-width="2"/>'
            + belt(113, 74)
            + f'<path d="M150 264 L150 280" fill="none" stroke="{S_SEAM}" stroke-width="2"/>'
        )
    hair = S_HAIR
    goggles = (
        f'<path d="M{f(cx - 34)} 74 Q150 66 {f(cx + 34)} 74" fill="none" stroke="{LEATHER}" stroke-width="9"/>'
        f'<path d="M{f(cx - 34)} 74 Q150 66 {f(cx + 34)} 74" fill="none" stroke-width="1.5"/>'
        f'<circle cx="{f(cx - 15)}" cy="70" r="12" fill="#b08a3a"/><circle cx="{f(cx + 15)}" cy="70" r="12" fill="#b08a3a"/>'
        f'<circle cx="{f(cx - 15)}" cy="70" r="7" fill="#7da1a0" stroke-width="1.5"/><circle cx="{f(cx + 15)}" cy="70" r="7" fill="#7da1a0" stroke-width="1.5"/>'
    )
    if view == "front":
        head = (
            f'<ellipse cx="{f(cx - rx - 1)}" cy="{f(cy + 4)}" rx="7" ry="11" fill="{SKIN}"/><ellipse cx="{f(cx + rx + 1)}" cy="{f(cy + 4)}" rx="7" ry="11" fill="{SKIN}"/>'
            f'<path d="M{f(cx - rx)} {f(cy)} Q{f(cx - rx - 2)} 56 150 54 Q{f(cx + rx + 2)} 56 {f(cx + rx)} {f(cy)} Q{f(cx + rx)} {f(cy + ry + 4)} 150 {f(cy + ry + 8)} Q{f(cx - rx)} {f(cy + ry + 4)} {f(cx - rx)} {f(cy)} Z" fill="{SKIN}"/>'
            # tousled hair: a cap with tufts
            f'<path d="M{f(cx - rx - 3)} 96 Q{f(cx - rx - 8)} 60 128 48 Q140 40 152 46 Q168 40 176 50 Q{f(cx + rx + 8)} 62 {f(cx + rx + 3)} 98 Q{f(cx + rx - 2)} 78 170 70 L168 56 L158 64 Q150 62 130 70 Q{f(cx - rx + 2)} 80 {f(cx - rx - 3)} 96 Z" fill="{hair}"/>'
            f'<path d="M124 96 Q134 90 144 94 M156 94 Q166 90 176 96" fill="none" stroke="{hair}" stroke-width="4"/>'
            + eyes_front(150, 104, 14)
            + f'<path d="M150 106 Q156 120 151 124 Q146 124 144 121" fill="{SKIN_SHADE}" stroke-width="1.5"/>'
            + mouths(150, 134)
            + f'<path d="M150 123 Q140 118 131 124 Q126 132 134 132 Q143 131 150 127 Q157 131 166 132 Q174 132 169 124 Q160 118 150 123 Z" fill="{S_TACHE}" stroke-width="2"/>'
            + goggles
        )
        head = f'<g id="head" {ST}>\n  {head}\n</g>\n'
    elif view == "side":
        head = (
            f'<path d="M120 98 Q118 54 152 54 Q184 56 186 94 L188 106 Q202 112 198 122 Q194 126 188 125 L188 132 Q184 148 158 148 Q128 146 122 128 Q118 116 120 98 Z" fill="{SKIN}"/>'
            f'<path d="M116 100 Q112 60 134 48 Q152 40 172 50 Q186 60 184 84 Q170 66 150 66 Q130 68 124 100 Z" fill="{hair}"/>'
            f'<ellipse cx="142" cy="106" rx="8" ry="12" fill="{SKIN}"/>'
            f'<path d="M138 104 Q142 100 146 106 Q144 112 140 112" fill="none" stroke="{SKIN_SHADE}" stroke-width="1.5"/>'
            f'<g id="eyes-open"><ellipse cx="174" cy="102" rx="6" ry="6" fill="#fff"/><circle cx="177" cy="103" r="3.4" fill="{LINE}" stroke="none"/></g>\n  '
            f'<g id="eyes-closed" style="display:none" fill="none" stroke-width="3"><path d="M168 103 Q175 109 182 103"/></g>\n  '
            f'<path d="M164 92 Q174 87 184 92" fill="none" stroke="{hair}" stroke-width="4"/>'
            + side_mouth(182, 135)
            + f'<path d="M190 124 Q197 127 196 132 Q190 135 180 132 Q172 132 168 127 Q176 121 190 124 Z" fill="{S_TACHE}" stroke-width="2"/>'
            + f'<path d="M122 78 Q154 66 188 80" fill="none" stroke="{LEATHER}" stroke-width="9"/><path d="M122 78 Q154 66 188 80" fill="none" stroke-width="1.5"/>'
            f'<ellipse cx="170" cy="72" rx="11" ry="13" fill="#b08a3a"/><ellipse cx="172" cy="72" rx="6" ry="8" fill="#7da1a0" stroke-width="1.5"/>'
        )
        head = f'<g id="head" {ST}>\n  {head}\n</g>\n'
    else:
        head = (
            f'<ellipse cx="{f(cx - rx - 1)}" cy="{f(cy + 4)}" rx="7" ry="11" fill="{SKIN}"/><ellipse cx="{f(cx + rx + 1)}" cy="{f(cy + 4)}" rx="7" ry="11" fill="{SKIN}"/>'
            f'<path d="M{f(cx - rx)} {f(cy)} Q{f(cx - rx - 2)} 56 150 54 Q{f(cx + rx + 2)} 56 {f(cx + rx)} {f(cy)} Q{f(cx + rx)} {f(cy + ry + 4)} 150 {f(cy + ry + 8)} Q{f(cx - rx)} {f(cy + ry + 4)} {f(cx - rx)} {f(cy)} Z" fill="{hair}"/>'
            f'<path d="M{f(cx - rx)} 80 Q150 92 {f(cx + rx)} 80" fill="none" stroke="{LEATHER}" stroke-width="9"/><path d="M{f(cx - rx)} 80 Q150 92 {f(cx + rx)} 80" fill="none" stroke-width="1.5"/>'
            f'<rect x="144" y="82" width="12" height="12" rx="2" fill="#c9a24a" stroke-width="1.5"/>'
            f'<path d="M128 128 Q150 142 172 128" fill="none" stroke="#5c4c34" stroke-width="2"/>'
        )
        head = f'<g id="head" {ST}>\n  {head}\n</g>\n'
    note = {
        "front": "Redrawn over his sheet (art/reference/heroes/stepan.jpg), then by his word 2026-12-24: goggles on tousled brown hair, a dark moustache, a grey coverall with a chest pocket and a belt, brown boots.",
        "side": "The side view of stepan.svg over his side profile; looks right, mirrored to walk left.",
        "back": "The back view of stepan.svg over his rear view: the goggle strap, the coverall's yoke and belt.",
    }[view]
    out = (
        group("leg-back", legb)
        + group("arm-back", ax("back"))
        + group("body", torso)
        + head
        + group("leg-front", legf)
        + group("arm-front", ax("front"))
    )
    return svg(
        "stepan",
        view,
        "кум Степан" + {"front": "", "side": ", збоку", "back": ", ззаду"}[view],
        note,
        out,
    )


def side_mouth(x: float, y: float, lips: str | None = None) -> str:
    stroke = f' stroke="{lips}"' if lips else ""
    return (
        f'<g id="mouth-closed"><path d="M{f(x - 8)} {f(y + 1)} Q{f(x)} {f(y + 5)} {f(x + 6)} {f(y)}" fill="none" stroke-width="3"{stroke}/></g>\n  '
        f'<g id="mouth-open" style="display:none"><ellipse cx="{f(x)}" cy="{f(y + 1)}" rx="6" ry="6" fill="#6b1f1f"/></g>\n  '
        f'<g id="mouth-wide" style="display:none"><path d="M{f(x - 10)} {f(y - 5)} Q{f(x)} {f(y - 4)} {f(x + 6)} {f(y - 5)} Q{f(x + 6)} {f(y + 14)} {f(x - 2)} {f(y + 14)} Q{f(x - 10)} {f(y + 14)} {f(x - 10)} {f(y - 5)} Z" fill="#6b1f1f"/>'
        f'<path d="M{f(x - 7)} {f(y + 6)} Q{f(x - 2)} {f(y + 3)} {f(x + 3)} {f(y + 6)} Q{f(x + 1)} {f(y + 12)} {f(x - 2)} {f(y + 12)} Q{f(x - 6)} {f(y + 12)} {f(x - 7)} {f(y + 6)} Z" fill="#e06666" stroke="none"/></g>'
    )


# ---- Одарка ---------------------------------------------------------------------------------

O_CLOTH, O_CLOTH_SHADE = "#2b2b30", "#1e1e22"  # black trousers
O_BOOT, O_BOOT_SHADE = "#1f1f24", "#3a3a40"
O_HAIR, O_HAIR_SHADE = "#7b4f35", "#5e3a26"
PINK, GREEN, RED = "#e58aa6", "#6f9a6a", "#9c2f3f"
SASH, SASH_SHADE = "#a07a56", "#7a5a3c"


def odarka(view: str) -> str:
    s = SPECS["odarka"]
    cx, cy, rx, ry = s["head"]
    toe_f = 1 if view != "back" else 0
    legf = leg(
        "odarka",
        150 + s["hx"] if view != "side" else SIDE_X[0],
        toe_f,
        side=view == "side",
        cloth=O_CLOTH,
        cloth_shade=O_CLOTH_SHADE,
        boot=O_BOOT,
        boot_shade=O_BOOT_SHADE,
        kind="heel",
    )
    legb = leg(
        "odarka",
        150 - s["hx"] if view != "side" else SIDE_X[1],
        (-1 if view == "front" else (1 if view == "side" else 0)),
        side=view == "side",
        cloth=O_CLOTH,
        cloth_shade=O_CLOTH_SHADE,
        boot=O_BOOT,
        boot_shade=O_BOOT_SHADE,
        kind="heel",
    )
    ax = lambda w: arm(
        "odarka",
        w,
        sleeve=WHITE if w == "front" else WHITE_SHADE,
        shade=WHITE_SHADE,
        cuff="#d98aa0",
        hand=SKIN if w == "front" else SKIN_SHADE,
        puff=4,
        view=view,
    )  # noqa: E731
    flowers = lambda x, y: (  # noqa: E731
        f'<circle cx="{f(x)}" cy="{f(y)}" r="7" fill="{PINK}" stroke-width="1.5"/><circle cx="{f(x)}" cy="{f(y)}" r="3" fill="#f6c3d2" stroke="none"/>'
        f'<path d="M{f(x - 9)} {f(y + 6)} Q{f(x - 12)} {f(y + 12)} {f(x - 5)} {f(y + 11)} M{f(x + 9)} {f(y + 6)} Q{f(x + 12)} {f(y + 12)} {f(x + 5)} {f(y + 11)}" fill="{GREEN}" stroke-width="1.5"/>'
    )
    if view == "front":
        torso = (
            f'<rect x="{f(cx - 10)}" y="154" width="20" height="26" fill="{SKIN_SHADE}"/>'
            f'<path d="M112 182 Q150 170 188 182 Q194 232 196 290 L104 290 Q106 232 112 182 Z" fill="{WHITE}"/>'
            f'<path d="M132 176 Q150 196 168 176" fill="none" stroke="{PINK}" stroke-width="3"/>'
            + flowers(138, 204)
            + flowers(160, 206)
            + flowers(150, 222)
            + flowers(124, 232)
            + flowers(176, 232)
            + f'<path d="M104 290 L196 290" fill="none" stroke="{PINK}" stroke-width="2" stroke-dasharray="5 3"/>'
            # the sash, with a knot and two ends hanging
            f'<path d="M106 240 L194 240 L196 262 L104 262 Z" fill="{SASH}"/>'
            f'<path d="M106 246 L194 246 M106 256 L194 256" fill="none" stroke="{SASH_SHADE}" stroke-width="1.5" stroke-dasharray="6 3"/>'
            f'<path d="M158 250 L184 276 L176 292 L162 270 Z M158 250 L170 284 L158 288 L150 262 Z" fill="{RED}" stroke-width="2"/>'
            f'<circle cx="158" cy="252" r="7" fill="{RED}"/>'
        )
    elif view == "side":
        torso = (
            f'<rect x="142" y="152" width="20" height="30" fill="{SKIN_SHADE}"/>'
            f'<path d="M122 182 Q150 170 176 180 Q190 196 184 230 Q184 262 182 290 L118 290 Q114 232 122 182 Z" fill="{WHITE}"/>'
            f'<path d="M166 176 Q178 180 182 194" fill="none" stroke="{PINK}" stroke-width="3"/>'
            + flowers(168, 210)
            + f'<path d="M118 240 L184 240 L184 262 L118 262 Z" fill="{SASH}"/>'
            f'<path d="M118 248 L184 248 M118 256 L184 256" fill="none" stroke="{SASH_SHADE}" stroke-width="1.5" stroke-dasharray="6 3"/>'
            f'<path d="M124 252 L112 280 L122 292 L130 268 Z" fill="{RED}" stroke-width="2"/>'
        )
    else:
        torso = (
            f'<rect x="{f(cx - 10)}" y="154" width="20" height="26" fill="{SKIN_SHADE}"/>'
            f'<path d="M112 182 Q150 170 188 182 Q194 232 196 290 L104 290 Q106 232 112 182 Z" fill="{WHITE}"/>'
            + flowers(176, 214)
            + flowers(124, 240)
            + f'<path d="M106 240 L194 240 L196 262 L104 262 Z" fill="{SASH}"/>'
            f'<path d="M106 246 L194 246 M106 256 L194 256" fill="none" stroke="{SASH_SHADE}" stroke-width="1.5" stroke-dasharray="6 3"/>'
            f'<path d="M142 262 L134 290 M158 262 L166 290" fill="none" stroke="{RED}" stroke-width="4"/>'
        )
    ear = lambda x: (  # noqa: E731
        f'<ellipse cx="{f(x)}" cy="{f(cy + 4)}" rx="6" ry="9" fill="{SKIN}"/>'
        f'<path d="M{f(x)} {f(cy + 12)} L{f(x)} {f(cy + 20)}" fill="none" stroke="#c9a24a" stroke-width="2"/><circle cx="{f(x)}" cy="{f(cy + 24)}" r="5" fill="#c9a24a" stroke-width="1.5"/>'
    )
    if view == "front":
        head = (
            ear(cx - rx - 1)
            + ear(cx + rx + 1)
            + f'<path d="M{f(cx - rx)} {f(cy)} Q{f(cx - rx)} 62 150 60 Q{f(cx + rx)} 62 {f(cx + rx)} {f(cy)} Q{f(cx + rx)} {f(cy + ry + 4)} 150 {f(cy + ry + 8)} Q{f(cx - rx)} {f(cy + ry + 4)} {f(cx - rx)} {f(cy)} Z" fill="{SKIN}"/>'
            # the bob: brown hair falling to the chin on both sides, a fringe across the forehead
            f'<path d="M{f(cx - rx - 5)} {f(cy + 24)} Q{f(cx - rx - 12)} 56 150 50 Q{f(cx + rx + 12)} 56 {f(cx + rx + 5)} {f(cy + 24)} L{f(cx + rx - 3)} {f(cy + 22)} Q{f(cx + rx - 2)} 84 172 76 Q150 70 128 76 Q{f(cx - rx + 2)} 84 {f(cx - rx + 3)} {f(cy + 22)} Z" fill="{O_HAIR}"/>'
            f'<path d="M132 78 Q150 66 168 78" fill="none" stroke="{O_HAIR_SHADE}" stroke-width="1.5"/>'
            f'<path d="M126 100 Q136 95 145 99 M155 99 Q164 95 174 100" fill="none" stroke="{O_HAIR_SHADE}" stroke-width="3"/>'
            + eyes_front(150, 108, 14, lash=True)
            + f'<path d="M150 110 Q155 122 151 126 Q146 126 144 123" fill="{SKIN_SHADE}" stroke-width="1.5"/>'
            + '<ellipse cx="132" cy="124" rx="6" ry="4" fill="#e89a8a" stroke="none" opacity=".6"/><ellipse cx="168" cy="124" rx="6" ry="4" fill="#e89a8a" stroke="none" opacity=".6"/>'
            + mouths(150, 136, lips=RED)
        )
    elif view == "side":
        head = (
            f'<path d="M122 108 Q118 62 152 60 Q184 62 186 98 L188 110 Q200 116 196 126 Q192 130 187 129 L187 136 Q184 152 160 152 Q130 150 124 130 Q120 120 122 108 Z" fill="{SKIN}"/>'
            f'<path d="M112 130 Q106 58 150 50 Q186 54 188 90 Q170 70 150 72 Q130 78 128 132 Q122 140 112 130 Z" fill="{O_HAIR}"/>'
            f'<path d="M132 74 Q150 66 170 76" fill="none" stroke="{O_HAIR_SHADE}" stroke-width="1.5"/>'
            f'<ellipse cx="143" cy="112" rx="7" ry="10" fill="{SKIN}"/><path d="M143 120 L143 128" fill="none" stroke="#c9a24a" stroke-width="2"/><circle cx="143" cy="132" r="5" fill="#c9a24a" stroke-width="1.5"/>'
            f'<g id="eyes-open"><ellipse cx="174" cy="108" rx="6" ry="6" fill="#fff"/><circle cx="177" cy="109" r="3.4" fill="{LINE}" stroke="none"/><path d="M180 104 L184 101" fill="none" stroke-width="2"/></g>\n  '
            f'<g id="eyes-closed" style="display:none" fill="none" stroke-width="3"><path d="M168 109 Q175 115 182 109"/></g>\n  '
            f'<path d="M164 98 Q174 93 184 98" fill="none" stroke="{O_HAIR_SHADE}" stroke-width="3"/>'
            + side_mouth(181, 140, lips=RED)
        )
    else:
        head = (
            ear(cx - rx - 1)
            + ear(cx + rx + 1)
            + f'<path d="M{f(cx - rx - 5)} {f(cy + 24)} Q{f(cx - rx - 12)} 56 150 50 Q{f(cx + rx + 12)} 56 {f(cx + rx + 5)} {f(cy + 24)} Q{f(cx + rx + 4)} {f(cy + 34)} 150 {f(cy + 36)} Q{f(cx - rx - 4)} {f(cy + 34)} {f(cx - rx - 5)} {f(cy + 24)} Z" fill="{O_HAIR}"/>'
            f'<path d="M122 80 Q150 70 178 80 M118 104 Q150 96 182 104" fill="none" stroke="{O_HAIR_SHADE}" stroke-width="1.5"/>'
        )
    head = f'<g id="head" {ST}>\n  {head}\n</g>\n'
    note = {
        "front": "Redrawn over her sheet (art/reference/heroes/odarka.jpg): brown bob, earrings, white blouse with pink roses, a patterned sash with a red knot, black trousers, black heeled ankle boots.",
        "side": "The side view of odarka.svg over her side profile; looks right, mirrored to walk left.",
        "back": "The back view of odarka.svg over her rear view: the bob, the sash ends.",
    }[view]
    out = (
        group("leg-back", legb)
        + group("arm-back", ax("back"))
        + group("body", torso)
        + head
        + group("leg-front", legf)
        + group("arm-front", ax("front"))
    )
    return svg(
        "odarka",
        view,
        "Одарка" + {"front": "", "side": ", збоку", "back": ", ззаду"}[view],
        note,
        out,
    )


# ---- Гриць Якович ---------------------------------------------------------------------------

H_CLOTH, H_CLOTH_SHADE = "#4a3426", "#382719"  # dark brown sharovary
H_BOOT, H_BOOT_SHADE = "#3a2a1e", "#52402f"
H_VEST, H_VEST_SHADE = "#4d524f", "#3a3f3c"
H_BLUE = "#2f4fa0"
STRAW, STRAW_SHADE = "#d9b96a", "#b8974a"
GREY = "#b8b8b4"


def stick(x: float, hand_y: float) -> str:
    """The knotty walking stick, planted on the ground, held at hand height (part of arm-back)."""
    return (
        f'<path d="M{f(x)} {f(hand_y - 26)} L{f(x + 2)} 397" fill="none" stroke="{LINE}" stroke-width="9"/>'
        f'<path d="M{f(x)} {f(hand_y - 26)} L{f(x + 2)} 397" fill="none" stroke="#7a4a2a" stroke-width="5"/>'
        f'<path d="M{f(x - 7)} {f(hand_y - 26)} Q{f(x)} {f(hand_y - 40)} {f(x + 9)} {f(hand_y - 28)}" fill="none" stroke="{LINE}" stroke-width="9"/>'
        f'<path d="M{f(x - 7)} {f(hand_y - 26)} Q{f(x)} {f(hand_y - 40)} {f(x + 9)} {f(hand_y - 28)}" fill="none" stroke="#7a4a2a" stroke-width="5"/>'
    )


def hryts(view: str) -> str:
    s = SPECS["hryts"]
    cx, cy, rx, ry = s["head"]
    wide = 4
    toe_f = 1 if view != "back" else 0
    legf = leg(
        "hryts",
        150 + s["hx"] if view != "side" else SIDE_X[0],
        toe_f,
        side=view == "side",
        cloth=H_CLOTH,
        cloth_shade=H_CLOTH_SHADE,
        boot=H_BOOT,
        boot_shade=H_BOOT_SHADE,
        wide=wide,
    )
    legb = leg(
        "hryts",
        150 - s["hx"] if view != "side" else SIDE_X[1],
        (-1 if view == "front" else (1 if view == "side" else 0)),
        side=view == "side",
        cloth=H_CLOTH,
        cloth_shade=H_CLOTH_SHADE,
        boot=H_BOOT,
        boot_shade=H_BOOT_SHADE,
        wide=wide,
    )
    sy = s["sy"]
    sf, sb = shoulders("hryts", view)
    hand_back_y = sy + s["arm"] + 4
    hold_x = (sb[0] - 15) if view != "side" else (SIDE_SH + 30)
    arm_b = arm(
        "hryts",
        "back",
        sleeve=WHITE_SHADE,
        shade=WHITE_SHADE,
        cuff=H_BLUE,
        hand=SKIN_SHADE,
        puff=8,
        view=view,
        extra=stick(hold_x, hand_back_y),
    )
    arm_f = arm(
        "hryts", "front", sleeve=WHITE, shade=WHITE_SHADE, cuff=H_BLUE, hand=SKIN, puff=8, view=view
    )

    def orn(x: float, y: float, w: float) -> str:
        return f'<path d="M{f(x)} {f(y)} L{f(x + w)} {f(y)}" fill="none" stroke="{H_BLUE}" stroke-width="5" stroke-dasharray="6 3"/>'

    if view == "front":
        torso = (
            f'<g transform="translate(0 12)"><rect x="{f(cx - 11)}" y="156" width="22" height="28" fill="{SKIN_SHADE}"/>'
            f'<path d="M104 184 Q150 170 196 184 L204 284 L96 284 Z" fill="{WHITE}"/>'
            f'<path d="M136 178 Q150 200 164 178 Z" fill="{H_BLUE}" stroke-width="1.5"/>'
            + orn(128, 190, 44)
            + orn(130, 200, 40)
            + f'<path d="M96 248 L204 248 L206 276 L94 276 Z" fill="#5a3a2a"/>'
            f'<path d="M96 258 L204 258" fill="none" stroke="#3a2a1e" stroke-width="1.5"/>'
            # the dark vest, open at the front
            f'<path d="M106 182 Q122 176 134 184 L130 250 L112 252 L108 224 Z M194 182 Q178 176 166 184 L170 250 L188 252 L192 224 Z" fill="{H_VEST}"/>'
            f'<path d="M134 184 L130 250 M166 184 L170 250" fill="none" stroke="{H_VEST_SHADE}" stroke-width="1.5"/>'
            f'<circle cx="150" cy="262" r="5" fill="#c9a24a" stroke-width="1.5"/></g>'
        )
    elif view == "side":
        torso = (
            f'<g transform="translate(0 12)"><rect x="141" y="154" width="22" height="30" fill="{SKIN_SHADE}"/>'
            f'<path d="M114 184 Q150 170 182 184 Q196 220 192 252 Q196 270 190 284 L110 284 Q104 220 114 184 Z" fill="{WHITE}"/>'
            f'<path d="M170 178 Q182 184 184 198" fill="none" stroke="{H_BLUE}" stroke-width="4"/>'
            f'<path d="M110 248 L192 248 L194 276 L108 276 Z" fill="#5a3a2a"/>'
            f'<path d="M116 186 Q150 176 178 188 L184 250 L112 252 Z" fill="{H_VEST}"/>'
            f'<path d="M150 180 L150 250" fill="none" stroke="{H_VEST_SHADE}" stroke-width="1.5"/></g>'
        )
    else:
        torso = (
            f'<g transform="translate(0 12)"><rect x="{f(cx - 11)}" y="156" width="22" height="28" fill="{SKIN_SHADE}"/>'
            f'<path d="M104 184 Q150 170 196 184 L204 284 L96 284 Z" fill="{WHITE}"/>'
            f'<path d="M104 184 Q150 170 196 184 L200 252 L100 252 Z" fill="{H_VEST}"/>'
            f'<path d="M150 178 L150 250" fill="none" stroke="{H_VEST_SHADE}" stroke-width="1.5"/>'
            f'<path d="M96 248 L204 248 L206 276 L94 276 Z" fill="#5a3a2a"/>'
            f'<path d="M96 258 L204 258" fill="none" stroke="#3a2a1e" stroke-width="1.5"/></g>'
        )
    c0 = cy - 12  # the head is drawn at its old height, then the group moves it down 12
    hat_front = (
        f'<ellipse cx="150" cy="82" rx="68" ry="15" fill="{STRAW}"/>'
        f'<path d="M108 82 Q106 58 150 56 Q194 58 192 82 Q150 90 108 82 Z" fill="{STRAW}"/>'
        f'<path d="M108 78 Q150 88 192 78" fill="none" stroke="#7a4a2a" stroke-width="6"/>'
        f'<path d="M92 84 Q150 96 208 84 M126 66 L130 80 M150 60 L150 82 M174 66 L170 80" fill="none" stroke="{STRAW_SHADE}" stroke-width="1.5"/>'
    )
    ears = (
        f'<ellipse cx="{f(cx - rx - 1)}" cy="{f(c0 + 2)}" rx="7" ry="11" fill="{SKIN}"/>'
        f'<ellipse cx="{f(cx + rx + 1)}" cy="{f(c0 + 2)}" rx="7" ry="11" fill="{SKIN}"/>'
    )
    face = (
        f'<path d="M{f(cx - rx)} {f(c0 - 6)} Q{f(cx - rx)} 76 150 74 Q{f(cx + rx)} 76 {f(cx + rx)} {f(c0 - 6)} '
        f'Q{f(cx + rx)} {f(c0 + ry + 2)} 150 {f(c0 + ry + 6)} Q{f(cx - rx)} {f(c0 + ry + 2)} {f(cx - rx)} {f(c0 - 6)} Z" fill="{{fill}}"/>'
    )
    if view == "front":
        head = (
            ears
            + face.format(fill=SKIN)
            + f'<path d="M{f(cx - rx)} {f(c0 - 8)} Q{f(cx - rx - 6)} {f(c0 + 8)} {f(cx - rx - 1)} {f(c0 + 14)} M{f(cx + rx)} {f(c0 - 8)} Q{f(cx + rx + 6)} {f(c0 + 8)} {f(cx + rx + 1)} {f(c0 + 14)}" fill="none" stroke="{GREY}" stroke-width="5"/>'
            + eyes_front(150, 106, 13)
            + f'<path d="M122 96 Q134 90 146 97 M154 97 Q166 90 178 96" fill="none" stroke="{GREY}" stroke-width="5"/>'
            + f'<path d="M150 108 Q157 120 151 124 Q145 124 143 121" fill="{SKIN_SHADE}" stroke-width="1.5"/>'
            # the big grey moustache hides the mouth line; the mouth sits under it
            + mouths(150, 138)
            + f'<path d="M150 124 Q132 120 118 128 Q112 136 120 142 Q134 138 150 130 Q166 138 180 142 Q188 136 182 128 Q168 120 150 124 Z" fill="{GREY}"/>'
            f'<path d="M126 132 Q138 130 148 128 M152 128 Q162 130 174 132" fill="none" stroke="#8a8a86" stroke-width="1.5"/>'
            + hat_front
        )
    elif view == "side":
        head = (
            f'<path d="M120 108 Q118 76 150 74 Q184 76 186 104 L188 114 Q200 120 196 128 Q192 132 187 131 L187 138 Q184 150 160 150 Q130 148 124 130 Q120 120 120 108 Z" fill="{SKIN}"/>'
            f'<path d="M118 108 Q112 122 124 130 Q128 122 126 106 Z" fill="{GREY}"/>'
            f'<ellipse cx="143" cy="110" rx="8" ry="12" fill="{SKIN}"/><path d="M139 108 Q143 104 147 110 Q145 116 141 116" fill="none" stroke="{SKIN_SHADE}" stroke-width="1.5"/>'
            f'<g id="eyes-open"><ellipse cx="174" cy="106" rx="6" ry="6" fill="#fff"/><circle cx="177" cy="107" r="3.4" fill="{LINE}" stroke="none"/></g>\n  '
            f'<g id="eyes-closed" style="display:none" fill="none" stroke-width="3"><path d="M168 107 Q175 113 182 107"/></g>\n  '
            f'<path d="M163 96 Q174 90 185 96" fill="none" stroke="{GREY}" stroke-width="5"/>'
            + side_mouth(180, 142)
            + f'<path d="M182 128 Q200 126 202 136 Q196 146 176 142 Q172 132 182 128 Z" fill="{GREY}"/>'
            + hat_front.replace('cx="150"', 'cx="148"')
        )
    else:
        head = (
            ears
            + face.format(fill=GREY)
            + f'<path d="M{f(cx - rx + 4)} {f(c0 + ry - 6)} Q150 {f(c0 + ry + 14)} {f(cx + rx - 4)} {f(c0 + ry - 6)}" fill="none" stroke="#8a8a86" stroke-width="1.5"/>'
            + hat_front
        )
    head = f'<g transform="translate(0 12)">{head}</g>'

    head = f'<g id="head" {ST}>\n  {head}\n</g>\n'
    note = {
        "front": "Redrawn over his sheet (art/reference/heroes/hryts.jpg): straw hat, big grey moustache, white shirt with a blue ornament, dark vest, dark sash, baggy trousers, boots, a knotty stick in the back hand (rig: holds).",
        "side": "The side view of hryts.svg over his side profile; looks right, mirrored to walk left.",
        "back": "The back view of hryts.svg over his rear view: the hat, the vest.",
    }[view]
    out = (
        group("leg-back", legb)
        + group("arm-back", arm_b)
        + group("body", torso)
        + head
        + group("leg-front", legf)
        + group("arm-front", arm_f)
    )
    return svg(
        "hryts",
        view,
        "дід Гриць Якович" + {"front": "", "side": ", збоку", "back": ", ззаду"}[view],
        note,
        out,
    )


HEROES_DRAWN = {"stepan": stepan, "odarka": odarka, "hryts": hryts}
SUFFIX = {"front": "", "side": "-side", "back": "-back"}


def write_all() -> list[Path]:
    paths = []
    for key, draw in HEROES_DRAWN.items():
        for view, suffix in SUFFIX.items():
            path = HEROES / f"{key}{suffix}.svg"
            path.write_text(draw(view), encoding="utf-8")
            paths.append(path)
    return paths


def sheet(key: str) -> Path:
    """`art/drawn/sheets/<key>-views.png`: front, side and back side by side."""
    out = SHEETS / f"{key}-views.png"
    names = {
        "front": "front (toward the viewer)",
        "side": "side (mirrored to go left)",
        "back": "back (away from the viewer)",
    }
    cells = "".join(
        f'<div style="text-align:center"><img src="file://{HEROES / (key + SUFFIX[v] + ".svg")}" width="420"><br>{names[v]}</div>'
        for v in SUFFIX
    )
    html = f'<html><body style="margin:0;background:#e8f0df;font:28px sans-serif;display:flex;gap:30px;padding:20px 30px">{cells}</body></html>'
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "sheet.html"
        page.write_text(html, encoding="utf-8")
        subprocess.run(
            [
                "google-chrome",
                "--headless",
                "--no-sandbox",
                "--disable-gpu",
                "--allow-file-access-from-files",
                f"--screenshot={out}",
                "--window-size=1400,640",
                f"file://{page}",
            ],
            check=True,
            capture_output=True,
        )
    return out


if __name__ == "__main__":
    for p in write_all():
        print(p.relative_to(ROOT))
    if "--sheet" in sys.argv:
        for k in HEROES_DRAWN:
            print(sheet(k).relative_to(ROOT))
