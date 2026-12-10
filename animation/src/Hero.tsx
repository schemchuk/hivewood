import { useEffect, useId, useState } from "react";
import { cancelRender, continueRender, delayRender } from "remotion";
import { poseOf, type Pose } from "./heroes/pose";
import { RIG, VIEWBOX, hasRig } from "./heroes/rig";
import { HERO_COLOR } from "./theme";
import type { Mouth } from "./types";

// Width over height of a hero's box, the same for the SVG heroes and the placeholder.
export const HERO_ASPECT = VIEWBOX.width / VIEWBOX.height;

// One fetch per SVG for the whole render; the markup is inserted as is, so the art stays the
// file in heroes/ and a redraw needs no code change.
const cache = new Map<string, Promise<string>>();
const loadSvg = (url: string) => {
  if (!cache.has(url)) {
    cache.set(
      url,
      fetch(url).then((r) => {
        if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
        return r.text();
      }),
    );
  }
  return cache.get(url)!;
};

export const useSvg = (url: string) => {
  const [markup, setMarkup] = useState<string | null>(null);
  const [handle] = useState(() => delayRender(`hero ${url}`));
  useEffect(() => {
    loadSvg(url)
      .then((text) => {
        setMarkup(text);
        continueRender(handle);
      })
      .catch((err) => cancelRender(err));
  }, [url, handle]);
  return markup;
};

// Part switches and turns as CSS scoped to this instance: the SVG's own inline
// `display:none` is overridden with !important, transforms use viewBox coordinates.
const poseCss = (scope: string, who: string, pose: Pose) => {
  const rig = RIG[who];
  const part = (id: string) => `${scope} [id="${id}"]`;
  const visible = (id: string, on: boolean) =>
    `${part(id)}{display:${on ? "inline" : "none"} !important}`;
  const turn = (id: string, deg: number, [x, y]: [number, number]) =>
    `${part(id)}{transform:rotate(${deg.toFixed(2)}deg);transform-origin:${x}px ${y}px}`;
  return [
    visible("mouth-closed", pose.mouth === 0),
    visible("mouth-open", pose.mouth === 1),
    visible("mouth-wide", pose.mouth === 2),
    visible("eyes-open", !pose.eyesClosed),
    visible("eyes-closed", pose.eyesClosed),
    turn("head", pose.head, rig.neck),
    turn("arm-front", pose.front, rig.front),
    turn("arm-back", pose.back, rig.back),
  ].join("\n");
};

const SvgHero: React.FC<{ who: string; pose: Pose }> = ({ who, pose }) => {
  const markup = useSvg(RIG[who].svg);
  const instance = useId(); // the same hero may stand several times on a sheet
  const scope = `[data-hero="${instance}"]`;
  return (
    <div
      data-hero={instance}
      style={{ width: "100%", height: "100%", transform: `translateY(${-pose.lift}%)` }}
    >
      <style>{`${scope} svg{width:100%;height:100%;display:block;overflow:visible}\n${poseCss(scope, who, pose)}`}</style>
      {markup ? (
        <div
          style={{ width: "100%", height: "100%" }}
          dangerouslySetInnerHTML={{ __html: markup }}
        />
      ) : null}
    </div>
  );
};

// Stand-in for heroes without a design yet (чорт and Гнідко until T12).
const Placeholder: React.FC<{ who: string; pose: Pose }> = ({ who, pose }) => {
  const color = HERO_COLOR[who] ?? "#555";
  const mouthRy = [3, 12, 22][pose.mouth];
  return (
    <svg viewBox="0 0 300 400" width="100%" height="100%">
      <g transform={`translate(40 ${-pose.lift})`}>
        <rect x={20} y={380} width={180} height={14} rx={7} fill="rgba(0,0,0,0.18)" />
        <rect x={60} y={300} width={30} height={86} rx={12} fill="#3b2f2f" />
        <rect x={130} y={300} width={30} height={86} rx={12} fill="#3b2f2f" />
        <g transform={`rotate(${pose.back} 55 175)`}>
          <rect x={40} y={170} width={28} height={110} rx={14} fill={color} />
        </g>
        <g transform={`rotate(${pose.front} 165 175)`}>
          <rect x={152} y={170} width={28} height={110} rx={14} fill={color} />
        </g>
        <rect x={50} y={160} width={120} height={160} rx={40} fill={color} />
        <g transform={`rotate(${pose.head} 110 150)`}>
          <circle cx={110} cy={95} r={68} fill="#f1c9a5" />
          <circle cx={86} cy={84} r={7} fill="#222" />
          <circle cx={134} cy={84} r={7} fill="#222" />
          <ellipse cx={110} cy={128} rx={22} ry={mouthRy} fill="#5a1e1e" />
        </g>
      </g>
    </svg>
  );
};

// A hero on stage: the SVG design when it exists, the placeholder otherwise. The name sits
// under the feet.
export const Hero: React.FC<{
  who: string;
  name: string;
  mouth: Mouth;
  action: string | null; // point, shrug, laugh, talking, idle; only while its line plays
  talking: boolean;
  frame: number;
  height: number;
  label?: boolean;
  style?: React.CSSProperties;
}> = ({ who, name, mouth, action, talking, frame, height, label = true, style }) => {
  const pose = poseOf(who, action, talking, mouth, frame);
  return (
    <div style={{ position: "absolute", height, width: height * HERO_ASPECT, ...style }}>
      {hasRig(who) ? <SvgHero who={who} pose={pose} /> : <Placeholder who={who} pose={pose} />}
      {label ? (
        <div
          style={{
            textAlign: "center",
            fontSize: 30,
            fontWeight: 700,
            color: "#fff",
            textShadow: "0 2px 6px rgba(0,0,0,0.6)",
            marginTop: -6,
          }}
        >
          {name}
        </div>
      ) : null}
    </div>
  );
};
