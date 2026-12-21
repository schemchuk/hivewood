# Hivewood

Read BRIEF.md (Volodymyr's intent) and docs/STATUS.md (where we are) before anything else.

Uses Volodymyr's brain: his rules for coding agents (language, gates, git, safety, spirit,
his words) come into every Claude Code session from the brain plugin. Agents without the
plugin read `~/.local/share/brain/rules/*.md` at session start. This file holds project
facts only; where it says more than the brain, this file wins here.

## Process
Built by the gates of the brain (`docs/00-interview.md` .. `docs/03-tasks.md`), unlike the
early beekeeper factory. Task branches: `feat/<task-id>-<slug>`.

## His words
His phrases, sayings and stories are saved to his brain (skill `brain:save-words`); scripts
may use them freely, verbatim too (his choice 2026-12-02, no leak guard). Never his personal
data, passwords or secrets. To write in his voice, search the brain (MCP tool `search`).

## Neighbours
- `../beekeeper-ai-integrator`: the beekeeper cartoon factory (Remotion, Claude via
  subscription, Telegram bot). Prior art to learn from, not to copy blindly. Do not change it
  from this project. Since 2026-12-21 (his word, spec F34) the factory is frozen and its heroes
  and places live in Hivewood with new voices; topics still follow the viral research.
- `../postpilot`: publishing. Contract: `../postpilot/docs/publishing-contract.md`.
  Hivewood hands finished reels to postpilot; do not push Hivewood's own needs into postpilot.
- `../handmake`: the reference for this gated process (`docs/00-interview.md` .. `03-tasks.md`).
