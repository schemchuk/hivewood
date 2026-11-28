# 004. Voices: HolosTTS clones of Volodymyr and his wife

Status: PROPOSED (2026-11-27)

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
