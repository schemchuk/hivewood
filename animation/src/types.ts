// The timeline written by `hivewood timing` (src/hivewood/timing.py, FORMAT 1), plus what
// `hivewood render` adds: hero names from characters/cast.yaml. Audio paths are relative to
// the public dir `hivewood render` stages.

export type Mouth = 0 | 1 | 2;

export type Sfx = { name: string; start: number; audio?: string };

export type Line = {
  index: number;
  who: string;
  text: string;
  audio: string;
  start: number;
  end: number;
  action: string | null;
  shot: string | null;
  onscreen: string | null;
  sfx: Sfx[];
  mouth: string; // one digit per frame of the line: 0 closed, 1 open, 2 wide
  enter?: boolean; // the speaker walks in just before this line (T58)
  exit?: boolean; // the speaker walks out right after it
};

// Set by `hivewood render` for the drawn heroes (T43, T58): per hero, the frames he walks in
// (`in`) and walks out (`out`), only for those the script brings in or sends off; the others
// stand from the first frame to the last. `duration`: the whole length.
export type Span = [number, number];
export type Staging = { duration: number; heroes: Record<string, { in?: Span; out?: Span }> };

export type Style = { heroes: "classic" | "drawn"; scenes: "classic" | "drawn" };

export type Timeline = {
  format: 1;
  episode: string;
  title: string;
  scene: string;
  fps: number;
  duration: number;
  seconds: number;
  stand_in: string[];
  lines: Line[];
  // a guest of the jar (T81): `art` its villager's rig, `svg` / `side` its own art (public dir)
  heroes: Record<string, { name: string; art?: string; svg?: string; side?: string }>;
  style?: Style; // absent: classic
  scene_layers?: string[]; // a place drawn by need (T85): its layers in the public dir
  staging?: Staging; // present when the heroes are drawn
};
