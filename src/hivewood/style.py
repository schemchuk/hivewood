"""The style switch (task T39, ADR 008): which art a run draws with.

`characters/style.yaml` holds `heroes` and `scenes`, each `classic` or `drawn`; a missing file
means `classic` for both. It is read on every run (assets, own render, validate, build).
`hivewood build --style drawn` overrides both for a pilot build. `drawn` with no drawn art
fails by name, so the daily release can never reach for art that is not there.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

STYLE_YAML = Path("characters/style.yaml")
STYLES = ("classic", "drawn")
KINDS = ("heroes", "scenes")
DRAWN = Path("art/drawn")
DRAWN_RIG = Path("characters/rig.drawn.yaml")


class StyleError(Exception):
    pass


_pilot: str | None = None


def set_pilot(value: str | None) -> None:
    """A pilot build's `--style` for the whole run (every stage reads the same style), `None`
    to clear it. The daily cycle never sets it."""
    global _pilot
    if value is not None and value not in STYLES:
        raise StyleError(f"style {value!r}: must be one of {', '.join(STYLES)}")
    _pilot = value


@dataclass(frozen=True)
class Style:
    heroes: str = "classic"
    scenes: str = "classic"

    @property
    def drawn(self) -> bool:
        return "drawn" in (self.heroes, self.scenes)


def load(root: Path, override: str | None = None) -> Style:
    """The switch as set; `override` (a pilot build's `--style`, else the run's pilot style)
    replaces both values."""
    override = override if override is not None else _pilot
    if override is not None and override not in STYLES:
        raise StyleError(f"style {override!r}: must be one of {', '.join(STYLES)}")
    path = root / STYLE_YAML
    if not path.is_file():
        data: object = {}
    else:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as e:
            raise StyleError(f"{STYLE_YAML}: not valid YAML ({e})") from e
    if not isinstance(data, dict):
        raise StyleError(f"{STYLE_YAML}: must be a mapping with {' and '.join(KINDS)}")
    unknown = sorted(set(data) - set(KINDS))
    if unknown:
        raise StyleError(f"{STYLE_YAML}: unknown key {', '.join(map(str, unknown))}")
    values = {}
    for kind in KINDS:
        value = data.get(kind, "classic")
        if value not in STYLES:
            one_of = ", ".join(STYLES)
            raise StyleError(f"{STYLE_YAML}: {kind} is {value!r}, must be one of {one_of}")
        values[kind] = override or value
    return Style(**values)


def problems(root: Path, style: Style) -> list[str]:
    """Every reason the chosen style cannot be drawn; empty for classic and for drawn art
    that is there."""
    found = []
    if style.heroes == "drawn":
        if not any((root / DRAWN / "heroes").glob("*.svg")):
            found.append(f"style heroes: drawn, but {DRAWN / 'heroes'} has no SVG yet")
        if not (root / DRAWN_RIG).is_file():
            found.append(f"style heroes: drawn, but {DRAWN_RIG} is missing")
    if style.scenes == "drawn":
        if not any((root / DRAWN / "scenes").glob("*/layer-*.svg")):
            found.append(f"style scenes: drawn, but {DRAWN / 'scenes'} has no scene layers yet")
        else:
            from hivewood import scenes as scenes_mod

            found += [f"style scenes: drawn, but {p}" for p in scenes_mod.drawn_problems(root)]
    return found


def require(root: Path, override: str | None = None) -> Style:
    """The switch, refused by name when its drawn art is missing."""
    style = load(root, override)
    found = problems(root, style)
    if found:
        raise StyleError("; ".join(found))
    return style
