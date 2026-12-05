import { RIG } from "./rig";
import type { Mouth } from "../types";

// The five poses of characters/rig.yaml `draws` (idle, talking, point, shrug, laugh) as part
// switches and turns. Pure function of the frame, so every render of a frame is the same.

export type Pose = {
  mouth: Mouth;
  eyesClosed: boolean;
  head: number; // degrees, around the neck
  front: number; // arm-front, degrees around its shoulder (negative raises it to the right)
  back: number; // arm-back, degrees around its shoulder (positive raises it to the left)
  lift: number; // px in viewBox units, the whole figure goes up (laugh bounce, shrug)
};

export const poseOf = (
  who: string,
  action: string | null, // the line's action, only while the hero speaks
  talking: boolean,
  mouth: Mouth,
  frame: number,
): Pose => {
  const blinkAt = (frame + (RIG[who]?.blink ?? 0)) % 96;
  const blink = blinkAt < 4;
  const sway = Math.sin(frame / 22) * 1.5;
  const rest: Pose = { mouth: 0, eyesClosed: blink, head: sway, front: 0, back: 0, lift: 0 };
  if (!talking) return rest;
  const back = (deg: number) => (RIG[who]?.holds ? 0 : deg);
  const nod = Math.sin(frame / 5) * 3;
  const swing = Math.sin(frame / 7) * 8;
  switch (action) {
    case "point":
      return { ...rest, mouth, head: -4 + nod / 2, front: -112 + Math.sin(frame / 6) * 4 };
    case "shrug":
      return { ...rest, mouth, head: 8 + nod / 2, front: -52, back: back(52), lift: 4 };
    case "laugh":
      return {
        ...rest,
        mouth: mouth === 0 ? 1 : 2,
        eyesClosed: true,
        head: Math.sin(frame / 2) * 6,
        front: -18 + Math.sin(frame / 3) * 10,
        back: back(14),
        lift: Math.abs(Math.sin(frame / 3)) * 6,
      };
    default: // talking, or a line without an action
      return { ...rest, mouth, head: nod, front: -8 + swing };
  }
};
