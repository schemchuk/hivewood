# 001. Episode YAML is the source of truth

Status: PROPOSED (2026-11-27)

## Context
Spec F5, F8-F10: every episode needs a script with hook, lines per hero, ending, length and a
political flag, and must be rebuilt exactly after a one-line edit. The factory solved this with
one YAML per episode (factory ADR 001) and it works.

## Decision
1. `episodes/NNN-slug/episode.yaml`: id, title, date, source (the research item it came from),
   scene, political (bool), hook, loop, post text, and an ordered list of lines.
2. A line: `who` (key of `cast.yaml`), `ua`, optional `action`, `shot`, `onscreen`, `sfx`,
   `pause`. Ukrainian only (no DE column, unlike the factory).
3. Generated files go to `out/NNN-slug/` and are never edited by hand.
4. Timing comes from real wav durations plus pauses.

## Consequences
- Scripts are diffable and reviewable in git; the brain writes YAML, code validates it.
