# 003. Brain: Claude headless within the subscription

Status: ACCEPTED (2026-11-28)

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
4. The prompts load Volodymyr's words from his brain (the data clone
   `~/.local/share/brain/entries/`, read only, never copied into this public repo) for wording, and `docs/virality-model.md` for
   scoring.
5. Buttons and commands skip the brain, so they cost nothing.
6. The runner is shared, not ported (amended 2026-11-29, his choice "варіант 2"): Hivewood
   depends on the package `brain` from the private repo `my_vision_of-_the_world`, pinned to
   a commit, and uses its `brain.claude.Claude`. `src/hivewood/brain.py` adds only write
   scoping, his words and the validation loop of decision 3. Python 3.12 (the brain needs
   it). CI installs the package with the read-only `BRAIN_READ_TOKEN`.

## Consequences
- A fix in the runner lands once in the brain; Hivewood takes it by moving the pinned
  commit.
- About 5 runs per day; usage is watched in week one against the plan's limits.
