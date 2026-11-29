import { GROUND_Y, HEIGHT, WIDTH } from "../theme";

// Pieces shared by the scenes of Плітківці (T13). Flat colours, few shapes (spec 3.1): the
// heroes in front must stay the brightest thing on screen. Every scene is a 1080x1920 SVG;
// the heroes' feet stand on GROUND_Y, the captions cover roughly y 260-640.

export const Frame: React.FC<{ sky?: string; children: React.ReactNode }> = ({
  sky = "url(#sky)",
  children,
}) => (
  <svg
    width={WIDTH}
    height={HEIGHT}
    viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
    style={{ position: "absolute", inset: 0 }}
  >
    <defs>
      <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor="#8fcbef" />
        <stop offset="0.6" stopColor="#e6f3fa" />
      </linearGradient>
    </defs>
    <rect width={WIDTH} height={HEIGHT} fill={sky} />
    {children}
  </svg>
);

export const Sun: React.FC<{ x?: number; y?: number }> = ({ x = 880, y = 700 }) => (
  <circle cx={x} cy={y} r={70} fill="#ffe07a" />
);

export const Cloud: React.FC<{ x: number; y: number; s?: number }> = ({ x, y, s = 1 }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} fill="#fff" opacity={0.9}>
    <ellipse cx={0} cy={0} rx={90} ry={34} />
    <ellipse cx={-50} cy={8} rx={60} ry={26} />
    <ellipse cx={55} cy={10} rx={64} ry={24} />
    <ellipse cx={5} cy={-24} rx={50} ry={30} />
  </g>
);

// Far hills, the grass the heroes stand on and the darker strip under them (Shorts UI band).
export const Ground: React.FC<{ hills?: boolean; grass?: string; soil?: string }> = ({
  hills = true,
  grass = "#7aa33a",
  soil = "#5d7f2b",
}) => (
  <>
    {hills ? (
      <path
        d={`M0 ${GROUND_Y - 250} Q 270 ${GROUND_Y - 360} 560 ${GROUND_Y - 260} T 1080 ${GROUND_Y - 290} V ${GROUND_Y} H 0 Z`}
        fill="#a9c97a"
      />
    ) : null}
    <rect x={0} y={GROUND_Y - 60} width={WIDTH} height={HEIGHT} fill={grass} />
    <rect x={0} y={GROUND_Y + 40} width={WIDTH} height={HEIGHT} fill={soil} />
  </>
);

// A wooden floor for the indoor scenes.
export const Floor: React.FC<{ color?: string; seam?: string }> = ({
  color = "#9a6b3f",
  seam = "#7d5530",
}) => (
  <>
    <rect x={0} y={GROUND_Y - 60} width={WIDTH} height={HEIGHT} fill={color} />
    {[0, 1, 2, 3, 4, 5].map((i) => (
      <line
        key={i}
        x1={0}
        x2={WIDTH}
        y1={GROUND_Y - 30 + i * 70}
        y2={GROUND_Y - 30 + i * 70}
        stroke={seam}
        strokeWidth={6}
      />
    ))}
  </>
);

export const Sunflower: React.FC<{ x: number; y: number; h: number }> = ({ x, y, h }) => (
  <g>
    <rect x={x - 6} y={y - h} width={12} height={h} fill="#4f7a28" />
    <ellipse cx={x + 22} cy={y - h * 0.45} rx={26} ry={11} fill="#4f7a28" />
    {Array.from({ length: 12 }, (_, i) => (
      <ellipse
        key={i}
        cx={x}
        cy={y - h - 34}
        rx={12}
        ry={30}
        fill="#f6c21c"
        transform={`rotate(${i * 30} ${x} ${y - h})`}
      />
    ))}
    <circle cx={x} cy={y - h} r={30} fill="#6b3d17" />
  </g>
);

// Wattle fence (тин): stakes with woven rods; also used as a piece in other scenes.
export const Wattle: React.FC<{ x0: number; x1: number; top: number; bottom: number }> = ({
  x0,
  x1,
  top,
  bottom,
}) => {
  const n = Math.max(2, Math.round((x1 - x0) / 92));
  const step = (x1 - x0) / n;
  const stakes = Array.from({ length: n + 1 }, (_, i) => x0 + i * step);
  const rows = Math.max(2, Math.floor((bottom - top - 30) / 52));
  return (
    <g>
      {stakes.map((x) => (
        <rect key={x} x={x - 8} y={top - 20} width={16} height={bottom - top + 20} rx={6} fill="#6e4b2a" />
      ))}
      {Array.from({ length: rows }, (_, i) => {
        const y = top + 30 + i * 52;
        return (
          <path
            key={y}
            d={`M${x0 - 10} ${y} ${stakes
              .slice(0, -1)
              .map((x, k) => `Q ${x + step / 2} ${y + ((k + i) % 2 ? 16 : -16)} ${x + step} ${y}`)
              .join(" ")}`}
            stroke="#a0703f"
            strokeWidth={22}
            fill="none"
            strokeLinecap="round"
          />
        );
      })}
    </g>
  );
};

// A clay pot (глечик) turned upside down on a stake, as they dry on a тин.
export const Pot: React.FC<{ x: number; y: number; color?: string }> = ({
  x,
  y,
  color = "#c4683a",
}) => (
  <g>
    <path
      d={`M${x - 34} ${y} Q ${x - 46} ${y - 50} ${x - 18} ${y - 70} L ${x - 14} ${y - 92} H ${x + 14} L ${x + 18} ${y - 70} Q ${x + 46} ${y - 50} ${x + 34} ${y} Z`}
      fill={color}
    />
    <rect x={x - 20} y={y - 96} width={40} height={10} rx={4} fill="#9e4f29" />
  </g>
);
