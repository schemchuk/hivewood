# 009. A walking rig, special rigs, layered scenes with times of day

Status: PROPOSED (2026-12-09, awaits his "так")

## Context
Spec F21-F25, F27. Today a hero has parts `legs`, `arm-back`, `body`, `head`, `arm-front`
(assembly's `HERO_PARTS`) and poses `idle, talking, point, shrug, laugh`; there is no walk.
Assembly draws scenes as one image with optional layers for parallax.

## Decision
1. **Human rig (Опанас, Степан, Одарка, Гриць Якович).** `legs` becomes `leg-front` and
   `leg-back`, each with a `hip` and a `knee` point; the rest keeps its ids. `walk` is a 4-phase
   cycle: legs and arms in opposite phase, a small sway of `body`. Canvas stays 300 x 400.
2. **Special rigs.** чорт: the human rig plus `tail` (own animation, independent of the
   walk) and `trident` (held, like Гриць Якович's stick); `horns` sit inside `head`. Гнідко:
   a quadruped rig with `leg-front-a/b`, `leg-back-a/b` (knees), `mane`, `tail`, `head`
   with `muzzle`, and a horse's 4-beat walk. Each rig lists its part ids in the rig file, so
   assembly reads the parts of a hero instead of one fixed list.
3. **Movements** (`rig.drawn.yaml` `moves`): `walk`, `wave`, `sit`, `carry`, `look_around`,
   `hands_on_hips`, `head_shake`, besides the old five. A movement is a set of per-part
   transforms over time in data, so a new one is data plus drawings.
4. **One source of truth.** `characters/rig.drawn.yaml` -> `rig.json` for Hivewood's own
   render -> `assets.yaml` for assembly. Tests compare the three and every part id in each
   SVG, as today for classic (T34). Assembly learns the rig from `assets.yaml`
   (`HERO_PARTS` per rig, `walk` and the new movements in `capabilities`), and golden frames
   guard the poses (assembly ADR 009). Both renderers are built from the same data so the
   fallback does not drift from the main path.
5. **Scenes in layers.** A scene is `scenes/<place>[-<time>]/layer-*.svg` (for example sky /
   building / trees and fence / road) with a flattened still for the plain path; layers feed
   assembly's parallax. **Time of day is part of the scene id**: `hata-dawn`, `hata-morning`,
   `hata-golden-evening`, `hata-starry-night` (same for річка, колодязь, тин); корчма, гараж,
   кузня and ярмарок have a bare id. The script already names a scene by id, so `script/v1`
   and the director do not change; they only see more scene ids. A script naming an id that
   does not exist (for example a time for a one-picture location) fails `hivewood validate`
   by name.
6. **Smooth script language (F30)** is a `flow` criterion in the script-scoring job's rubric
   (versioned prompt, judged by the brain job, tuned on episodes 001-010), plus a brief to the
   writer in `growth.yaml`; it is a separate task, not part of the art.
7. **Sound.** Steps, hooves and the tail wait for assembly#15 (ElevenLabs); until then the
   nine synthesized sounds and `sounds/match.yaml` are used, and no new sound is required to
   close the art tasks.

## Consequences
- Assembly needs rig-driven parts (its T12) and golden frames for the walk (its T13); its own
  gates and tasks apply (assembly#16).
- The pilot (Опанас, хата) proves the rig and the movement style before the other heroes.
- Gnidko and чорт are the two risky rigs and come last.
