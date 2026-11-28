# 002. Python pipeline on the laptop, CPU only

Status: ACCEPTED (2026-11-28)

## Context
Budget: 10 EUR per month on top of the Claude subscription (spec section 8). The factory runs
its whole pipeline locally for free (factory ADR 002).

## Decision
1. Python package `hivewood`, one CLI, steps `monitor`, `voices`, `timing`, `render`, `check`,
   `release`; each runnable alone; unchanged inputs are skipped by hash.
2. Runs on Volodymyr's laptop, CPU only; no cloud render, no paid service.
3. `check` enforces the output contract: MP4 H.264 yuv420p, 1080x1920, 30 fps, AAC 48 kHz,
   10-30 s (spec F10; longer only by decision), size within postpilot's limits.
4. Tests (pytest), lint (ruff), CI on GitHub Actions.

## Consequences
- The laptop must be on for the daily cycle; the clock catches up after sleep (ADR 007).
- Patterns may be ported from the factory, each port named in the PR.
