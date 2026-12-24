# ruff: noqa: E501
"""The art of a guest hero (task T81): its villager's drawn SVG repainted, a face of its own
(skin, nose, brows, eyes, a mark), a hat and a beard over the head. The parts, ids and joints stay the villager's, so the guest moves on its rig."""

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
# Степан's beekeeping goggles and their strap are his own: a guest of his build never wears
# them (left in, the strap's ends showed at the temples in the guest's apron colour).
GEAR = {
    "stepan": (
        r'<path d="(M116 74 Q150 66 184 74|M122 78 Q154 66 188 80|M119 80 Q150 92 181 80)"[^>]*/>',
        r'<(circle|ellipse) [^>]*fill="(#b08a3a|#7da1a0)"[^>]*/>',
    ),
    "odarka": (),
}
# Where the goggles sat, a guest of Степан's build gets hair (a hairline of its own).
BARE = {
    "stepan": {
        "front": "M116 98 Q112 52 150 44 Q188 52 184 98 Q182 84 172 88 Q150 84 128 88 Q118 84 116 98 Z",
        "side": "M114 100 Q110 52 150 46 Q190 50 191 90 Q176 87 160 90 L150 91 Q130 93 124 104 Z",
        "back": "M119 96 Q117 56 150 54 Q183 56 181 96 Q181 143 150 147 Q119 143 119 96 Z",
    },
    "odarka": {},
}

# The face of each villager's front and side art, as drawn: the nose (front: its path; side:
# the outline's run from the bridge to under the tip), the brows' path, the eyes' centres, the
# cheeks, the ear (where glasses' arm ends) and the lashes Одарка has. A guest's face is drawn
# anew over these, so two guests of one build do not look like twins (his word 2026-12-21).
FACES = {
    "stepan": {
        "front": {
            "nose": "M150 106 Q156 120 151 124 Q146 124 144 121",
            "brows": "M124 96 Q134 90 144 94 M156 94 Q166 90 176 96",
            "eyes": ((136, 104), (164, 104)),
            "cheeks": ((128, 120), (172, 120)),
        },
        "side": {
            "nose": "L188 106 Q202 112 198 122 Q194 126 188 125",
            "brows": "M164 92 Q174 87 184 92",
            "eyes": ((174, 102),),
            "cheeks": ((166, 120),),
            "ear": (146, 104),
        },
    },
    "odarka": {
        "front": {
            "nose": "M150 110 Q155 122 151 126 Q146 126 144 123",
            "brows": "M126 100 Q136 95 145 99 M155 99 Q164 95 174 100",
            "eyes": ((136, 108), (164, 108)),
            "cheeks": ((132, 124), (168, 124)),
            "lashes": "M128 105 L125 102 M172 105 L175 102",
        },
        "side": {
            "nose": "L188 110 Q200 116 196 126 Q192 130 187 129",
            "brows": "M164 98 Q174 93 184 98",
            "eyes": ((174, 108),),
            "cheeks": ((166, 124),),
            "ear": (147, 110),
            "lashes": "M180 104 L184 101",
        },
    },
}
FRECKLE = "#a8643a"
MOLE = "#4a2e20"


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


def _side_nose(nose: str, run: str) -> str:
    """The side outline's nose run, from the bridge point to the point under the tip."""
    m = re.fullmatch(r"L(\d+) (\d+) .* (\d+) (\d+)", run)
    assert m is not None
    x, y, ex, ey = (int(v) for v in m.groups())
    if nose == "button":
        return f"L{x} {y} Q{x + 9} {y + 6} {x + 8} {y + 13} Q{x + 6} {y + 18} {ex} {ey}"
    if nose == "potato":
        return f"L{x} {y - 2} Q{x + 24} {y - 2} {x + 20} {y + 15} Q{x + 16} {y + 24} {ex} {ey}"
    if nose == "long":
        return f"L{x} {y} Q{x + 14} {y + 6} {x + 24} {y + 16} Q{x + 14} {y + 20} {ex} {ey}"
    if nose == "hooked":
        return f"L{x} {y - 2} Q{x + 22} {y} {x + 16} {y + 22} Q{x + 10} {y + 16} {ex} {ey}"
    return run


def _front_nose(nose: str, path: str, skin: tuple[str, str]) -> str:
    """The front nose, drawn in the shade of the skin from the bridge point down."""
    m = re.match(r"M(\d+) (\d+)", path)
    assert m is not None
    x, y = int(m[1]), int(m[2])
    shade = skin[1]
    if nose == "button":
        return f'<ellipse cx="{x}" cy="{y + 14}" rx="5" ry="4" fill="{shade}" stroke-width="1.5"/>'
    if nose == "potato":
        return (
            f'<ellipse cx="{x}" cy="{y + 13}" rx="11" ry="9" fill="{shade}" stroke-width="1.5"/>'
            f'<circle cx="{x - 4}" cy="{y + 17}" r="1.6" fill="{LINE}" stroke="none"/>'
            f'<circle cx="{x + 4}" cy="{y + 17}" r="1.6" fill="{LINE}" stroke="none"/>'
        )
    if nose == "long":
        d = f"M{x} {y} Q{x + 5} {y + 18} {x + 3} {y + 24} Q{x} {y + 27} {x - 5} {y + 22}"
    elif nose == "hooked":
        d = f"M{x} {y} Q{x + 11} {y + 10} {x + 6} {y + 21} Q{x + 2} {y + 17} {x - 5} {y + 19}"
    else:
        d = path
    return f'<path d="{d}" fill="{shade}" stroke-width="1.5"/>'


def _brows(brows: str, view: str, eyes: tuple, colour: str) -> str:
    """New brows over the eyes: the inner end is toward the nose (+x for a side view)."""
    out = []
    for i, (cx, cy) in enumerate(eyes):
        inner = 1 if view == "side" or i == 0 else -1
        a, b = cx - 10 * inner, cx + 9 * inner  # outer end, inner end
        if brows == "arched":
            out.append(f"M{a} {cy - 10} Q{cx} {cy - 22} {b} {cy - 11}")
        elif brows == "frown":
            out.append(f"M{a} {cy - 16} L{b} {cy - 8}")
        elif brows == "raised":
            out.append(f"M{a} {cy - 15} Q{cx} {cy - 23} {b} {cy - 17}")
    width = {"arched": 3.5, "frown": 5, "raised": 3.5}[brows]
    return f'<path d="{" ".join(out)}" fill="none" stroke="{colour}" stroke-width="{width}"/>'


def _eyes(eyes: str, view: str, centres: tuple, lashes: str | None, skin: str) -> str:
    """The open eyes, whites and pupils; a sly eye has its upper lid half down."""
    rx, ry, r = {"small": (4.5, 4, 2.6), "big": (9, 8.5, 4.6)}.get(eyes, (7, 6, 3.4))
    if view == "side":
        rx = min(rx, ry)
    dx = 3 if view == "side" else 1
    out = ""
    for cx, cy in centres:
        out += f'<ellipse cx="{cx}" cy="{cy}" rx="{_n(rx)}" ry="{_n(ry)}" fill="#fff"/>'
        out += f'<circle cx="{cx + dx}" cy="{cy + 1}" r="{_n(r)}" fill="{LINE}" stroke="none"/>'
        if eyes == "sly":
            out += (
                f'<path d="M{_n(cx - rx - 1)} {cy} A{_n(rx + 1)} {_n(ry + 1)} 0 0 1 '
                f'{_n(cx + rx + 1)} {cy} Z" fill="{skin}"/>'
            )
    if lashes:
        out += f'<path d="{lashes}" fill="none" stroke-width="2"/>'
    return out


def _mark(mark: str, view: str, face: dict, mouth: tuple[float, float] | None) -> str:
    """A small mark of the face: freckles, rosy cheeks, wrinkles, glasses or a mole."""
    out = ""
    if mark == "rosy":
        for x, y in face["cheeks"]:
            out += f'<ellipse cx="{x}" cy="{y}" rx="7" ry="4.5" fill="#e07a6a" stroke="none" opacity=".55"/>'
    elif mark == "freckles":
        for x, y in face["cheeks"]:
            for fx, fy in ((-4, -2), (1, -4), (5, 0), (-1, 2), (3, 4)):
                out += (
                    f'<circle cx="{x + fx}" cy="{y + fy}" r="1.4" fill="{FRECKLE}" stroke="none"/>'
                )
    elif mark == "wrinkles":
        for i, (cx, cy) in enumerate(face["eyes"]):
            o = -1 if view == "side" or i == 0 else 1  # the outer corner
            x = cx + o * 10
            out += (
                f'<path d="M{x} {cy - 3} l{o * 6} -3 M{x} {cy + 1} l{o * 7} 0 M{x} {cy + 5} l{o * 6} 3" '
                f'fill="none" stroke-width="1.5"/>'
                f'<path d="M{cx - 5} {cy + 10} Q{cx} {cy + 13} {cx + 5} {cy + 10}" fill="none" stroke-width="1.5"/>'
            )
    elif mark == "glasses":
        eyes = face["eyes"]
        for cx, cy in eyes:
            out += f'<circle cx="{cx}" cy="{cy}" r="11" fill="#dfeef0" fill-opacity=".25" stroke-width="2.5"/>'
        if view == "front":
            (x0, y0), (x1, _) = eyes
            out += f'<path d="M{x0 + 11} {y0 - 1} Q{(x0 + x1) / 2:g} {y0 - 6} {x1 - 11} {y0 - 1}" fill="none" stroke-width="2.5"/>'
        else:
            (cx, cy), (ex, ey) = eyes[0], face["ear"]
            out += f'<path d="M{cx - 11} {cy - 1} L{ex} {ey}" fill="none" stroke-width="2.5"/>'
    elif mark == "mole" and mouth is not None:
        x, y = mouth
        at = (x - 12, y - 8) if view == "side" else (x + 19, y - 13)  # on the cheek, off the tache
        out += f'<circle cx="{_n(at[0])}" cy="{_n(at[1])}" r="2.4" fill="{MOLE}" stroke="none"/>'
    return out


def face_svg(body: str, guest: Guest, base: str, view: str, hair: tuple[str, str]) -> str:
    """The head group's body with the guest's own nose, brows, eyes and mark."""
    from hivewood.guests import SKIN, GuestError

    face = FACES[base].get(view)
    if face is None:
        return body
    skin = SKIN[guest.skin]

    def swap(old: str, new: str, what: str) -> str:
        if body.count(old) != 1:
            raise GuestError(f"{base} {view} art: its {what} is not where guest_art expects it")
        return body.replace(old, new)

    if guest.nose != "plain":
        if view == "side":
            body = swap(face["nose"], _side_nose(guest.nose, face["nose"]), "nose")
        else:
            m = re.search(rf'<path d="{re.escape(face["nose"])}"[^>]*/>', body)
            if m is None:
                raise GuestError(f"{base} front art: its nose is not where guest_art expects it")
            body = body[: m.start()] + _front_nose(guest.nose, face["nose"], skin) + body[m.end() :]
    if guest.brows != "plain":
        m = re.search(rf'<path d="{re.escape(face["brows"])}"[^>]*/>', body)
        if m is None:
            raise GuestError(f"{base} {view} art: its brows are not where guest_art expects them")
        if guest.brows == "bushy":
            new = re.sub(r'stroke-width="[^"]*"', 'stroke-width="8"', m.group(0))
        elif guest.brows == "none":
            new = ""
        else:
            new = _brows(guest.brows, view, face["eyes"], hair[1])
        body = body[: m.start()] + new + body[m.end() :]
    if guest.eyes != "plain":
        m = re.search(r'(<g id="eyes-open"[^>]*>)(.*?)(</g>)', body, re.S)
        if m is None:
            raise GuestError(f"{base} {view} art: no eyes-open group")
        eyes = _eyes(guest.eyes, view, face["eyes"], face.get("lashes"), skin[0])
        body = body[: m.start(2)] + eyes + body[m.end(2) :]
    mark = _mark(guest.mark, view, face, MOUTHS[base].get(view))
    if mark:
        at = body.find('<g id="mouth-closed">')
        body = body[:at] + mark + body[at:]
    return body


def paint(svg: str, slots: dict[str, tuple[str, bool]], colours: dict[str, tuple[str, str]]) -> str:
    """Every slot colour of the villager's art changed at once (no colour changed twice)."""
    table = {old.lower(): colours[slot][1 if shade else 0] for old, (slot, shade) in slots.items()}
    pattern = re.compile("|".join(re.escape(c) for c in table), re.IGNORECASE)
    return pattern.sub(lambda m: table[m.group(0).lower()], svg)


def drop_gear(svg: str, base: str) -> str:
    """The villager's own gear taken off its head group (only there: the body keeps its own)."""
    head = re.search(r'(<g id="head"[^>]*>)(.*?)(\n</g>)', svg, re.S)
    if head is None or not GEAR[base]:
        return svg
    body = head.group(2)
    for pattern in GEAR[base]:
        body = re.sub(pattern, "", body)
    return svg[: head.start(2)] + body + svg[head.end(2) :]


def art(root: Path, guest: Guest, view: str) -> str:
    """The guest's SVG of one view, from its villager's art."""
    from hivewood.guests import BASE_ART, CLOTHES, COLOURS, HAIR, SKIN, SLOTS, SUFFIX, GuestError

    base = guest.base
    src = (root / BASE_ART[base] / f"{base}{SUFFIX[view]}.svg").read_text(encoding="utf-8")
    src = drop_gear(src, base)
    colours = {part: COLOURS[getattr(guest, part)] for part in CLOTHES}
    hair = HAIR[guest.hair]
    colours["hair"] = hair
    colours["skin"] = SKIN[guest.skin]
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
    body = face_svg(head.group(2), guest, base, view, hair)
    if view in MOUTHS[base]:
        grow = beard_svg(guest.beard, view, MOUTHS[base][view], hair)
        if grow:
            at = body.find('<g id="mouth-closed">')
            if at < 0:
                raise GuestError(f"{base}{SUFFIX[view]}.svg has no mouth-closed group")
            body = body[:at] + grow + body[at:]
    cx, band, half = HEADS[base][view]
    if view in BARE[base]:  # under any hat too
        body += f'<path d="{BARE[base][view]}" fill="{hair[0]}"/>'
    hat_colour = COLOURS[guest.over if guest.hat == "cap" else guest.trim]
    body += hat_svg(guest.hat, view, cx, band, half, hat_colour)
    return svg[: head.start(2)] + body + svg[head.end(2) :]


def _xml(text: str) -> str:
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("-", "\u2010")
    )
