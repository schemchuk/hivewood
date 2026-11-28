"""Command line entry point: `hivewood`."""

import argparse
import sys
from collections.abc import Sequence

from hivewood import __version__

# Pipeline steps (ADR 002). Each later task fills one in.
STEPS: dict[str, str] = {
    "monitor": "scan rising Ukrainian Shorts into research/ (T05)",
    "validate": "check an episode.yaml against the cast and scenes (T02)",
    "voices": "voice every line of an episode (T07)",
    "timing": "lay out lines from real audio durations (T09)",
    "render": "render the episode to MP4 with Remotion (T10)",
    "check": "check the MP4 against the output contract (T14)",
    "release": "hand the episode to postpilot as a GitHub release (T17)",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hivewood",
        description="Плітківці studio: research in, daily village sitcom reels out.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="STEP")
    for name, help_text in STEPS.items():
        sub.add_parser(name, help=help_text)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    print(f"hivewood {args.command}: not built yet", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
