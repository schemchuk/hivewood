import { useId } from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { useSvg } from "./Hero";
import { fontFamily } from "./fonts";
import opanasDrawn from "../../art/drawn/heroes/opanas.svg";
import opanasSide from "../../art/drawn/heroes/opanas-side.svg";
import { canWalk, walkOf, walkOfView, type WalkPhase } from "./heroes/walk";
import drawn from "./heroes/rig.drawn.json";

// A look at the drawn walk (T41), never published: the four phases as a still and a short clip
// of Опанас walking in place and then across the frame. Reads rig.drawn.json and the drawn SVG
// only, the episode render does not use it (the drawn style joins it at T43).
//   npx remotion still WalkSheet ../art/drawn/sheets/opanas-walk.png
//   npx remotion render WalkClip ../art/drawn/sheets/opanas-walk.mp4

const WHO = "opanas";
const SVGS: Record<string, string> = { opanas: opanasDrawn };
const SIDE: Record<string, string> = { opanas: opanasSide };
const RIGD = drawn.heroes as unknown as Record<
  string,
  { neck: number[]; front: number[]; back: number[]; legs: Record<string, { hip: number[] }>; views?: Record<string, { neck: number[]; front: number[]; back: number[]; legs: Record<string, { hip: number[] }> }> }
>;
const H = 640; // hero height on the canvas
const W = (H * drawn.viewbox[0]) / drawn.viewbox[1];

const turn = (scope: string, id: string, deg: number, [x, y]: number[]) =>
  `${scope} [id="${id}"]{transform:rotate(${deg.toFixed(2)}deg);transform-origin:${x}px ${y}px}`;

// `side`: the hero crossing the frame shows its side view (T53), never the front art sliding.
const Walker: React.FC<{ phase: WalkPhase; left: number; top: number; side?: boolean }> = ({ phase, left, top, side = false }) => {
  const markup = useSvg(side ? SIDE[WHO] : SVGS[WHO]);
  const id = useId();
  const scope = `[data-w="${id}"]`;
  const rig = side ? (RIGD[WHO].views?.side ?? RIGD[WHO]) : RIGD[WHO];
  const css = [
    `${scope} svg{width:100%;height:100%;display:block;overflow:visible}`,
    turn(scope, "leg-front", phase["leg-front"], rig.legs["leg-front"].hip),
    turn(scope, "leg-back", phase["leg-back"], rig.legs["leg-back"].hip),
    turn(scope, "arm-front", phase["arm-front"], rig.front),
    turn(scope, "arm-back", phase["arm-back"], rig.back),
  ].join("\n");
  return (
    <div
      data-w={id}
      style={{
        position: "absolute",
        left,
        top,
        width: W,
        height: H,
        transform: `translateY(${-phase.lift * (H / drawn.viewbox[1])}px) rotate(${phase.sway}deg)`,
        transformOrigin: "50% 100%",
      }}
    >
      <style>{css}</style>
      {markup ? <div style={{ width: "100%", height: "100%" }} dangerouslySetInnerHTML={{ __html: markup }} /> : null}
    </div>
  );
};

export const WalkSheet: React.FC = () => {
  const cycle = (drawn.heroes as unknown as Record<string, { walk: { cycle: number } }>)[WHO].walk.cycle;
  return (
    <AbsoluteFill style={{ fontFamily, backgroundColor: "#e9f1df" }}>
      {[0, 1, 2, 3].map((i) => (
        <div key={i}>
          <Walker phase={walkOf(WHO, (i * cycle) / 4)} left={30 + i * (W + 30)} top={40} />
          <div style={{ position: "absolute", left: 30 + i * (W + 30), top: 700, width: W, textAlign: "center", fontSize: 36 }}>
            {`phase ${i + 1}`}
          </div>
        </div>
      ))}
    </AbsoluteFill>
  );
};
export const walkSheetSize = { width: 30 + 4 * (W + 30), height: 760 };

export const WALK_CLIP_FRAMES = 150;
export const walkClipSize = { width: 1080, height: 800 };

export const WalkClip: React.FC = () => {
  const frame = useCurrentFrame();
  if (!canWalk(WHO)) throw new Error(`${WHO} has no walk`);
  const across = frame >= 75;
  const phase = across ? walkOfView(WHO, "side", frame) : walkOf(WHO, frame);
  // in place (toward the viewer) for the first half, then across the frame in the side view
  const x = interpolate(frame, [75, 149], [(1080 - W) / 2, 1080 - W - 20], { extrapolateLeft: "clamp" });
  const startX = frame < 75 ? (1080 - W) / 2 : x;
  return (
    <AbsoluteFill style={{ fontFamily, backgroundColor: "#e9f1df" }}>
      <Walker phase={phase} left={startX} top={20} side={across} />
    </AbsoluteFill>
  );
};
