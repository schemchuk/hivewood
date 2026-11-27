# 005. Picture: Remotion with SVG heroes

Status: PROPOSED (2026-11-27)

## Context
Spec 3.1: simple, almost schematic 2D; heroes look the same in every episode (F8). The factory
renders with Remotion from SVG part sets (factory ADR 004); free for individuals.

## Decision
1. Remotion renders picture, captions and audio into one MP4, locally, 1080x1920, 30 fps.
2. Each hero is a React component from an SVG part set: idle, talking (mouth switch while its
   line plays), and a few poses (point, shrug, laugh). Чорт and Гнідко are designed from
   Volodymyr's reference pictures.
3. Scenes for Плітківці form a library (hut, fence, well, tavern, fair); an episode is data,
   not new code. A new scene is a new component, added by PR.
4. Burned-in Ukrainian captions, large, safe from the Shorts UI overlays.
5. A first frame that works as the cover (no separate thumbnail needed on Shorts).

## Consequences
- New scenes cost a PR; the daily cycle only uses existing scenes, so the brain is told which
  scenes and poses exist.
