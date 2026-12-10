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
};

// Set by `hivewood render` for the drawn heroes (T43): frames the hero walks in, where the walk
// out begins, and the whole length (the lines are already moved by `enter`).
export type Staging = { enter: number; exit_from: number; duration: number };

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
  heroes: Record<string, { name: string }>;
  style?: Style; // absent: classic
  staging?: Staging; // present when the heroes are drawn
};
