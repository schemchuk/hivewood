import drawn from "./rig.drawn.json";
import { walkAt, type WalkCycle, type WalkPhase } from "./walk";

// The movements after walk (T48): wave, sit, carry, look_around, hands_on_hips, head_shake, the
// `cycles` of characters/rig.drawn.yaml written to rig.drawn.json. Each is a loop of a few
// phases blended like the walk, so a frame is always the same. A phase gives only the fields
// the movement turns (leg-front, leg-back, arm-front, arm-back, head, lift, sway); the rest is
// zero. Mirrors assembly's interpreter, which reads the same numbers as `moves` of assets/v1.5.

export const MOVES = ["wave", "sit", "carry", "look_around", "hands_on_hips", "head_shake"] as const;
export type Move = (typeof MOVES)[number];

type Cycled = { cycles?: Record<string, WalkCycle> };
const HEROES = drawn.heroes as unknown as Record<string, Cycled>;

export const canDo = (who: string, move: string): boolean => HEROES[who]?.cycles?.[move] !== undefined;

const ZERO = { "leg-front": 0, "leg-back": 0, "shin-front": 0, "shin-back": 0, "arm-front": 0, "arm-back": 0, head: 0, turn: 0, lift: 0, sway: 0 };

export const moveOf = (who: string, move: Move, frame: number): WalkPhase & typeof ZERO => {
  const cycle = HEROES[who]?.cycles?.[move];
  if (!cycle) throw new Error(`hero ${who} has no ${move} in rig.drawn.yaml`);
  return { ...ZERO, ...walkAt(cycle, frame) };
};
