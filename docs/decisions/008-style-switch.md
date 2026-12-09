# 008. A style switch, not a replacement of the art

Status: PROPOSED (2026-12-09, awaits his "так")

## Context
Spec F26, F27. The daily release must not stop while six heroes and eight locations are
redrawn (F21-F23). The old art (SVG heroes in `animation/src/heroes/`, scene stills in
`assets/scenes/`) is the fallback.

## Decision
1. `characters/style.yaml` holds two keys, `heroes` and `scenes`, each `classic | drawn`. It is
   read on **every run** of the cycle (build, assets, render), like `growth.yaml`; a missing
   file means `classic` for both.
2. The two styles live side by side: classic stays where it is; drawn art goes to
   `art/drawn/` (`heroes/<id>.svg`, `scenes/<place>[-<time>]/layer-*.svg` plus a still per
   scene) and the rig of the drawn heroes to `characters/rig.drawn.yaml`. His sheets and
   pictures are copied to `art/reference/` with a `rights.yaml` (`ai_generated`).
3. `hivewood assets` and the own render pick the art by the switch; the script sees the
   scene ids of the chosen style. Heroes and scenes switch independently, so a pilot can show
   `drawn` heroes in a `classic` scene.
4. `drawn` is set only when all six heroes and all eight locations are done and he says
   "так". Until then a drawn hero or scene appears only in pilot builds
   (`hivewood build --style drawn`), never in the daily release.
5. Going back is one line. Deleting the classic files is a separate, later task with his word.

## Consequences
- Two art sets in the repo for a while; tests must pass for both (a test per style).
- No code change is needed to roll back; the switch is data.
- The scene ids differ per style (drawn adds times of day), so the writer's list of scene ids
  comes from the active style.
