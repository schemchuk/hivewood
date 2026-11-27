# Hivewood

Read BRIEF.md (Volodymyr's intent) and docs/STATUS.md (where we are) before anything else.

## Language
- Talk to Volodymyr in Ukrainian, always, including technical status.
- Code, comments, commits, docs: English.

## Development process (hard rule)
This project is built "by the rules", unlike the beekeeper factory, where we jumped from an
unclosed interview straight into ADRs and code. Gates, each closed by Volodymyr's explicit "так":

1. Interview: `docs/00-interview.md`. Rounds of max 5-6 questions. Push back on vague answers.
   Close each round with a confirmed summary of about 10 lines.
2. Spec: `docs/01-spec.md` (what and why, no tech).
3. Architecture + decisions: `docs/02-architecture.md`, `docs/decisions/NNN-*.md`.
4. Tasks: `docs/03-tasks.md`, small tasks with acceptance criteria.
5. Code: one task per branch `feat/<task-id>-<slug>`, one PR per task.

Never skip a gate. If something is unclear later, go back to the interview instead of guessing.
No code, no tech stack choice before gate 3 is approved.

## Working rules
- `docs/STATUS.md` is the handoff file: update it at the end of every session.
- Conventional Commits, small commits. Docs may go straight to `main`.
- Ask before: creating the GitHub repo, making anything public, publishing, spending money.
- Secrets only in `.env` (gitignored). Never ask for secrets in chat; Volodymyr edits `.env`.
- Whenever you send him somewhere ("go to X"), give the link right away.
- Check facts with tools before asking him; never ask what the repo already answers.
- The spirit: nothing may make him blush in front of viewers. Straight back, light step,
  ironic smile.

## Neighbours
- `../beekeeper-ai-integrator`: the beekeeper cartoon factory (Remotion, Claude via
  subscription, Telegram bot). Prior art to learn from, not to copy blindly. Do not change it
  from this project, except the shared speech base below. Pylyp and the beekeeper cast must
  not influence Hivewood's scripts: those follow the viral research only.

## Shared base: how Volodymyr talks
- One base for all his projects: `../beekeeper-ai-integrator/voice/volodymyr.md`.
- At session start, process new files in `../beekeeper-ai-integrator/voice/inbox/`.
- At session end, add what you learned about his speech in this session. Phrases are saved
  at once; push them in one PR to that repo at session end. Never record his swearing.
- Tell him which phrases you saved. Biography stays implied (no personal numbers).
- He drops stories and commands mixed in chat, often by voice. Never ask him to use files
  or the inbox himself.
- `../postpilot`: publishing. Contract: `../postpilot/docs/publishing-contract.md`.
  Hivewood hands finished reels to postpilot; do not push Hivewood's own needs into postpilot.
- `../handmake`: the reference for this gated process (`docs/00-interview.md` .. `03-tasks.md`).
