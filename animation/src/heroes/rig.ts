// How each hero from heroes/*.svg moves (T11; чорт and Гнідко come with T12). Points are in
// the SVG's 300x400 viewBox. Every SVG has the same part ids: legs, arm-back, body, head
// (with hat, eyes-open, eyes-closed, mouth-closed, mouth-open, mouth-wide inside), arm-front,
// so one component animates them all. Same idea as the beekeeper factory's rig, own art.

import hryts from "./hryts.svg";
import hnidko from "./hnidko.svg";
import odarka from "./odarka.svg";
import opanas from "./opanas.svg";
import stepan from "./stepan.svg";
import chort from "./chort.svg";

export type Rig = {
  svg: string; // bundled url of the SVG
  neck: [number, number]; // the head turns around this point
  front: [number, number]; // shoulder of arm-front (viewer's right)
  back: [number, number]; // shoulder of arm-back (viewer's left)
  blink: number; // frame offset of the blink, so heroes do not blink together
  holds?: boolean; // the back hand holds a prop (Гриць Якович's stick): arm-back stays put
};

export const RIG: Record<string, Rig> = {
  opanas: { svg: opanas, neck: [150, 160], front: [180, 182], back: [120, 182], blink: 0 },
  stepan: { svg: stepan, neck: [150, 176], front: [202, 204], back: [98, 204], blink: 37 },
  odarka: { svg: odarka, neck: [150, 158], front: [186, 184], back: [114, 184], blink: 71 },
  hryts: { svg: hryts, neck: [150, 162], front: [184, 188], back: [116, 188], blink: 19, holds: true },
  chort: { svg: chort, neck: [150, 162], front: [190, 190], back: [110, 190], blink: 53 },
  hnidko: { svg: hnidko, neck: [150, 162], front: [190, 190], back: [110, 190], blink: 83 },
};

export const VIEWBOX = { width: 300, height: 400 };

export const hasRig = (who: string): boolean => who in RIG;
