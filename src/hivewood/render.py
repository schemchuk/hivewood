"""Render step (ADR 005, task T10): the timeline -> `out/<id>/video.mp4` with Remotion.

Python calls the Remotion CLI in `animation/` as a subprocess. The timeline's audio paths
are relative to the repo root, so the clips are copied into a small public dir of their own
(`work/<id>/render/public/`) instead of handing Remotion the whole repo; the props file
next to it carries the timeline with those paths plus the hero names from the cast.

A render is slow on CPU, so it is skipped when nothing it reads changed: the props, the
audio, and the animation sources. The fingerprint sits next to the video.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

from hivewood.scratch import private_tmp
from hivewood.timing import FORMAT, OUT_DIR
from hivewood.voices import WORK_DIR

ANIMATION = Path("animation")
COMPOSITION = "Episode"
# Inputs of the animation project besides `src/`: a dependency bump changes the picture too.
ANIMATION_FILES = ("package-lock.json", "remotion.config.ts")


ENTER = 60  # frames a drawn hero walks in before the first line (T43)
EXIT = 60  # frames it walks out after the last line


class RenderError(Exception):
    pass


def staged(timeline: dict[str, Any], enter: int = ENTER, leave: int = EXIT) -> dict[str, Any]:
    """The timeline of drawn heroes (T43): every line moves `enter` frames later so the heroes
    walk in first, and `leave` frames are added at the end for the walk out. The input stays."""
    lines = [
        {**line, "start": line["start"] + enter, "end": line["end"] + enter}
        for line in timeline["lines"]
    ]
    for line in lines:
        line["sfx"] = [{**ev, "start": ev["start"] + enter} for ev in line["sfx"]]
    last = lines[-1]["end"] if lines else enter
    duration = last + leave
    return {
        **timeline,
        "lines": lines,
        "duration": duration,
        "seconds": round(duration / timeline["fps"], 2),
        "staging": {"enter": enter, "exit_from": last, "duration": duration},
    }


def video_path(root: Path, episode_id: str) -> Path:
    return root / OUT_DIR / episode_id / "video.mp4"


def load_timeline(root: Path, episode: dict[str, Any]) -> dict[str, Any]:
    """The timeline of this episode; refused when it is missing or older than the script."""
    path = root / OUT_DIR / episode["id"] / "timeline.json"
    if not path.is_file():
        raise RenderError(f"{path}: not found, run `hivewood timing` first")
    timeline = json.loads(path.read_text(encoding="utf-8"))
    if timeline.get("format") != FORMAT:
        raise RenderError(f"{path}: format {timeline.get('format')}, expected {FORMAT}")
    said = [line["ua"].strip() for line in episode["lines"]]
    shown = [line["text"] for line in timeline["lines"]]
    if said != shown:
        raise RenderError(f"{path}: lines differ from the episode, run voices and timing again")
    return timeline


def hero_names(root: Path) -> dict[str, dict[str, str]]:
    cast = yaml.safe_load((root / "characters" / "cast.yaml").read_text(encoding="utf-8"))
    return {key: {"name": hero["name"]} for key, hero in cast["heroes"].items()}


def stage(root: Path, timeline: dict[str, Any], style: Any = None) -> tuple[Path, Path]:
    """Copy the clips into the public dir and write the props; returns (props, public dir).
    `style` (hivewood.style.Style) is written into the props; drawn heroes get the staging."""
    render_dir = root / WORK_DIR / timeline["episode"] / "render"
    public = render_dir / "public"
    if public.exists():
        shutil.rmtree(public)  # only clips of this timeline, nothing stale
    public.mkdir(parents=True)

    def copy(rel: str, name: str, step: str) -> str:
        src = root / rel
        if not src.is_file():
            raise RenderError(f"{src}: audio missing, run `hivewood {step}` first")
        shutil.copyfile(src, public / name)
        return name

    lines = []
    for line in timeline["lines"]:
        sfx = [
            {**ev, "audio": copy(ev["audio"], f"sfx-{ev['name']}.wav", "timing")}
            if ev.get("audio")
            else ev
            for ev in line["sfx"]
        ]
        lines.append(
            {**line, "audio": copy(line["audio"], Path(line["audio"]).name, "voices"), "sfx": sfx}
        )
    props = {**timeline, "lines": lines, "heroes": hero_names(root)}
    if style is not None and style.drawn:
        props["style"] = {"heroes": style.heroes, "scenes": style.scenes}
        if style.heroes == "drawn":
            props = staged(props)
    props_path = render_dir / "props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return props_path, public


def fingerprint(props: Path, public: Path, animation: Path, art: Path | None = None) -> str:
    h = hashlib.sha256()

    def add(path: Path, name: str) -> None:
        h.update(name.encode() + b"\0")
        h.update(path.read_bytes() if path.is_file() else b"<missing>")
        h.update(b"\0")

    add(props, "props")
    for path in sorted(public.iterdir()):
        add(path, f"public:{path.name}")
    for name in ANIMATION_FILES:
        add(animation / name, f"animation:{name}")
    for path in sorted(p for p in (animation / "src").rglob("*") if p.is_file()):
        add(path, f"animation:{path.relative_to(animation).as_posix()}")
    if art is not None:  # the drawn art the bundle takes from outside animation/ (T43)
        for path in sorted(p for p in art.rglob("*") if p.is_file()):
            add(path, f"art:{path.relative_to(art).as_posix()}")
    return h.hexdigest()


def command(props: Path, public: Path, video: Path) -> list[str]:
    return [
        "npx",
        "--no-install",
        "remotion",
        "render",
        COMPOSITION,
        str(video.resolve()),
        f"--props={props.resolve()}",
        f"--public-dir={public.resolve()}",
        "--codec=h264",
        "--pixel-format=yuv420p",
        "--audio-codec=aac",
        "--sample-rate=48000",
    ]


def render(
    timeline: dict[str, Any], root: Path, force: bool = False, style: Any = None
) -> tuple[Path, bool]:
    """Render one timeline; returns the video path and whether it was rendered (not cached)."""
    animation = root / ANIMATION
    if not (animation / "node_modules").is_dir():
        raise RenderError(f"{animation}/node_modules missing, run `npm ci` in {animation}")
    props, public = stage(root, timeline, style)
    video = video_path(root, timeline["episode"])
    video.parent.mkdir(parents=True, exist_ok=True)
    stamp = video.with_suffix(".mp4.hash")
    art = root / "art" / "drawn" if style is not None and style.drawn else None
    digest = fingerprint(props, public, animation, art)
    if not force and video.is_file() and stamp.is_file() and stamp.read_text().strip() == digest:
        return video, False

    stamp.unlink(missing_ok=True)
    sys.stdout.flush()  # our lines first, then Remotion's progress
    with private_tmp() as env:  # Remotion's bundle must not stay in /tmp (T38)
        result = subprocess.run(command(props, public, video), cwd=animation, env=env)
    if result.returncode != 0 or not video.is_file():
        raise RenderError(f"remotion render failed (exit {result.returncode})")
    stamp.write_text(digest + "\n")
    return video, True


def run(
    episode_path: Path, root: Path, force: bool = False, style_override: str | None = None
) -> tuple[Path, bool, dict[str, Any]]:
    """`hivewood render`: check the episode and its timeline, then render. `style_override`
    is a pilot build's `--style` (T39); drawn art that is missing fails here."""
    from hivewood import style
    from hivewood.episode import episode_file, validate_path

    errors = validate_path(episode_path, root)
    if errors:
        raise RenderError("episode is not valid: " + "; ".join(errors))
    try:
        chosen = style.require(root, style_override)
    except style.StyleError as e:
        raise RenderError(str(e)) from e
    episode = yaml.safe_load(episode_file(episode_path).read_text(encoding="utf-8"))
    timeline = load_timeline(root, episode)
    video, rendered = render(timeline, root, force, chosen)
    return video, rendered, timeline
