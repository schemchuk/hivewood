import { AbsoluteFill, Img, interpolate, useCurrentFrame } from "remotion";
import { useId } from "react";
import { useSvg } from "./Hero";
import { canWalk, walkAt, walkOfView, type WalkCycle } from "./heroes/walk";
import { poseOf } from "./heroes/pose";
import drawn from "./heroes/rig.drawn.json";
import opanasDrawn from "../../art/drawn/heroes/opanas.svg";
import opanasSide from "../../art/drawn/heroes/opanas-side.svg";
import stepanDrawn from "../../art/drawn/heroes/stepan.svg";
import stepanSide from "../../art/drawn/heroes/stepan-side.svg";
import odarkaDrawn from "../../art/drawn/heroes/odarka.svg";
import odarkaSide from "../../art/drawn/heroes/odarka-side.svg";
import hrytsDrawn from "../../art/drawn/heroes/hryts.svg";
import hrytsSide from "../../art/drawn/heroes/hryts-side.svg";
import chortDrawn from "../../art/drawn/heroes/chort.svg";
import chortSide from "../../art/drawn/heroes/chort-side.svg";
import hnidkoDrawn from "../../art/drawn/heroes/hnidko.svg";
import hnidkoSide from "../../art/drawn/heroes/hnidko-side.svg";
import { GROUND_Y, WIDTH } from "./theme";
import type { Line, Mouth, Staging } from "./types";

import hata_dawn_layer_1_back from "../../art/drawn/scenes/hata-dawn/layer-1-back.svg";
import hata_morning_layer_1_back from "../../art/drawn/scenes/hata-morning/layer-1-back.svg";
import hata_golden_evening_layer_1_back from "../../art/drawn/scenes/hata-golden-evening/layer-1-back.svg";
import hata_starry_night_layer_1_back from "../../art/drawn/scenes/hata-starry-night/layer-1-back.svg";
import river_dawn_layer_1_back from "../../art/drawn/scenes/river-dawn/layer-1-back.svg";
import river_morning_layer_1_back from "../../art/drawn/scenes/river-morning/layer-1-back.svg";
import river_golden_evening_layer_1_back from "../../art/drawn/scenes/river-golden-evening/layer-1-back.svg";
import river_starry_night_layer_1_back from "../../art/drawn/scenes/river-starry-night/layer-1-back.svg";
import well_dawn_layer_1_back from "../../art/drawn/scenes/well-dawn/layer-1-back.svg";
import well_morning_layer_1_back from "../../art/drawn/scenes/well-morning/layer-1-back.svg";
import well_golden_evening_layer_1_back from "../../art/drawn/scenes/well-golden-evening/layer-1-back.svg";
import well_starry_night_layer_1_back from "../../art/drawn/scenes/well-starry-night/layer-1-back.svg";
import fence_dawn_layer_1_back from "../../art/drawn/scenes/fence-dawn/layer-1-back.svg";
import fence_morning_layer_1_back from "../../art/drawn/scenes/fence-morning/layer-1-back.svg";
import fence_golden_evening_layer_1_back from "../../art/drawn/scenes/fence-golden-evening/layer-1-back.svg";
import fence_starry_night_layer_1_back from "../../art/drawn/scenes/fence-starry-night/layer-1-back.svg";
import tavern_layer_1_back from "../../art/drawn/scenes/tavern/layer-1-back.svg";
import garage_layer_1_back from "../../art/drawn/scenes/garage/layer-1-back.svg";
import forge_layer_1_back from "../../art/drawn/scenes/forge/layer-1-back.svg";
import fair_layer_1_back from "../../art/drawn/scenes/fair/layer-1-back.svg";

// The drawn style in the own render (T43, ADR 008/009): the layered scene and the drawn heroes.
// Heroes walk in, stand and speak, walk out; the walk is the same numbers assembly reads
// (characters/rig.drawn.yaml -> rig.drawn.json).
export const DRAWN_SCENES: Record<string, string[]> = {
  "hata-dawn": [hata_dawn_layer_1_back],
  "hata-morning": [hata_morning_layer_1_back],
  "hata-golden-evening": [hata_golden_evening_layer_1_back],
  "hata-starry-night": [hata_starry_night_layer_1_back],
  "river-dawn": [river_dawn_layer_1_back],
  "river-morning": [river_morning_layer_1_back],
  "river-golden-evening": [river_golden_evening_layer_1_back],
  "river-starry-night": [river_starry_night_layer_1_back],
  "well-dawn": [well_dawn_layer_1_back],
  "well-morning": [well_morning_layer_1_back],
  "well-golden-evening": [well_golden_evening_layer_1_back],
  "well-starry-night": [well_starry_night_layer_1_back],
  "fence-dawn": [fence_dawn_layer_1_back],
  "fence-morning": [fence_morning_layer_1_back],
  "fence-golden-evening": [fence_golden_evening_layer_1_back],
  "fence-starry-night": [fence_starry_night_layer_1_back],
  "tavern": [tavern_layer_1_back],
  "garage": [garage_layer_1_back],
  "forge": [forge_layer_1_back],
  "fair": [fair_layer_1_back],
};

export const DrawnScene: React.FC<{ name: string }> = ({ name }) => {
  const layers = DRAWN_SCENES[name];
  if (!layers) throw new Error(`unknown drawn scene ${JSON.stringify(name)}`);
  return (
    <AbsoluteFill>
      {layers.map((src, i) => (
        <Img key={i} src={src} style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }} />
      ))}
    </AbsoluteFill>
  );
};

type DrawnRig = {
  neck: number[];
  front: number[];
  back: number[];
  legs: Record<string, { hip: number[] }>;
  points?: Record<string, number[]>;
  links?: Record<string, { parent?: string; own?: string }>; // T55: a held part, a part's own movement
  cycles?: Record<string, WalkCycle>;
  kind?: string;
  views?: Record<string, DrawnRig>;
};
const RIGD = drawn.heroes as unknown as Record<string, DrawnRig>;
const SVGS: Record<string, string> = {
  opanas: opanasDrawn,
  stepan: stepanDrawn,
  odarka: odarkaDrawn,
  hryts: hrytsDrawn,
  chort: chortDrawn,
  hnidko: hnidkoDrawn,
};
// The side view a hero walks across the frame in (T53/T54): it looks right, so a hero walking
// left is drawn mirrored; standing, the hero turns to the viewer (the front art).
const SIDE_SVGS: Record<string, string> = {
  opanas: opanasSide,
  stepan: stepanSide,
  odarka: odarkaSide,
  hryts: hrytsSide,
  chort: chortSide,
  hnidko: hnidkoSide,
};
// The turn and pivot of the part a held part follows: an arm or the head (their pivots are the
// rig's shoulders and neck), or a leg. Null for a part nothing here turns.
const parentTurn = (
  parent: string,
  rig: DrawnRig,
  step: Record<string, number> | null,
  pose: { head: number; front: number; back: number },
): { deg: number; pivot: number[] } | null => {
  if (parent === "arm-front") return { deg: step ? (step["arm-front"] ?? 0) : pose.front, pivot: rig.front };
  if (parent === "arm-back") return { deg: step ? (step["arm-back"] ?? 0) : pose.back, pivot: rig.back };
  if (parent === "head") return { deg: pose.head, pivot: rig.neck };
  const leg = rig.legs[parent];
  return leg && step ? { deg: step[parent] ?? 0, pivot: leg.hip } : null;
};
const H = 640; // hero height on the canvas, feet on GROUND_Y like the classic heroes
const W = (H * drawn.viewbox[0]) / drawn.viewbox[1];
const K = H / drawn.viewbox[1]; // viewBox units to canvas px

const turn = (scope: string, id: string, deg: number, [x, y]: number[]) =>
  `${scope} [id="${id}"]{transform:rotate(${deg.toFixed(2)}deg);transform-origin:${x}px ${y}px}`;
const show = (scope: string, id: string, on: boolean) =>
  `${scope} [id="${id}"]{display:${on ? "inline" : "none"} !important}`;

export type Move = "walk" | "stand";

const DrawnHero: React.FC<{
  who: string;
  move: Move;
  frame: number; // frames since the hero began to walk (or the episode frame while standing)
  action: string | null;
  talking: boolean;
  mouth: Mouth;
  episodeFrame: number;
  left: number;
  goingLeft?: boolean;
}> = ({ who, move, frame, action, talking, mouth, episodeFrame, left, goingLeft = false }) => {
  const walking = move === "walk";
  // Crossing the frame the hero shows its side, never the front art sliding sideways.
  const markup = useSvg(walking ? SIDE_SVGS[who] : SVGS[who]);
  const id = useId();
  const scope = `[data-d="${id}"]`;
  const rig = walking ? (RIGD[who].views?.side ?? RIGD[who]) : RIGD[who];
  const pose = poseOf(who, action, talking && !walking, mouth, episodeFrame);
  const step = walking ? walkOfView(who, "side", frame) : null;
  const quad = RIGD[who].kind === "quadruped";
  const css = [
    `${scope} svg{width:100%;height:100%;display:block;overflow:visible}`,
    show(scope, "mouth-closed", pose.mouth === 0),
    show(scope, "mouth-open", pose.mouth === 1),
    show(scope, "mouth-wide", pose.mouth === 2),
    show(scope, "eyes-open", !pose.eyesClosed),
    show(scope, "eyes-closed", pose.eyesClosed),
    turn(scope, "head", pose.head + (step && quad ? step.head : 0), rig.neck),
    // a quadruped has no arms and its head bobs with the step
    ...(quad
      ? []
      : [
          turn(scope, "arm-front", step ? step["arm-front"] : pose.front, rig.front),
          turn(scope, "arm-back", step ? step["arm-back"] : pose.back, rig.back),
        ]),
    // every leg of the rig turns around its hip (two for a human, four for a quadruped)
    ...(step ? Object.entries(rig.legs).map(([leg, p]) => turn(scope, leg, step[leg] ?? 0, p.hip)) : []),
    // a part with its own movement (the tail's swish) plays it all the time, standing or walking;
    // the same numbers as `moves` of assets.yaml, driven by the episode frame
    ...Object.entries(rig.links ?? {}).flatMap(([part, { own }]) => {
      const cycle = own ? RIGD[who].cycles?.[own] : undefined;
      return cycle && rig.points?.[part] ? [turn(scope, part, walkAt(cycle, episodeFrame)[part] ?? 0, rig.points[part])] : [];
    }),
    // a held part (the trident) follows the turn of its parent (the hand that holds it)
    ...Object.entries(rig.links ?? {}).flatMap(([part, { parent }]) => {
      const at = parent ? parentTurn(parent, rig, step, pose) : null;
      return at ? [turn(scope, part, at.deg, at.pivot)] : [];
    }),
  ].join("\n");
  const lift = (step ? step.lift : 0) * K + pose.lift;
  const sway = step ? step.sway : 0;
  return (
    <div style={{ position: "absolute", left, top: GROUND_Y - H + 20, width: W, height: H }}>
      <div
        style={{
          position: "absolute",
          left: W * 0.18,
          right: W * 0.18,
          bottom: 6,
          height: 26,
          borderRadius: "50%",
          background: "rgba(40, 24, 12, 0.28)",
        }}
      />
      <div
        data-d={id}
        style={{
          width: "100%",
          height: "100%",
          transform: `translateY(${-lift}px) rotate(${sway}deg)${walking && goingLeft ? " scaleX(-1)" : ""}`,
          transformOrigin: "50% 100%",
        }}
      >
        <style>{css}</style>
        {markup ? <div style={{ width: "100%", height: "100%" }} dangerouslySetInnerHTML={{ __html: markup }} /> : null}
      </div>
    </div>
  );
};

// Heroes with a line, in order of the first line, each on its own mark. Who is there when it
// starts stands from the first frame; who the script brings in walks from the nearer side to his
// mark, who it sends off walks out to the nearer side, each at his own time (T58: as in a
// feature film, never in step; frames set by `hivewood render`).
export const DrawnStage: React.FC<{
  lines: Line[];
  staging: Staging;
  mouthAt: (line: Line, frame: number) => Mouth;
}> = ({ lines, staging, mouthAt }) => {
  const frame = useCurrentFrame();
  const cast = [...new Set(lines.map((l) => l.who))].filter((who) => who !== "narrator");
  const current = lines.find((l) => l.start <= frame && frame < l.end);
  const slot = (WIDTH - 2 * 40) / cast.length;
  return (
    <AbsoluteFill>
      {cast.map((who, i) => {
        if (!SVGS[who] || !SIDE_SVGS[who] || !canWalk(who))
          throw new Error(`hero ${who} has no drawn art, no side view or no walk yet`);
        const mark = 40 + slot * i + (slot - W) / 2;
        const leftSide = mark + W / 2 < WIDTH / 2; // the nearer edge of the frame
        const offLeft = -W - 20;
        const offRight = WIDTH + 20;
        const { in: walkIn, out: walkOut } = staging.heroes[who] ?? {};
        if (walkIn && frame < walkIn[0]) return null; // not here yet
        if (walkOut && frame >= walkOut[1]) return null; // gone
        let move: Move = "stand";
        let left = mark;
        let walked = frame;
        let goingLeft = false;
        if (walkIn && frame < walkIn[1]) {
          move = "walk";
          walked = frame - walkIn[0];
          goingLeft = !leftSide;
          left = interpolate(frame, walkIn, [leftSide ? offLeft : offRight, mark]);
        } else if (walkOut && frame >= walkOut[0]) {
          move = "walk";
          walked = frame - walkOut[0];
          goingLeft = leftSide;
          left = interpolate(frame, walkOut, [mark, leftSide ? offLeft : offRight]);
        }
        const talking = current?.who === who;
        return (
          <DrawnHero
            key={who}
            who={who}
            move={move}
            frame={walked}
            action={talking && current ? current.action : null}
            talking={talking}
            mouth={talking && current ? mouthAt(current, frame) : 0}
            episodeFrame={frame}
            left={left}
            goingLeft={goingLeft}
          />
        );
      })}
    </AbsoluteFill>
  );
};
