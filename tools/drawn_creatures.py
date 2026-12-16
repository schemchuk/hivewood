# ruff: noqa: E501, E731, F841
"""Чорт and Гнідко in every view (T45, T46, ADR 009).

    python3 tools/drawn_creatures.py            # writes art/drawn/heroes/<id>[-side|-back].svg
    python3 tools/drawn_creatures.py --sheet    # also art/drawn/sheets/<id>-views.png

The faces are drawn as vectors (T70; until then photo cuts from his sheets, which read as real
public figures): recognisable by caricature only. The rest of the
body is redrawn as SVG over his sheets: the same canvas (300 x 400, feet on y = 398), outline and flat fills with one shade tone as the
other heroes (`tools/drawn_humans.py`). Чорт is a human build in the dark suit of his walk cycle,
with horns inside `head`, a red `tail` (turns around its root) and a `trident` he holds in the
back hand (the rig says `holds`). Гнідко is a quadruped: `leg-front-a/b`, `leg-back-a/b` (a is
the near leg, b the far one), `mane`, `tail`, a head with glasses; his side view is the walking
one, the front and the rear are drawn for walking toward and away. The side view looks right.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drawn_humans as dh  # noqa: E402
from drawn_humans import LINE, SKIN, SKIN_SHADE, ST, WHITE, f, group  # noqa: E402

ROOT = dh.ROOT
HEROES = dh.HEROES
RED, RED_SHADE = "#b13a35", "#8a2a27"
HORN, HORN_SHADE = "#9a2f2f", "#6e1f1f"
SUIT, SUIT_SHADE = "#3b3f47", "#2c2f36"
TROUSERS = "#34383f"
HOOF, HOOF_SHADE = "#2e2a2a", "#4a4242"

# ---- чорт ---------------------------------------------------------------------------------

CHORT = dict(
    neck=(150, 152),
    sy=182,
    sw=34,
    hy=278,
    hx=16,
    knee=328,
    ya=366,
    arm=70,
    head=(150, 108, 33, 41),
    tail_root=(150, 270),
    sd=29,
    lw=27,
    wb=24,
)
dh.SPECS["chort"] = dict(
    neck=CHORT["neck"],
    sy=CHORT["sy"],
    sw=CHORT["sw"],
    hy=CHORT["hy"],
    hx=CHORT["hx"],
    knee=CHORT["knee"],
    ya=CHORT["ya"],
    arm=CHORT["arm"],
    head=CHORT["head"],
    tt=36,
    tb=38,
    ty=170,
    by=274,
    lw=CHORT["lw"],
    wb=CHORT["wb"],
    sd=CHORT["sd"],
)


def hoof(x: float, toe: int, ya: float) -> str:
    """A cloven hoof under a trouser leg: a dark foot with a red tuft above it."""

    def ox(dx: float) -> float:
        return x + toe * dx

    if toe == 0:
        return (
            f'<path d="M{f(x - 13)} {f(ya - 4)} L{f(x + 13)} {f(ya - 4)} L{f(x + 15)} 392 Q{f(x + 15)} 398 {f(x + 8)} 398 L{f(x - 8)} 398 Q{f(x - 15)} 398 {f(x - 15)} 392 Z" fill="{HOOF}"/>'
            f'<path d="M{f(x)} 386 L{f(x)} 398" fill="none" stroke="{HOOF_SHADE}" stroke-width="2"/>'
            f'<path d="M{f(x - 12)} {f(ya - 6)} Q{f(x)} {f(ya + 4)} {f(x + 12)} {f(ya - 6)}" fill="{RED}" stroke-width="2"/>'
        )
    return (
        f'<path d="M{f(ox(-12))} {f(ya - 4)} L{f(ox(12))} {f(ya - 4)} L{f(ox(14))} {f(ya + 6)} L{f(ox(26))} 390 Q{f(ox(30))} 398 {f(ox(20))} 398 L{f(ox(-12))} 398 Q{f(ox(-16))} 396 {f(ox(-14))} 388 Z" fill="{HOOF}"/>'
        f'<path d="M{f(ox(10))} 388 L{f(ox(14))} 398" fill="none" stroke="{HOOF_SHADE}" stroke-width="2"/>'
        f'<path d="M{f(ox(-12))} {f(ya - 6)} Q{f(x)} {f(ya + 4)} {f(ox(12))} {f(ya - 6)}" fill="{RED}" stroke-width="2"/>'
    )


def chort_leg(x: float, toe: int, side: bool, shade: bool) -> str:
    s = dh.SPECS["chort"]
    top, ya = s["hy"] - 8, s["ya"]
    wt = s["lw"] * (0.8 if side else 1.0)
    wb = s["wb"] * (0.85 if side else 1.0)
    cloth = "#2c3036" if shade else TROUSERS
    return (
        f'<path d="M{f(x - wt / 2)} {f(top + 7)} Q{f(x - wt / 2)} {f(top)} {f(x - wt / 2 + 8)} {f(top)} L{f(x + wt / 2 - 8)} {f(top)} Q{f(x + wt / 2)} {f(top)} {f(x + wt / 2)} {f(top + 7)} L{f(x + wb / 2)} {f(ya)} L{f(x - wb / 2)} {f(ya)} Z" fill="{cloth}"/>'
        f'<path d="M{f(x + wt / 6)} {f(top + 2)} L{f(x + wb / 6)} {f(ya)}" fill="none" stroke="{SUIT_SHADE}" stroke-width="1.5"/>'
        + hoof(x, toe, ya)
    )


def tail_path(pts: list[tuple[float, float]], tip: tuple[float, float], flip: int = 1) -> str:
    """A red tail: a thick curve through the points, with a spade at the tip."""
    d = f"M{f(pts[0][0])} {f(pts[0][1])} " + " ".join(
        f"Q{f(a)} {f(b)} {f(c)} {f(e)}"
        for (a, b), (c, e) in zip(pts[1::2], pts[2::2], strict=False)
    )
    x, y = tip
    return (
        f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="12"/>'
        f'<path d="{d}" fill="none" stroke="{RED}" stroke-width="7"/>'
        f'<path d="M{f(x)} {f(y)} L{f(x + 9 * flip)} {f(y - 10)} L{f(x + 2 * flip)} {f(y - 3)} L{f(x + 2 * flip)} {f(y - 16)} L{f(x - 5 * flip)} {f(y - 4)} Z" fill="{RED}" stroke-width="2.5"/>'
    )


def trident(x: float, hand_y: float, tilt: float = 0.0) -> str:
    """The trident planted on the ground, held by a fist at hand height (a part of its own)."""
    top = 70
    return (
        f'<path d="M{f(x)} {top} L{f(x + tilt)} 397" fill="none" stroke="{LINE}" stroke-width="8"/>'
        f'<path d="M{f(x)} {top} L{f(x + tilt)} 397" fill="none" stroke="#6a5a4a" stroke-width="4"/>'
        f'<path d="M{f(x - 16)} {top - 24} L{f(x - 16)} {top - 4} Q{f(x - 16)} {top + 8} {f(x)} {top + 8} Q{f(x + 16)} {top + 8} {f(x + 16)} {top - 4} L{f(x + 16)} {top - 24}" fill="none" stroke="{LINE}" stroke-width="8"/>'
        f'<path d="M{f(x)} {top + 8} L{f(x)} {top - 30}" fill="none" stroke="{LINE}" stroke-width="8"/>'
        f'<path d="M{f(x - 16)} {top - 24} L{f(x - 16)} {top - 4} Q{f(x - 16)} {top + 8} {f(x)} {top + 8} Q{f(x + 16)} {top + 8} {f(x + 16)} {top - 4} L{f(x + 16)} {top - 24}" fill="none" stroke="#8d8d8b" stroke-width="3.5"/>'
        f'<path d="M{f(x)} {top + 8} L{f(x)} {top - 30}" fill="none" stroke="#8d8d8b" stroke-width="3.5"/>'
        f'<path d="M{f(x - 16)} {top - 24} l-4 -8 M{f(x)} {top - 30} l-4 -8 M{f(x + 16)} {top - 24} l-4 -8" fill="none" stroke="{LINE}" stroke-width="2"/>'
        f'<ellipse cx="{f(x + tilt * (hand_y - top) / (397 - top))}" cy="{f(hand_y)}" rx="11" ry="12" fill="{SKIN}"/>'
        f'<path d="M{f(x - 8)} {f(hand_y - 4)} h16 M{f(x - 8)} {f(hand_y + 4)} h16" fill="none" stroke="{SKIN_SHADE}" stroke-width="1.5"/>'
    )


# ---- faces, drawn (T70) --------------------------------------------------------------------
# The faces were photo cuts from his sheets until T70; on screen they read as real public
# figures (a TikTok strike risk). Now they are vectors like Опанас and Одарка, recognisable by
# caricature only: the чорт's bald dome, small narrow eyes and tight mouth; Гнідко's long face,
# massive glasses and glum mouth.
HAIR_FRINGE = "#b3a58f"  # the чорт's thin fair fringe
MUZZLE = "#b9b9bd"  # Гнідко's lighter muzzle
DARK_MOUTH = "#6b1f1f"


def stern(mouth: str, closed: str) -> str:
    """The open and wide mouths of `mouth`, with `closed` (a path) as the shut one."""
    rest = mouth[mouth.index("</g>") + 4 :]
    return f'<g id="mouth-closed">{closed}</g>{rest}'


def narrow_eyes(cx: float, y: float, gap: float, rx: float, ry: float, lid: str) -> str:
    """Small eyes under heavy lids: a white almond, a pupil and a lid line over the top."""
    open_ = "".join(
        f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(rx)}" ry="{f(ry)}" fill="#fff"/>'
        f'<circle cx="{f(x + 0.5)}" cy="{f(y + 0.6)}" r="{f(min(ry, 3.2))}" fill="{LINE}" stroke="none"/>'
        f'<path d="M{f(x - rx - 1.5)} {f(y - ry * 0.2)} Q{f(x)} {f(y - ry - 2.5)} {f(x + rx + 1.5)} {f(y - ry * 0.2)}" fill="{lid}" stroke-width="2.5"/>'
        for x in (cx - gap, cx + gap)
    )
    closed = "".join(
        f'<path d="M{f(x - rx)} {f(y)} Q{f(x)} {f(y + rx * 0.8)} {f(x + rx)} {f(y)}"/>'
        for x in (cx - gap, cx + gap)
    )
    return f'<g id="eyes-open">{open_}</g>\n  <g id="eyes-closed" style="display:none" fill="none" stroke-width="3">{closed}</g>\n  '


def chort_head(view: str) -> str:
    """The чорт's face, drawn: a bald egg of a head with a thin fair fringe over pointed ears,
    small close-set eyes under heavy lids, a short nose and a tight, flat mouth; horns."""
    if view == "front":
        ear = lambda x, d: (
            f'<path d="M{f(x)} 98 L{f(x + d * 26)} 80 L{f(x + d * 4)} 124 Z" fill="{SKIN}"/>'
            f'<path d="M{f(x + d * 4)} 100 L{f(x + d * 17)} 90 L{f(x + d * 6)} 114" fill="none" stroke="{SKIN_SHADE}" stroke-width="2"/>'
        )
        horn = lambda x, d: (
            f'<path d="M{f(x)} 70 Q{f(x + d * 4)} 44 {f(x + d * 20)} 38 Q{f(x + d * 10)} 50 {f(x + d * 12)} 74 Z" fill="{HORN}"/>'
            f'<path d="M{f(x + d * 2)} 66 Q{f(x + d * 8)} 50 {f(x + d * 16)} 42" fill="none" stroke="{HORN_SHADE}" stroke-width="1.5"/>'
        )
        return (
            ear(118, -1)
            + ear(182, 1)
            + f'<path d="M150 54 Q186 54 187 96 Q187 126 171 142 Q161 153 150 153 Q139 153 129 142 Q113 126 113 96 Q114 54 150 54 Z" fill="{SKIN}"/>'
            # the fringe: thin fair hair low on the sides only, the dome bare
            + f'<path d="M114 106 Q111 84 120 72 Q118 90 124 108 Z M186 106 Q189 84 180 72 Q182 90 176 108 Z" fill="{HAIR_FRINGE}" stroke-width="2"/>'
            + f'<path d="M134 68 Q150 63 166 68 M138 75 Q150 71 162 75" fill="none" stroke="{SKIN_SHADE}" stroke-width="1.5"/>'
            # cheekbones and the lines from the nose down
            + f'<path d="M124 118 Q128 126 134 128 M176 118 Q172 126 166 128" fill="none" stroke="{SKIN_SHADE}" stroke-width="1.8"/>'
            + f'<path d="M140 120 Q136 132 140 140 M160 120 Q164 132 160 140" fill="none" stroke="{SKIN_SHADE}" stroke-width="1.5"/>'
            + f'<path d="M130 92 Q138 89 145 92 M155 92 Q162 89 170 92" fill="none" stroke="{HAIR_FRINGE}" stroke-width="3.5"/>'
            + narrow_eyes(150, 101, 12, 6, 3.6, SKIN)
            + f'<path d="M150 103 Q155 114 152 119 Q148 121 145 118" fill="{SKIN_SHADE}" stroke-width="1.5"/>'
            + stern(
                dh.mouths(150, 133),
                '<path d="M141 133 Q150 131 159 133" fill="none" stroke-width="3"/>',
            )
            + horn(128, -1)
            + horn(172, 1)
        )
    horn = lambda x, d, fill: (
        f'<path d="M{f(x)} 72 Q{f(x + d * 4)} 46 {f(x + d * 20)} 40 Q{f(x + d * 10)} 52 {f(x + d * 12)} 76 Z" fill="{fill}"/>'
    )
    return (
        horn(132, -1, HORN_SHADE)
        + f'<path d="M122 100 Q118 56 154 56 Q186 58 188 96 L190 106 Q198 112 195 119 Q192 124 187 123 L187 130 Q184 146 162 150 Q130 150 124 128 Q120 116 122 100 Z" fill="{SKIN}"/>'
        + f'<path d="M120 114 Q116 92 126 80 Q124 98 132 116 Z" fill="{HAIR_FRINGE}" stroke-width="2"/>'
        + f'<path d="M138 98 L118 80 L140 122 Z" fill="{SKIN}"/>'
        + f'<path d="M136 102 L125 90 L138 114" fill="none" stroke="{SKIN_SHADE}" stroke-width="2"/>'
        + f'<path d="M150 70 Q166 64 180 70" fill="none" stroke="{SKIN_SHADE}" stroke-width="1.5"/>'
        + f'<path d="M168 92 Q175 89 182 92" fill="none" stroke="{HAIR_FRINGE}" stroke-width="3.5"/>'
        + f'<g id="eyes-open"><ellipse cx="175" cy="100" rx="5" ry="3.6" fill="#fff"/><circle cx="177" cy="100.6" r="3" fill="{LINE}" stroke="none"/>'
        f'<path d="M169 99 Q175 94 181.5 99" fill="{SKIN}" stroke-width="2.5"/></g>\n  '
        f'<g id="eyes-closed" style="display:none" fill="none" stroke-width="3"><path d="M169 101 Q175 106 181 101"/></g>\n  '
        + f'<path d="M170 122 Q172 128 178 128" fill="none" stroke="{SKIN_SHADE}" stroke-width="1.8"/>'
        + stern(
            dh.side_mouth(181, 134), '<path d="M175 135 L184 134" fill="none" stroke-width="3"/>'
        )
        + horn(168, 1, HORN)
    )


def gnidko_head(view: str) -> str:
    """Гнідко's face, drawn: a long grey horse face, a dark forelock, small tired eyes behind
    massive square glasses, a pale muzzle and a glum mouth."""
    if view == "front":
        ear = lambda x, d: (
            f'<path d="M{f(x)} 34 L{f(x + d * 8)} 2 L{f(x + d * 22)} 30 Z" fill="{GREY}"/>'
            f'<path d="M{f(x + d * 4)} 30 L{f(x + d * 9)} 10 L{f(x + d * 16)} 28" fill="none" stroke="{GREY_SHADE}" stroke-width="2"/>'
        )
        lens = lambda x: (
            f'<rect x="{f(x - 15)}" y="60" width="30" height="24" rx="6" fill="#e8f0f0" fill-opacity=".25" stroke="{GLASS}" stroke-width="4"/>'
        )
        return (
            ear(130, -1)
            + ear(170, 1)
            + f'<path d="M150 20 Q184 20 184 54 Q184 84 174 108 Q169 120 175 134 Q179 162 150 164 Q121 162 125 134 Q131 120 126 108 Q116 84 116 54 Q116 20 150 20 Z" fill="{GREY}"/>'
            + f'<path d="M126 132 Q124 160 150 162 Q176 160 174 132 Q164 124 150 124 Q136 124 126 132 Z" fill="{MUZZLE}" stroke-width="2"/>'
            + f'<ellipse cx="140" cy="142" rx="4" ry="6" fill="{LINE}" stroke="none"/><ellipse cx="160" cy="142" rx="4" ry="6" fill="{LINE}" stroke="none"/>'
            # long furrows down the face, a heavy frowning brow
            + f'<path d="M132 92 Q134 110 132 124 M168 92 Q166 110 168 124" fill="none" stroke="{GREY_SHADE}" stroke-width="2"/>'
            + f'<path d="M138 46 Q150 42 162 46" fill="none" stroke="{GREY_SHADE}" stroke-width="1.5"/>'
            + f'<path d="M124 60 Q134 54 144 60 M156 60 Q166 54 176 60" fill="none" stroke="{MANE}" stroke-width="4"/>'
            + f'<path d="M138 18 Q150 4 164 20 Q160 34 152 30 Q146 38 140 30 Q134 28 138 18 Z" fill="{MANE}" stroke-width="2"/>'
            + narrow_eyes(150, 73, 15, 7.5, 5, GREY)
            + lens(135)
            + lens(165)
            + f'<path d="M144 70 Q150 65 156 70" fill="none" stroke="{GLASS}" stroke-width="3.5"/>'
            + f'<path d="M120 68 L114 64 M180 68 L186 64" fill="none" stroke="{GLASS}" stroke-width="3.5"/>'
            + stern(
                dh.mouths(150, 156),
                '<path d="M140 158 Q150 152 160 158" fill="none" stroke-width="3"/>',
            )
        )
    return (
        f'<path d="M224 50 L230 12 L240 46 Z" fill="{GREY_SHADE}"/>'
        f'<path d="M206 58 Q192 92 200 116 Q206 140 230 152 L248 162 Q266 170 280 162 Q294 152 288 132 L268 82 Q258 50 236 46 Q214 44 206 58 Z" fill="{GREY}"/>'
        f'<path d="M212 56 L208 16 L226 48 Z" fill="{GREY}"/>'
        f'<path d="M214 50 L211 26 L221 46" fill="none" stroke="{GREY_SHADE}" stroke-width="2"/>'
        f'<path d="M262 138 Q262 128 276 126 Q290 128 289 142 Q288 162 270 164 Q256 162 262 138 Z" fill="{MUZZLE}" stroke-width="2"/>'
        f'<ellipse cx="282" cy="138" rx="3.5" ry="5" fill="{LINE}" stroke="none" transform="rotate(-20 282 138)"/>'
        f'<path d="M216 98 Q230 120 250 126" fill="none" stroke="{GREY_SHADE}" stroke-width="2"/>'
        f'<path d="M204 54 Q218 38 238 46 Q230 54 222 52 Q216 62 206 66 Z" fill="{MANE}" stroke-width="2"/>'
        f'<path d="M234 72 Q244 66 256 72" fill="none" stroke="{MANE}" stroke-width="4"/>'
        f'<g id="eyes-open"><ellipse cx="246" cy="83" rx="7" ry="5" fill="#fff"/><circle cx="248" cy="84" r="3.2" fill="{LINE}" stroke="none"/>'
        f'<path d="M238 81 Q246 75 254 81" fill="{GREY}" stroke-width="2.5"/></g>\n  '
        f'<g id="eyes-closed" style="display:none" fill="none" stroke-width="3"><path d="M240 84 Q246 89 252 84"/></g>\n  '
        f'<rect x="232" y="70" width="29" height="24" rx="6" fill="#e8f0f0" fill-opacity=".25" stroke="{GLASS}" stroke-width="4"/>'
        f'<path d="M232 78 L212 72" fill="none" stroke="{GLASS}" stroke-width="3.5"/>'
        + stern(
            dh.side_mouth(276, 162),
            '<path d="M266 163 Q274 161 284 158" fill="none" stroke-width="3"/>',
        )
    )


def chort(view: str) -> str:
    s = dh.SPECS["chort"]
    cx, cy, rx, ry = s["head"]
    front = view == "front"
    side = view == "side"
    legf = chort_leg(
        150 + s["hx"] if not side else dh.SIDE_X[0], 1 if view != "back" else 0, side, False
    )
    legb = chort_leg(
        150 - s["hx"] if not side else dh.SIDE_X[1], -1 if front else (1 if side else 0), side, True
    )
    sf, sb = dh.shoulders("chort", view)
    ax = lambda w: dh.arm(
        "chort",
        w,
        sleeve=SUIT if w == "front" else SUIT_SHADE,
        shade=SUIT_SHADE,
        cuff=WHITE,
        hand=SKIN if w == "front" else SKIN_SHADE,
        puff=0,
        view=view,
    )
    # tail: red, from the root behind the belt, curling out, a spade at the tip
    if front:
        tail = tail_path([(162, 272), (200, 300), (206, 336), (196, 360), (222, 350)], (222, 350))
    elif side:
        tail = tail_path([(128, 270), (92, 290), (72, 326), (66, 350), (46, 340)], (46, 340), -1)
    else:
        tail = tail_path([(150, 272), (186, 300), (190, 340), (178, 360), (198, 352)], (198, 352))
    tail_g = f'<g id="tail" {ST}>\n  {tail}\n</g>\n'
    hold_x = (sb[0] - 12) if not side else 190
    hold_y = sb[1] + s["arm"] + 14
    tilt = 0 if not side else 0
    if side:
        forearm = f'<path d="M150 {f(sb[1] + s["arm"] - 6)} L{f(hold_x - 8)} {f(hold_y - 10)} L{f(hold_x - 8)} {f(hold_y + 8)} L150 {f(sb[1] + s["arm"] + 10)} Z" fill="{SUIT_SHADE}" stroke-width="2.5"/>'
    else:
        forearm = ""
    tri = group("trident", forearm + trident(hold_x, hold_y, tilt))
    # suit: jacket, white shirt, red tie
    if front:
        torso = (
            f'<rect x="{f(cx - 10)}" y="146" width="20" height="26" fill="{SKIN}"/>'
            f'<path d="M112 172 Q150 160 188 172 L188 274 L112 274 Z" fill="{SUIT}"/>'
            f'<path d="M136 164 L150 196 L164 164 Z" fill="{WHITE}" stroke-width="2"/>'
            f'<path d="M150 170 L145 178 L150 214 L155 178 Z" fill="{RED}" stroke-width="1.5"/>'
            f'<path d="M136 164 L148 214 L128 258 L120 176 Z M164 164 L152 214 L172 258 L180 176 Z" fill="{SUIT_SHADE}" stroke-width="2"/>'
            f'<path d="M150 214 L150 274" fill="none" stroke-width="1.5"/>'
            f'<rect x="124" y="236" width="16" height="4" rx="1" fill="{WHITE}" stroke-width="1.5"/>'
        )
    elif side:
        torso = (
            f'<rect x="134" y="144" width="32" height="28" fill="{SKIN}"/>'
            f'<path d="M122 172 Q150 160 178 170 Q184 178 183 202 L182 274 L120 274 Q116 220 122 172 Z" fill="{SUIT}"/>'
            f'<path d="M160 164 L176 176 L176 206 L164 196 Z" fill="{WHITE}" stroke-width="2"/>'
            f'<path d="M168 180 L174 186 L172 214 L166 196 Z" fill="{RED}" stroke-width="1.5"/>'
            f'<path d="M168 190 L182 202 L182 262" fill="none" stroke="{SUIT_SHADE}" stroke-width="3"/>'
        )
    else:
        torso = (
            f'<rect x="{f(cx - 10)}" y="146" width="20" height="26" fill="{SKIN}"/>'
            f'<path d="M112 172 Q150 160 188 172 L188 274 L112 274 Z" fill="{SUIT}"/>'
            f'<path d="M150 172 L150 274" fill="none" stroke="{SUIT_SHADE}" stroke-width="2"/>'
            f'<path d="M150 252 L150 274 M142 252 L158 252" fill="none" stroke="{SUIT_SHADE}" stroke-width="2"/>'
        )
    ear = lambda x, d: (
        f'<path d="M{f(x)} {f(cy - 4)} L{f(x + d * 24)} {f(cy - 22)} L{f(x + d * 4)} {f(cy + 16)} Z" fill="{SKIN}"/>'
    )
    horn = lambda x, d: (
        f'<path d="M{f(x)} 76 Q{f(x + d * 4)} 50 {f(x + d * 20)} 44 Q{f(x + d * 10)} 56 {f(x + d * 12)} 80 Z" fill="{HORN}"/>'
        f'<path d="M{f(x + d * 2)} 72 Q{f(x + d * 8)} 56 {f(x + d * 16)} 48" fill="none" stroke="{HORN_SHADE}" stroke-width="1.5"/>'
    )
    if view == "back":
        head = (
            ear(cx - rx, -1)
            + ear(cx + rx, 1)
            + f'<path d="M{f(cx - rx)} {f(cy)} Q{f(cx - rx - 1)} 64 150 62 Q{f(cx + rx + 1)} 64 {f(cx + rx)} {f(cy)} Q{f(cx + rx)} {f(cy + ry + 4)} 150 {f(cy + ry + 8)} Q{f(cx - rx)} {f(cy + ry + 4)} {f(cx - rx)} {f(cy)} Z" fill="{SKIN}"/>'
            # bald like his front: the thin fringe runs round the back, low
            f'<path d="M{f(cx - rx)} {f(cy - 2)} Q150 {f(cy + 14)} {f(cx + rx)} {f(cy - 2)} L{f(cx + rx - 2)} {f(cy + 14)} Q150 {f(cy + 30)} {f(cx - rx + 2)} {f(cy + 14)} Z" fill="{HAIR_FRINGE}" stroke-width="2"/>'
            + horn(128, -1)
            + horn(172, 1)
        )
    else:
        head = chort_head(view)
    head = f'<g id="head" {ST}>\n  {head}\n</g>\n'
    out = (
        tail_g
        + group("leg-back", legb)
        + group("arm-back", ax("back"))
        + tri
        + group("body", torso)
        + head
        + group("leg-front", legf)
        + group("arm-front", ax("front"))
    )
    note = {
        "front": "Redrawn over his sheet (art/reference/heroes/chort.jpg): red horns inside the head, pointed ears, short grey hair, the dark suit of his walk cycle with a red tie, hooves, a red tail with a spade tip and the trident he holds in the back hand (rig: holds).",
        "side": "The side view of chort.svg over his sheet; looks right, mirrored to walk left.",
        "back": "The back view of chort.svg over his sheet: horns, the back of the suit, the tail.",
    }[view]
    return dh.svg(
        "chort", view, "чорт" + {"front": "", "side": ", збоку", "back": ", ззаду"}[view], note, out
    )


# ---- Гнідко -------------------------------------------------------------------------------

GREY, GREY_SHADE = "#9c9ca0", "#7c7c82"
MANE = "#55555c"
GLASS = "#3a2a1e"
SASH, SASH_SHADE = "#a82f3a", "#7e2029"

# joints per view: neck is the point the head turns around; legs: hip and knee
HN = {
    "side": dict(
        neck=(214, 104),
        legs={
            "leg-front-a": ((196, 258), (196, 326)),
            "leg-front-b": ((178, 258), (178, 326)),
            "leg-back-a": ((90, 250), (90, 322)),
            "leg-back-b": ((108, 250), (108, 322)),
        },
        tail=(70, 190),
    ),
    "front": dict(
        neck=(150, 160),
        legs={
            "leg-front-a": ((176, 236), (176, 316)),
            "leg-front-b": ((124, 236), (124, 316)),
            "leg-back-a": ((196, 226), (196, 308)),
            "leg-back-b": ((104, 226), (104, 308)),
        },
        tail=(150, 250),
    ),
    "back": dict(
        neck=(150, 128),
        legs={
            "leg-front-a": ((170, 240), (170, 316)),
            "leg-front-b": ((130, 240), (130, 316)),
            "leg-back-a": ((184, 244), (184, 322)),
            "leg-back-b": ((116, 244), (116, 322)),
        },
        tail=(150, 190),
    ),
}


def hleg(
    x: float, top: float, knee: float, width: float, fill: str, toe: int, hind: bool = False
) -> str:
    """A horse leg from the top down to a dark hoof; a slight knee kink, thin cannon bone."""
    w2 = width / 2
    cannon = width * 0.36
    ya = 384
    k = knee
    kink = 3 * (1 if hind else -1)
    return (
        f'<path d="M{f(x - w2)} {f(top)} Q{f(x - w2 - 2)} {f(k)} {f(x - cannon + kink)} {f(k + 10)} L{f(x - cannon)} {f(ya)} L{f(x + cannon)} {f(ya)} L{f(x + cannon + kink)} {f(k + 10)} Q{f(x + w2 + 2)} {f(k)} {f(x + w2)} {f(top)} Z" fill="{fill}"/>'
        f'<path d="M{f(x - cannon - 3)} {f(ya - 6)} L{f(x + cannon + 3)} {f(ya - 6)} L{f(x + cannon + (8 * toe if toe else 5))} 392 Q{f(x + cannon + (8 * toe if toe else 5))} 398 {f(x + cannon)} 398 L{f(x - cannon - (2 if toe else 5))} 398 Q{f(x - cannon - (4 if toe else 6))} 396 {f(x - cannon - 4)} {f(ya - 2)} Z" fill="{HOOF}"/>'
    )


def glasses_side(x: float, y: float) -> str:
    return (
        f'<circle cx="{f(x)}" cy="{f(y)}" r="11" fill="#e8f0f0" fill-opacity=".55" stroke="{GLASS}" stroke-width="2.5"/>'
        f'<path d="M{f(x - 11)} {f(y)} L{f(x - 36)} {f(y - 6)}" fill="none" stroke="{GLASS}" stroke-width="2.5"/>'
    )


def gnidko(view: str) -> str:
    j = HN[view]
    nx, ny = j["neck"]
    L = j["legs"]
    sfill = GREY_SHADE
    if view == "side":
        legs_far = group("leg-back-b", hleg(108, 250, 322, 22, sfill, 1, True)) + ""
        legs_far = group("leg-front-b", hleg(178, 258, 326, 20, sfill, 1)) + group(
            "leg-back-b", hleg(108, 250, 322, 24, sfill, 1, True)
        )
        tail = group(
            "tail",
            (
                f'<path d="M72 184 Q40 200 38 250 Q36 296 52 330" fill="none" stroke="{LINE}" stroke-width="14"/>'
                f'<path d="M72 184 Q40 200 38 250 Q36 296 52 330" fill="none" stroke="{RED}" stroke-width="9"/>'
                f'<path d="M52 330 L46 346 L60 338 L68 350 L66 332 Z" fill="{RED}" stroke-width="2.5"/>'
                f'<path d="M44 220 l-6 -4 M40 250 l-8 0 M42 280 l-8 4" fill="none" stroke="{RED_SHADE}" stroke-width="3"/>'
            ),
        )
        body = group(
            "body",
            (
                f'<path d="M72 192 Q68 166 100 166 L178 164 Q204 166 206 194 L204 244 Q200 270 170 270 L96 270 Q74 268 72 238 Z" fill="{GREY}"/>'
                f'<path d="M176 170 Q198 142 204 104 L238 118 Q234 156 214 196 L206 200 Z" fill="{GREY}"/>'
                f'<path d="M96 256 Q130 268 168 258" fill="none" stroke="{GREY_SHADE}" stroke-width="2"/>'
            ),
        )
        legs_near = group("leg-front-a", hleg(196, 258, 326, 22, GREY, 1)) + group(
            "leg-back-a", hleg(90, 250, 322, 26, GREY, 1, True)
        )
        mane = group(
            "mane",
            (
                f'<path d="M206 74 Q196 96 186 130 Q178 150 172 172 L184 176 Q196 150 204 124 Q214 102 218 86 Z" fill="{MANE}"/>'
                f'<path d="M200 90 l-8 4 M194 112 l-8 6 M188 134 l-8 8" fill="none" stroke="{LINE}" stroke-width="2"/>'
            ),
        )
        head = gnidko_head("side")
        head = f'<g id="head" {ST}>\n  {head}\n</g>\n'
        order = tail + legs_far + body + legs_near + mane + head
    elif view == "front":
        tail = group(
            "tail",
            (
                f'<path d="M150 232 Q176 262 190 300 Q196 330 178 342" fill="none" stroke="{LINE}" stroke-width="12"/>'
                f'<path d="M150 232 Q176 262 190 300 Q196 330 178 342" fill="none" stroke="{RED}" stroke-width="7"/>'
                f'<path d="M178 342 L170 332 L180 334 L184 322 L188 336 Z" fill="{RED}" stroke-width="2.5"/>'
            ),
        )
        hind = group("leg-back-b", hleg(104, 226, 308, 20, sfill, 0, True)) + group(
            "leg-back-a", hleg(196, 226, 308, 20, GREY, 0, True)
        )
        # the legs listed first sit furthest back
        body = group(
            "body",
            (
                f'<path d="M104 190 Q100 170 124 166 L176 166 Q200 170 196 190 L190 246 Q150 262 110 246 Z" fill="{GREY}"/>'
                f'<path d="M120 178 Q134 150 130 108 L170 108 Q166 150 180 178 Z" fill="{GREY}"/>'
                f'<path d="M150 176 L150 246" fill="none" stroke="{GREY_SHADE}" stroke-width="2"/>'
            ),
        )
        legs_front = group("leg-front-b", hleg(124, 236, 316, 22, sfill, 0)) + group(
            "leg-front-a", hleg(176, 236, 316, 22, GREY, 0)
        )
        mane = group(
            "mane",
            (
                f'<path d="M144 64 Q150 52 156 64 L158 112 L142 112 Z" fill="{MANE}"/>'
                f'<path d="M128 108 Q126 84 138 70 M172 108 Q174 84 162 70" fill="none" stroke="{MANE}" stroke-width="7"/>'
            ),
        )
        head = gnidko_head("front")
        head = f'<g id="head" {ST}>\n  {head}\n</g>\n'
        order = tail + hind + body + legs_front + mane + head
    else:
        legs_hind_far = group("leg-front-b", hleg(130, 240, 316, 16, sfill, 0)) + group(
            "leg-front-a", hleg(170, 240, 316, 16, sfill, 0)
        )
        body = group(
            "body",
            (
                f'<path d="M110 150 Q104 120 126 110 L174 110 Q196 120 190 150 Q204 200 192 250 Q150 272 108 250 Q96 200 110 150 Z" fill="{GREY}"/>'
                f'<path d="M150 170 L150 250" fill="none" stroke="{GREY_SHADE}" stroke-width="2"/>'
            ),
        )
        legs_hind = group("leg-back-b", hleg(116, 244, 322, 28, sfill, 0, True)) + group(
            "leg-back-a", hleg(184, 244, 322, 28, GREY, 0, True)
        )
        tail = group(
            "tail",
            (
                f'<path d="M150 186 Q144 230 150 290 Q154 330 140 346" fill="none" stroke="{LINE}" stroke-width="14"/>'
                f'<path d="M150 186 Q144 230 150 290 Q154 330 140 346" fill="none" stroke="{RED}" stroke-width="9"/>'
                f'<path d="M140 346 L132 332 L142 336 L146 322 L150 338 Z" fill="{RED}" stroke-width="2.5"/>'
                f'<path d="M138 220 l-6 0 M138 260 l-6 2 M158 240 l6 0 M158 280 l6 2" fill="none" stroke="{RED_SHADE}" stroke-width="3"/>'
            ),
        )
        mane = group(
            "mane",
            (
                f'<path d="M142 48 Q150 38 158 48 L162 112 L138 112 Z" fill="{MANE}"/>'
                f'<path d="M122 108 Q120 84 132 68 M178 108 Q180 84 168 68" fill="none" stroke="{MANE}" stroke-width="7"/>'
            ),
        )
        head = (
            f'<path d="M126 52 L118 14 L142 46 Z M174 52 L182 14 L158 46 Z" fill="{GREY}"/>'
            f'<path d="M128 60 Q150 44 172 60 L176 100 Q176 120 150 128 Q124 120 124 100 Z" fill="{GREY}"/>'
            f'<path d="M138 74 Q150 84 162 74" fill="none" stroke="{GREY_SHADE}" stroke-width="1.5"/>'
        )
        head = f'<g id="head" {ST}>\n  {head}\n</g>\n'
        order = legs_hind_far + legs_hind + body + tail + mane + head
    note = {
        "front": "Redrawn over his sheet (art/reference/heroes/hnidko.jpg): a grey horse with glasses, a dark mane, a red spiked tail, a white embroidered shirt over the chest and a red sash. The front view; legs: a is the viewer's right, b the left.",
        "side": "The side view of hnidko.svg over his sheet; looks right, mirrored to walk left. Legs: a near, b far.",
        "back": "The rear view of hnidko.svg over his sheet: the rump, the red tail, the glasses-less back of the head.",
    }[view]
    return dh.svg(
        "hnidko",
        view,
        "кінь Гнідко" + {"front": "", "side": ", збоку", "back": ", ззаду"}[view],
        note,
        order,
    )


CREATURES = {"chort": chort, "hnidko": gnidko}
SUFFIX = dh.SUFFIX


def write_all() -> list[Path]:
    paths = []
    for key, draw in CREATURES.items():
        for view, suffix in SUFFIX.items():
            path = HEROES / f"{key}{suffix}.svg"
            path.write_text(draw(view), encoding="utf-8")
            paths.append(path)
    return paths


if __name__ == "__main__":
    for p in write_all():
        print(p.relative_to(ROOT))
    if "--sheet" in sys.argv:
        for k in CREATURES:
            print(dh.sheet(k).relative_to(ROOT))
