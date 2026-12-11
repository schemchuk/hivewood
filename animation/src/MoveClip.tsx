import { useId } from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { useSvg } from "./Hero";
import { fontFamily } from "./fonts";
import opanasDrawn from "../../art/drawn/heroes/opanas.svg";
import { MOVES, moveOf, type Move } from "./heroes/moves";
import drawn from "./heroes/rig.drawn.json";

// A look at the movements after walk (T48), never published: a contact sheet (one row per
// movement, four moments each) and a clip of Опанас doing them one after another. Reads
// rig.drawn.json and the drawn SVG only, like WalkClip.
//   npx remotion still MoveSheet ../art/drawn/sheets/opanas-moves.png
//   npx remotion render MoveClip ../art/drawn/sheets/opanas-moves.mp4

const WHO = "opanas";
const RIGD = drawn.heroes as unknown as Record<
  string,
  { neck: number[]; front: number[]; back: number[]; legs: Record<string, { hip: number[] }>; cycles: Record<string, { cycle: number }> }
>;
const VB = drawn.viewbox;

const turn = (scope: string, id: string, deg: number, [x, y]: number[]) =>
  `${scope} [id="${id}"]{transform:rotate(${deg.toFixed(2)}deg);transform-origin:${x}px ${y}px}`;

const Figure: React.FC<{ move: Move; frame: number; left: number; top: number; h: number }> = ({ move, frame, left, top, h }) => {
  const markup = useSvg(opanasDrawn);
  const id = useId();
  const scope = `[data-m="${id}"]`;
  const rig = RIGD[WHO];
  const p = moveOf(WHO, move, frame);
  const w = (h * VB[0]) / VB[1];
  const css = [
    `${scope} svg{width:100%;height:100%;display:block;overflow:visible}`,
    turn(scope, "leg-front", p["leg-front"], rig.legs["leg-front"].hip),
    turn(scope, "leg-back", p["leg-back"], rig.legs["leg-back"].hip),
    turn(scope, "arm-front", p["arm-front"], rig.front),
    turn(scope, "arm-back", p["arm-back"], rig.back),
    turn(scope, "head", p.head, rig.neck),
  ].join("\n");
  return (
    <div
      data-m={id}
      style={{
        position: "absolute",
        left,
        top,
        width: w,
        height: h,
        transform: `translateY(${-p.lift * (h / VB[1])}px) rotate(${p.sway}deg)`,
        transformOrigin: "50% 100%",
      }}
    >
      <style>{css}</style>
      {markup ? <div style={{ width: "100%", height: "100%" }} dangerouslySetInnerHTML={{ __html: markup }} /> : null}
    </div>
  );
};

const SH = 300;
const SW = (SH * VB[0]) / VB[1];
const LABEL = 300;
export const moveSheetSize = { width: LABEL + 4 * (SW + 30), height: MOVES.length * (SH + 50) + 20 };

export const MoveSheet: React.FC = () => (
  <AbsoluteFill style={{ fontFamily, backgroundColor: "#e9f1df" }}>
    {MOVES.map((move, row) => {
      const cycle = RIGD[WHO].cycles[move].cycle;
      return (
        <div key={move}>
          <div style={{ position: "absolute", left: 20, top: row * (SH + 50) + SH / 2, fontSize: 38 }}>{move}</div>
          {[0, 1, 2, 3].map((k) => (
            <Figure key={k} move={move} frame={(k * cycle) / 4} left={LABEL + k * (SW + 30)} top={row * (SH + 50) + 20} h={SH} />
          ))}
        </div>
      );
    })}
  </AbsoluteFill>
);

const SEGMENT = 66; // frames each movement plays in the clip
export const MOVE_CLIP_FRAMES = MOVES.length * SEGMENT;
export const moveClipSize = { width: 1080, height: 800 };

export const MoveClip: React.FC = () => {
  const frame = useCurrentFrame();
  const move = MOVES[Math.min(MOVES.length - 1, Math.floor(frame / SEGMENT))];
  const w = (640 * VB[0]) / VB[1];
  return (
    <AbsoluteFill style={{ fontFamily, backgroundColor: "#e9f1df" }}>
      <div style={{ position: "absolute", left: 40, top: 30, fontSize: 56 }}>{move}</div>
      <Figure move={move} frame={frame % SEGMENT} left={(1080 - w) / 2} top={110} h={640} />
    </AbsoluteFill>
  );
};
