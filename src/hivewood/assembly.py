"""The shared renderer `schemchuk/assembly` on this machine (task T32, assembly ADR 010).

Assembly renders a director's `shotplan/v1` with a project's assets. It lives in its own
clone (`~/.local/share/assembly`, `ASSEMBLY_HOME` overrides; updates are `git pull` there,
assembly ADR 008) and is run through `uv run --project <clone> assembly ...`. Assembly never
writes to this repo.

Hivewood speaks the contract majors in `CONTRACTS`. The clone publishes each contract it
speaks as `schema/<name>.v<major>.json`; a clone without ours (say it moved to `assets/v2`)
is refused by name, so a breaking change never reaches a reel unseen.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from hivewood.scratch import private_tmp

__all__ = [
    "CONTRACTS",
    "Assembly",
    "AssemblyError",
    "Capabilities",
    "assembly_home",
]

log = logging.getLogger("hivewood.assembly")

ASSEMBLY_HOME = Path("~/.local/share/assembly")
CONTRACTS = {"assets": 1, "render": 1}  # the majors Hivewood speaks
CLONE_HINT = (
    "git clone https://github.com/schemchuk/assembly ~/.local/share/assembly && "
    "uv run --project ~/.local/share/assembly assembly setup"
)
TIMEOUT = 120  # seconds; a render passes its own
NOT_MADE = ": not made: "  # how `assembly sfx` / `music` says a file was not made, and why
TAIL = 600  # characters of a failing run's output kept in the error


class AssemblyError(Exception):
    """Assembly is missing, speaks another contract, or its CLI failed; says which."""


@dataclass(frozen=True)
class Capabilities:
    """What the adapter renders (`assembly capabilities --json`)."""

    adapter: str
    sizes: tuple[str, ...]
    angles: tuple[str, ...]
    moves: tuple[str, ...]
    transitions: tuple[str, ...]
    poses: tuple[str, ...]
    # Movements a hero plays across a shot (assembly T13); empty for an assembly older than that.
    movements: tuple[str, ...] = ()


LISTS = ("sizes", "angles", "moves", "transitions", "poses")


def assembly_home() -> Path:
    return Path(os.environ.get("ASSEMBLY_HOME") or ASSEMBLY_HOME).expanduser()


def _majors(schema: Path, name: str) -> list[int]:
    return sorted(
        int(m.group(1))
        for p in schema.glob(f"{name}.v*.json")
        if (m := re.fullmatch(rf"{re.escape(name)}\.v(\d+)\.json", p.name))
    )


class Assembly:
    """The clone, checked once; `run` calls its CLI."""

    def __init__(self, home: Path | None = None, uv: str | None = None) -> None:
        self.home = home or assembly_home()
        if not (self.home / "pyproject.toml").exists():
            raise AssemblyError(f"no assembly clone at {self.home}; install it: {CLONE_HINT}")
        found = uv or shutil.which("uv")
        if found is None:
            raise AssemblyError("uv is not on PATH; assembly runs through `uv run --project`")
        self.uv = found
        self.check_contracts()

    def check_contracts(self) -> None:
        schema = self.home / "schema"
        for name, major in CONTRACTS.items():
            have = _majors(schema, name)
            if major in have:
                continue
            spoken = ", ".join(f"{name}/v{m}" for m in have) or "none"
            raise AssemblyError(
                f"assembly at {self.home} speaks {name}: {spoken}; hivewood speaks {name}/v{major}"
            )

    def run(self, *args: str, timeout: int = TIMEOUT) -> str:
        """`assembly <args>`; its stdout, or AssemblyError naming the command and its output."""
        cmd = [self.uv, "run", "--quiet", "--project", str(self.home), "assembly", *args]
        what = "assembly " + " ".join(args)
        try:
            with private_tmp() as env:  # its Remotion bundle must not stay in /tmp (T38)
                done = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=timeout, check=False, env=env
                )
        except subprocess.TimeoutExpired as e:
            raise AssemblyError(f"{what}: no answer in {timeout} s") from e
        except OSError as e:
            raise AssemblyError(f"{what}: {e}") from e
        if done.returncode != 0:
            said = (done.stderr.strip() or done.stdout.strip())[-TAIL:]
            raise AssemblyError(f"{what}: exit {done.returncode}: {said}")
        for line in done.stderr.splitlines():
            if NOT_MADE in line:  # exit 0 all the same: the reason must reach the journal (T89)
                log.warning("%s", line.strip())
        return done.stdout

    def capabilities(self) -> Capabilities:
        out = self.run("capabilities", "--json")
        try:
            data = json.loads(out)
        except json.JSONDecodeError as e:
            raise AssemblyError(f"assembly capabilities --json: not JSON: {out[:200]!r}") from e
        missing = [k for k in ("adapter", *LISTS) if k not in data]
        if missing:
            raise AssemblyError(f"assembly capabilities --json: no {', '.join(missing)}")
        return Capabilities(
            adapter=str(data["adapter"]),
            movements=tuple(str(v) for v in data.get("movements") or ()),
            **{k: tuple(str(v) for v in data[k]) for k in LISTS},
        )
