import drawn from "./rig.drawn.json";

// The walk of the drawn style (T41, ADR 009): the four phases of characters/rig.drawn.yaml
// `walk`, written to rig.drawn.json. A pure function of the frame, like pose.ts, so every
// render of a frame is the same. Mirrors assembly's T12; both read the same numbers.

export type WalkPhase = {
  "leg-front": number; // degrees around the hip
  "leg-back": number;
  "arm-front": number; // degrees around the shoulder
  "arm-back": number;
  lift: number; // px in viewBox units, the whole figure goes up
  sway: number; // degrees, the whole figure leans around its feet
};

export type WalkCycle = { cycle: number; phases: WalkPhase[] };

type DrawnHero = { walk?: WalkCycle; views?: Record<string, { walk?: WalkCycle }> };

const WALKERS = drawn.heroes as unknown as Record<string, DrawnHero>;

export const canWalk = (who: string): boolean => WALKERS[who]?.walk !== undefined;

const FIELDS = ["leg-front", "leg-back", "arm-front", "arm-back", "lift", "sway"] as const;

// Eased blend of one phase into the next; the fifth phase is the first, so the cycle loops.
export const walkAt = (cycle: WalkCycle, frame: number): WalkPhase => {
  const n = cycle.phases.length;
  const span = cycle.cycle / n;
  const t = (((frame % cycle.cycle) + cycle.cycle) % cycle.cycle) / span;
  const i = Math.floor(t) % n;
  const k = (1 - Math.cos((t - Math.floor(t)) * Math.PI)) / 2;
  const a = cycle.phases[i];
  const b = cycle.phases[(i + 1) % n];
  return Object.fromEntries(FIELDS.map((f) => [f, a[f] + (b[f] - a[f]) * k])) as WalkPhase;
};

export const walkOf = (who: string, frame: number): WalkPhase => {
  const cycle = WALKERS[who]?.walk;
  if (!cycle) throw new Error(`hero ${who} has no walk in rig.drawn.yaml`);
  return walkAt(cycle, frame);
};

// The walk of one view (T54): `side` when the hero crosses the frame, `back` going away; the
// front walk above is the hero walking toward the viewer.
export const walkOfView = (who: string, view: "side" | "back", frame: number): WalkPhase => {
  const cycle = WALKERS[who]?.views?.[view]?.walk;
  if (!cycle) throw new Error(`hero ${who} has no ${view} walk in rig.drawn.yaml`);
  return walkAt(cycle, frame);
};
