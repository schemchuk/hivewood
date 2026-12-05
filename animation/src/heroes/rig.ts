// How each hero from heroes/*.svg moves (T11, T12). The numbers live in characters/rig.yaml
// (T34), the one source shared with assembly; rig.json is written from it by
// `hivewood heroes --write` and a test fails when the two part. Points are in the SVG's
// viewBox. Every SVG has the same part ids: legs, arm-back, body, head (with hat, eyes-open,
// eyes-closed, mouth-closed, mouth-open, mouth-wide inside), arm-front, so one component
// animates them all.

import hryts from "./hryts.svg";
import hnidko from "./hnidko.svg";
import odarka from "./odarka.svg";
import opanas from "./opanas.svg";
import stepan from "./stepan.svg";
import chort from "./chort.svg";
import rig from "./rig.json";

export type Rig = {
  svg: string; // bundled url of the SVG
  neck: [number, number]; // the head turns around this point
  front: [number, number]; // shoulder of arm-front (viewer's right)
  back: [number, number]; // shoulder of arm-back (viewer's left)
  blink: number; // frame offset of the blink, so heroes do not blink together
  holds?: boolean; // the back hand holds a prop (Гриць Якович's stick): arm-back stays put
};

type Numbers = Omit<Rig, "svg">;

const SVG: Record<string, string> = { opanas, stepan, odarka, hryts, chort, hnidko };

export const RIG: Record<string, Rig> = Object.fromEntries(
  Object.entries(rig.heroes as unknown as Record<string, Numbers>)
    .filter(([who]) => who in SVG)
    .map(([who, numbers]) => [who, { ...numbers, svg: SVG[who] }]),
);

export const VIEWBOX = { width: rig.viewbox[0], height: rig.viewbox[1] };

export const hasRig = (who: string): boolean => who in RIG;
