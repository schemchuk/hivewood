import drawn from "./rig.drawn.json";

// The walk of the drawn style (T41, ADR 009): the four phases of characters/rig.drawn.yaml
// `walk`, written to rig.drawn.json. A pure function of the frame, like pose.ts, so every
// render of a frame is the same. Mirrors assembly's T12; both read the same numbers.

// A human walks with leg-front, leg-back, arm-front and arm-back; a quadruped (T46) with
// leg-front-a/b, leg-back-a/b and a head bob. Degrees around the hip / shoulder / neck.
export type WalkPhase = Record<string, number> & {
  lift: number; // px in viewBox units, the whole figure goes up
  sway: number; // degrees, the whole figure leans around its feet
};

export type WalkCycle = { cycle: number; phases: WalkPhase[] };

// A flyer (T80, Бзинька) has no walk: it crosses the frame with its `fly` bob instead.
type Cycles = { cycles?: Record<string, WalkCycle> };
type DrawnHero = { walk?: WalkCycle; views?: Record<string, { walk?: WalkCycle } & Cycles> } & Cycles;

const WALKERS = drawn.heroes as unknown as Record<string, DrawnHero>;

export const canWalk = (who: string): boolean =>
  WALKERS[who]?.walk !== undefined || WALKERS[who]?.cycles?.fly !== undefined;

// Eased blend of one phase into the next; the fifth phase is the first, so the cycle loops.
export const walkAt = (cycle: WalkCycle, frame: number): WalkPhase => {
  const n = cycle.phases.length;
  const span = cycle.cycle / n;
  const t = (((frame % cycle.cycle) + cycle.cycle) % cycle.cycle) / span;
  const i = Math.floor(t) % n;
  const k = (1 - Math.cos((t - Math.floor(t)) * Math.PI)) / 2;
  const a = cycle.phases[i];
  const b = cycle.phases[(i + 1) % n];
  return Object.fromEntries(Object.keys(a).map((f) => [f, a[f] + (b[f] - a[f]) * k])) as WalkPhase;
};

export const walkOf = (who: string, frame: number): WalkPhase => {
  const cycle = WALKERS[who]?.walk;
  if (!cycle) throw new Error(`hero ${who} has no walk in rig.drawn.yaml`);
  return walkAt(cycle, frame);
};

// The walk of one view (T54): `side` when the hero crosses the frame, `back` going away; the
// front walk above is the hero walking toward the viewer.
export const walkOfView = (who: string, view: "side" | "back", frame: number): WalkPhase => {
  const at = WALKERS[who]?.views?.[view];
  const cycle = at?.walk ?? at?.cycles?.fly;
  if (!cycle) throw new Error(`hero ${who} has no ${view} walk in rig.drawn.yaml`);
  const phase = walkAt(cycle, frame);
  return { ...phase, lift: phase.lift ?? 0, sway: phase.sway ?? 0 };
};
