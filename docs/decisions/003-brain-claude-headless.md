# 003. Brain: Claude headless within the subscription

Status: PROPOSED (2026-11-27)

## Context
Spec: Claude does ideas, scripts and checks within the cheapest subscription, tokens economical.
The factory uses `claude -p` with versioned prompts and limited tools (factory ADR 008).

## Decision
1. Each job is one `claude -p` run with a prompt from `prompts/` (in git), JSON output, a
   timeout, and `--allowedTools` limited to reading the repo and writing one target folder.
   No shell, no network, no git: the service code commits.
2. Jobs: `ideas` (3 ideas from today's research snapshot), `script` (episode.yaml), `review`
   (virality score F7 and content rules C1-C6 as a JSON verdict), `rework` (after a reject).
3. After `script`, `hivewood validate` must pass; errors go back, up to 3 tries, then an alert.
   A script that fails review is never built.
4. The prompts load Volodymyr's voice base (`../beekeeper-ai-integrator/voice/volodymyr.md`,
   read only) for wording, and `docs/virality-model.md` for scoring.
5. Buttons and commands skip the brain, so they cost nothing.

## Consequences
- About 5 runs per day; usage is watched in week one against the plan's limits.
