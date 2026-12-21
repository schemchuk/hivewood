# ruff: noqa: E501
"""The art of a guest hero (task T81): its villager's drawn SVG repainted, a hat and a beard
over the head. The parts, ids and joints stay the villager's, so the guest moves on its rig."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from hivewood.guests import Guest

LINE = "#3a2a1e"
STRAW = ("#d9b860", "#b08a3a")
WOOL = ("#4a3a30", "#2f241d")
# Where a hat sits on each villager's head, per view: centre x, the band's y, half its width.
HEADS = {
    "stepan": {"front": (150, 84, 36), "side": (152, 88, 37), "back": (150, 84, 36)},
    "odarka": {"front": (150, 84, 44), "side": (147, 84, 42), "back": (150, 84, 44)},
}
# The mouth (x, y) of each villager's front and side art: a beard grows around it.
MOUTHS = {
    "stepan": {"front": (150, 134), "side": (182, 135)},
    "odarka": {"front": (150, 136), "side": (181, 140)},
}
# Степан's goggles are his own: a guest of his build bare-headed gets hair over them.
BARE = {
    "stepan": {
        "front": "M116 98 Q112 52 150 44 Q188 52 184 98 Q182 84 172 88 Q150 84 128 88 Q118 84 116 98 Z",
        "side": "M114 100 Q110 52 150 46 Q190 50 191 90 Q176 87 160 90 L150 91 Q130 93 124 104 Z",
        "back": "M119 96 Q117 56 150 54 Q183 56 181 96 Q181 143 150 147 Q119 143 119 96 Z",
    },
    "odarka": {},
}


def _n(v: float) -> str:
    return f"{v:g}"


def hat_svg(
    hat: str, view: str, cx: float, band: float, half: float, colour: tuple[str, str]
) -> str:
    """The hat over the head group, drawn last so it covers whatever the villager wore."""
    if hat == "none":
        return ""
    x0, x1 = cx - half, cx + half
    if hat == "kerchief":
        fill, shade = colour
        outer = (
            f"M{_n(x0 - 6)} {_n(band + 40)} Q{_n(x0 - 10)} {_n(band - 40)} {_n(cx)} {_n(band - 44)} "
            f"Q{_n(x1 + 10)} {_n(band - 40)} {_n(x1 + 6)} {_n(band + 40)}"
        )
        if view == "back":
            d = outer + f" L{_n(cx)} {_n(band + 70)} Z"
        elif view == "side":
            d = (
                f"M{_n(x0 - 4)} {_n(band + 40)} Q{_n(x0 - 8)} {_n(band - 40)} {_n(cx)} {_n(band - 42)} "
                f"Q{_n(x1 + 2)} {_n(band - 38)} {_n(x1)} {_n(band + 2)} Q{_n(cx + 10)} {_n(band + 4)} "
                f"{_n(cx)} {_n(band + 10)} L{_n(cx - 12)} {_n(band + 44)} Z"
            )
        else:
            d = outer + (
                f" L{_n(x1 - 4)} {_n(band + 42)} Q{_n(x1 - 4)} {_n(band)} {_n(cx)} {_n(band + 2)} "
                f"Q{_n(x0 + 4)} {_n(band)} {_n(x0 + 4)} {_n(band + 42)} Z"
            )
        dots = "".join(
            f'<circle cx="{_n(cx + dx)}" cy="{_n(band - 22 + dy)}" r="3" fill="{shade}" stroke="none"/>'
            for dx, dy in ((-18, 0), (0, -8), (18, 0), (-9, 12), (9, 12))
        )
        return f'<path d="{d}" fill="{fill}"/>{dots}'
    if hat == "kuchma":
        fill, shade = WOOL
        d = (
            f"M{_n(x0 - 2)} {_n(band + 2)} L{_n(x0 + 2)} {_n(band - 56)} Q{_n(cx)} {_n(band - 66)} "
            f"{_n(x1 - 2)} {_n(band - 56)} L{_n(x1 + 2)} {_n(band + 2)} Q{_n(cx)} {_n(band + 8)} "
            f"{_n(x0 - 2)} {_n(band + 2)} Z"
        )
        curls = "".join(
            f'<path d="M{_n(cx + dx - 5)} {_n(band + dy)} q5 -6 10 0" fill="none" stroke="{shade}" stroke-width="2"/>'
            for dx, dy in ((-20, -40), (0, -46), (20, -40), (-12, -20), (12, -20), (0, -8))
        )
        return f'<path d="{d}" fill="{fill}"/>{curls}'
    crown = (
        f"M{_n(x0)} {_n(band)} Q{_n(x0 + 2)} {_n(band - 40)} {_n(cx)} {_n(band - 42)} "
        f"Q{_n(x1 - 2)} {_n(band - 40)} {_n(x1)} {_n(band)} Z"
    )
    if hat == "straw":
        fill, shade = STRAW
        rx, ry = (half + 26, 7) if view == "side" else (half + 24, 10)
        return (
            f'<path d="{crown}" fill="{fill}"/>'
            f'<path d="M{_n(x0 + 2)} {_n(band - 8)} L{_n(x1 - 2)} {_n(band - 8)}" fill="none" stroke="{colour[0]}" stroke-width="6"/>'
            f'<ellipse cx="{_n(cx)}" cy="{_n(band)}" rx="{_n(rx)}" ry="{_n(ry)}" fill="{fill}"/>'
            f'<path d="M{_n(cx - 14)} {_n(band - 34)} L{_n(cx - 10)} {_n(band - 12)} M{_n(cx + 14)} {_n(band - 34)} L{_n(cx + 10)} {_n(band - 12)}" fill="none" stroke="{shade}" stroke-width="1.5"/>'
        )
    # cap: a peaked картуз
    fill, shade = colour
    out = f'<path d="{crown}" fill="{fill}"/>'
    out += f'<rect x="{_n(x0)}" y="{_n(band - 8)}" width="{_n(2 * half)}" height="10" fill="{shade}" stroke-width="2"/>'
    if view == "front":
        out += (
            f'<path d="M{_n(x0 - 2)} {_n(band)} Q{_n(cx)} {_n(band + 14)} {_n(x1 + 2)} {_n(band)} '
            f'Q{_n(cx)} {_n(band + 5)} {_n(x0 - 2)} {_n(band)} Z" fill="{LINE}"/>'
        )
    elif view == "side":
        out += (
            f'<path d="M{_n(x1 - 6)} {_n(band - 2)} Q{_n(x1 + 22)} {_n(band)} {_n(x1 + 26)} {_n(band + 6)} '
            f'Q{_n(x1 + 6)} {_n(band + 8)} {_n(x1 - 8)} {_n(band + 6)} Z" fill="{LINE}"/>'
        )
    return out


def beard_svg(beard: str, view: str, mouth: tuple[float, float], hair: tuple[str, str]) -> str:
    """A beard or moustache in the hair's colour, drawn under the mouth groups."""
    if beard == "none" or view == "back":
        return ""
    x, y = mouth
    fill = hair[0]
    if view == "front":
        tache = (
            f"M{_n(x - 22)} {_n(y - 2)} Q{_n(x - 12)} {_n(y - 13)} {_n(x)} {_n(y - 7)} "
            f"Q{_n(x + 12)} {_n(y - 13)} {_n(x + 22)} {_n(y - 2)} Q{_n(x + 10)} {_n(y - 5)} "
            f"{_n(x)} {_n(y - 3)} Q{_n(x - 10)} {_n(y - 5)} {_n(x - 22)} {_n(y - 2)} Z"
        )
        full = (
            f"M{_n(x - 30)} {_n(y - 14)} Q{_n(x - 32)} {_n(y + 22)} {_n(x)} {_n(y + 36)} "
            f"Q{_n(x + 32)} {_n(y + 22)} {_n(x + 30)} {_n(y - 14)} Q{_n(x + 18)} {_n(y + 6)} "
            f"{_n(x)} {_n(y + 8)} Q{_n(x - 18)} {_n(y + 6)} {_n(x - 30)} {_n(y - 14)} Z"
        )
    else:
        tache = (
            f"M{_n(x - 12)} {_n(y - 3)} Q{_n(x - 2)} {_n(y - 12)} {_n(x + 9)} {_n(y - 6)} "
            f"Q{_n(x + 3)} {_n(y - 2)} {_n(x - 12)} {_n(y - 3)} Z"
        )
        full = (
            f"M{_n(x - 34)} {_n(y - 16)} Q{_n(x - 30)} {_n(y + 26)} {_n(x - 2)} {_n(y + 30)} "
            f"Q{_n(x + 12)} {_n(y + 24)} {_n(x + 8)} {_n(y - 4)} Q{_n(x - 10)} {_n(y + 6)} "
            f"{_n(x - 34)} {_n(y - 16)} Z"
        )
    out = f'<path d="{full}" fill="{fill}"/>' if beard == "beard" else ""
    return out + f'<path d="{tache}" fill="{fill}"/>'


def paint(svg: str, slots: dict[str, tuple[str, bool]], colours: dict[str, tuple[str, str]]) -> str:
    """Every slot colour of the villager's art changed at once (no colour changed twice)."""
    table = {old.lower(): colours[slot][1 if shade else 0] for old, (slot, shade) in slots.items()}
    pattern = re.compile("|".join(re.escape(c) for c in table), re.IGNORECASE)
    return pattern.sub(lambda m: table[m.group(0).lower()], svg)


def art(root: Path, guest: Guest, view: str) -> str:
    """The guest's SVG of one view, from its villager's art."""
    from hivewood.guests import CLOTHES, COLOURS, HAIR, HEROES_ART, SLOTS, SUFFIX, GuestError

    base = guest.base
    src = (root / HEROES_ART / f"{base}{SUFFIX[view]}.svg").read_text(encoding="utf-8")
    colours = {part: COLOURS[getattr(guest, part)] for part in CLOTHES}
    hair = HAIR[guest.hair]
    colours["hair"] = hair
    svg = paint(src, SLOTS[base], colours)
    sid = guest.key if view == "front" else f"{guest.key}-{view}"
    svg = re.sub(r'(<svg[^>]*\bid=")[^"]*(")', lambda m: m[1] + sid + m[2], svg, count=1)
    svg = re.sub(
        r"<title>.*?</title>",
        lambda _: f"<title>{_xml(guest.name)} (гість, T81)</title>",
        svg,
        count=1,
        flags=re.S,
    )
    svg = re.sub(
        r"<!--.*?-->",
        lambda _: (
            f"<!-- Guest {guest.key}: {base}'s villager repainted ({_xml(guest.look)}); "
            "generated by hivewood.guests, never by hand. -->"
        ),
        svg,
        count=1,
        flags=re.S,
    )
    head = re.search(r'(<g id="head"[^>]*>)(.*?)(\n</g>)', svg, re.S)
    if head is None:
        raise GuestError(f"{base}{SUFFIX[view]}.svg has no head group")
    body = head.group(2)
    if view in MOUTHS[base]:
        grow = beard_svg(guest.beard, view, MOUTHS[base][view], hair)
        if grow:
            at = body.find('<g id="mouth-closed">')
            if at < 0:
                raise GuestError(f"{base}{SUFFIX[view]}.svg has no mouth-closed group")
            body = body[:at] + grow + body[at:]
    cx, band, half = HEADS[base][view]
    if view in BARE[base]:  # under any hat too: the goggle strap's buckle shows below a band
        body += f'<path d="{BARE[base][view]}" fill="{hair[0]}"/>'
    hat_colour = COLOURS[guest.over if guest.hat == "cap" else guest.trim]
    body += hat_svg(guest.hat, view, cx, band, half, hat_colour)
    return svg[: head.start(2)] + body + svg[head.end(2) :]


def _xml(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("-", "\u2010")
    )
