import { HERO_COLOR } from "./theme";
import type { Mouth } from "./types";

// Placeholder hero: head, body, arms and a mouth with three openings. The SVG part sets of
// T11/T12 replace it; the props stay (who, mouth, action, talking).
export const Hero: React.FC<{
  who: string;
  name: string;
  mouth: Mouth;
  action: string | null; // point, shrug, laugh, talking, idle; only while its line plays
  talking: boolean;
  frame: number;
  height: number;
  style?: React.CSSProperties;
}> = ({ who, name, mouth, action, talking, frame, height, style }) => {
  const color = HERO_COLOR[who] ?? "#555";
  const bob = talking ? Math.sin(frame / 3) * 3 : 0;
  const tilt = talking && action === "laugh" ? Math.sin(frame / 2) * 6 : 0;
  const arms: Record<string, [number, number]> = {
    point: [10, -70],
    shrug: [-60, 60],
  };
  const [left, right] = (talking && action ? arms[action] : undefined) ?? [20, -20];
  const mouthRy = [3, 12, 22][mouth];
  return (
    <div style={{ position: "absolute", height, width: height * 0.55, ...style }}>
      <svg viewBox="0 0 220 400" width="100%" height="100%">
        <g transform={`translate(0 ${bob})`}>
          <rect x={20} y={380} width={180} height={14} rx={7} fill="rgba(0,0,0,0.18)" />
          <rect x={60} y={300} width={30} height={86} rx={12} fill="#3b2f2f" />
          <rect x={130} y={300} width={30} height={86} rx={12} fill="#3b2f2f" />
          <g transform={`rotate(${left} 55 175)`}>
            <rect x={40} y={170} width={28} height={110} rx={14} fill={color} />
          </g>
          <g transform={`rotate(${right} 165 175)`}>
            <rect x={152} y={170} width={28} height={110} rx={14} fill={color} />
          </g>
          <rect x={50} y={160} width={120} height={160} rx={40} fill={color} />
          <g transform={`rotate(${tilt} 110 150)`}>
            <circle cx={110} cy={95} r={68} fill="#f1c9a5" />
            <circle cx={86} cy={84} r={7} fill="#222" />
            <circle cx={134} cy={84} r={7} fill="#222" />
            <ellipse cx={110} cy={128} rx={22} ry={mouthRy} fill="#5a1e1e" />
          </g>
        </g>
      </svg>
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
    </div>
  );
};
