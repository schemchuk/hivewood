# 004. Voices: HolosTTS clones of Volodymyr and his wife

Status: ACCEPTED (2026-11-28), amended 2026-11-29 (T08 audition, see below)

## Context
Spec 3.2: Опанас, Степан and Гриць Якович speak with Volodymyr's voice, Одарка with his wife's. The
factory already clones Volodymyr in Ukrainian with HolosTTS (factory ADR 003); HolosTTS preset
voices were taken without their owners' consent and must not be used as they are.

## Decision
1. HolosTTS for all Ukrainian lines, settings per hero in `characters/cast.yaml`.
2. Опанас: Volodymyr's clone. Степан: the same clone with `fx` lower and hoarse. Гриць
   Якович: the same clone with pitch/tempo `fx` (older, slower). The three men are auditioned
   side by side and must be told apart by ear.
   Одарка: his wife's clone from her own recording.
3. Чорт and Гнідко: mixes of two preset voices plus `fx`, so no single real person's voice is
   reproduced; auditioned before use.
4. One interface `synthesize(text, voice) -> wav`; loudness normalised, 48 kHz.
5. `consent/` in the repo states who agreed to which use, with the date (no recordings in git).
6. Every reel is labelled AI in postpilot (`ai: true`).

## Consequences
- Recordings stay local, outside git. Clone quality is checked by audition before episode 1.

## Amendment 2026-11-29 (T08 audition, Volodymyr's choice)
Decision 2 changed after he listened. Степан and Гриць Якович no longer use his clone: the
pitch-shifted clone did not set the three men apart, and a 4-semitone shift sounded metallic.
- Опанас: his clone, HolosTTS speed 1.1. Одарка: his wife's clone, speed 1.2.
- Степан, Гриць Якович, Гнідко: the beekeeper factory's wolf, bear and hedgehog preset mixes
  (his explicit choice), with light fx. Чорт: a preset mix of its own, never his clone.
- Lesson: keep rubberband pitch shifts within about 2 semitones; slow or speed a voice with
  the engine's `speed`, not with fx tempo.
Settings: `characters/cast.yaml`. The audition tool: `tools/audition.py`.
