# 001. Episode YAML is the source of truth

Status: ACCEPTED (2026-11-28)

## Context
Spec F5, F8-F10: every episode needs a script with hook, lines per hero, ending, length and a
political flag, and must be rebuilt exactly after a one-line edit. The factory solved this with
one YAML per episode (factory ADR 001) and it works.

## Decision
1. `episodes/NNN-slug/episode.yaml`: id, title, date, source (the research item it came from),
   scene, political (bool), hook, loop, post text, and an ordered list of lines. The brain
   also writes `situation` and `estimate_s` (spec F5; T06); its verdict goes to
   `review.yaml` next to the episode.
2. A line: `who` (key of `cast.yaml`), `ua`, optional `action`, `shot`, `onscreen`, `sfx`,
   `pause`, `flavour` (the source of a flavoured line: `his` or `folk:<id>`, brain rule
   his-words; T06). Ukrainian only (no DE column, unlike the factory).
3. Generated files go to `out/NNN-slug/` and are never edited by hand.
4. Timing comes from real wav durations plus pauses.

## Consequences
- Scripts are diffable and reviewable in git; the brain writes YAML, code validates it.
