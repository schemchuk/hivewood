"""The director's plan made watchable before the render (T98, his word 2026-12-26).

Assembly draws no props: its `insert` crops a hero down to a hand and a body, and a shot with
nobody in it shows bare sky. A speaker behind the horse or far back is not seen speaking.
The director is a model, so this is fixed on the finished plan, which also covers the shots a
Sunday episode keeps from older reels.
"""

from __future__ import annotations

from typing import Any

from hivewood.beats import NARRATOR

WIDE_HERO = "hnidko"  # the horse hides whoever stands beside or behind him


def _speakers(script: dict[str, Any]) -> dict[str, str]:
    return {
        str(event["id"]): str(event.get("speaker"))
        for beat in script.get("beats") or ()
        for event in beat.get("events") or ()
        if event.get("kind") == "line"
    }


def _seen(shot: dict[str, Any]) -> list[dict[str, Any]]:
    return [m for m in shot.get("frame") or () if m.get("where") != "off_screen"]


def _show(shot: dict[str, Any], who: str) -> None:
    """`who` in the frame and not behind anyone."""
    member = next((m for m in _seen(shot) if m.get("who") == who), None)
    center = next((m for m in _seen(shot) if m.get("where") == "center"), None)
    if member is None:
        if center is not None:
            center["where"] = "left"
        shot["frame"] = [*(shot.get("frame") or ()), {"who": who, "where": "center"}]
        return
    hidden = member["where"] == "background" or (
        center is not None and center.get("who") == WIDE_HERO and who != WIDE_HERO
    )
    if not hidden or member is center:
        return
    if center is not None:
        center["where"] = member["where"]
    member["where"] = "center"


def for_viewer(plan: dict[str, Any], script: dict[str, Any]) -> dict[str, Any]:
    """No `insert`, no empty frame, and whoever speaks is seen."""
    speakers = _speakers(script)
    shots = list(plan.get("shots") or ())
    before: list[dict[str, Any]] = next((_seen(s) for s in shots if _seen(s)), [])
    for shot in shots:
        if shot.get("size") == "insert":
            shot["size"] = "medium"
        if not _seen(shot) and before:
            away = [m for m in shot.get("frame") or () if m.get("who") == NARRATOR]
            shot["frame"] = [*(dict(m) for m in before), *away]
        who = next(
            (
                speakers[i]
                for i in shot.get("line_ids") or ()
                if speakers.get(i, NARRATOR) != NARRATOR
            ),
            None,
        )
        if who:
            _show(shot, who)
        before = _seen(shot) or before
    return plan
