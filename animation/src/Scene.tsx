import { AbsoluteFill } from "remotion";
import { GROUND_Y, WIDTH } from "./theme";

// One placeholder for every scene: sky, ground and a wattle fence. The scene library of
// T13 replaces it; the scene name is drawn small so a wrong scene is easy to spot.
export const Scene: React.FC<{ name: string }> = ({ name }) => {
  const stakes = Array.from({ length: 12 }, (_, i) => 40 + i * 92);
  const rows = Array.from({ length: 6 }, (_, i) => GROUND_Y - 420 + i * 52);
  return (
    <AbsoluteFill
      style={{ background: "linear-gradient(180deg, #9fd3f2 0%, #e8f4fb 55%)" }}
    >
      <svg width={WIDTH} height={1920} style={{ position: "absolute" }}>
        <rect x={0} y={GROUND_Y - 60} width={WIDTH} height={1920} fill="#6b8e23" />
        <rect x={0} y={GROUND_Y + 40} width={WIDTH} height={1920} fill="#556b2f" />
        {stakes.map((x) => (
          <rect key={x} x={x} y={GROUND_Y - 470} width={16} height={430} rx={6} fill="#6e4b2a" />
        ))}
        {rows.map((y, i) => (
          <path
            key={y}
            d={`M0 ${y} ${stakes.map((x, k) => `Q ${x + 8} ${y + ((k + i) % 2 ? 18 : -18)} ${x + 54} ${y}`).join(" ")}`}
            stroke="#a0703f"
            strokeWidth={22}
            fill="none"
            strokeLinecap="round"
          />
        ))}
      </svg>
      <div
        style={{
          position: "absolute",
          right: 24,
          top: 24,
          fontSize: 28,
          color: "rgba(0,0,0,0.35)",
        }}
      >
        {name}
      </div>
    </AbsoluteFill>
  );
};
