import { GROUND_Y, WIDTH } from "../theme";
import { Cloud, Frame, Ground, Pot, Sun, Sunflower, Wattle } from "./common";

const G = GROUND_Y;

// тин: the wattle fence between two yards, pots drying on the stakes, sunflowers behind.
export const Fence: React.FC = () => (
  <Frame>
    <Sun x={600} y={730} />
    <Cloud x={300} y={760} />
    <Ground />
    <Sunflower x={150} y={G - 380} h={240} />
    <Sunflower x={930} y={G - 400} h={260} />
    <Wattle x0={0} x1={WIDTH} top={G - 440} bottom={G - 40} />
    <g transform={`rotate(180 ${92 * 2} ${G - 470})`}>
      <Pot x={92 * 2} y={G - 470} />
    </g>
    <g transform={`rotate(180 ${92 * 9} ${G - 470})`}>
      <Pot x={92 * 9} y={G - 470} color="#b3552e" />
    </g>
  </Frame>
);

// хата: a whitewashed hut with a thatched roof, blue window frames, a bench by the wall.
export const Hut: React.FC = () => (
  <Frame>
    <Cloud x={860} y={700} s={0.9} />
    <Ground hills={false} />
    {/* walls */}
    <rect x={90} y={G - 560} width={900} height={520} fill="#f6f1e4" />
    <rect x={90} y={G - 100} width={900} height={60} fill="#c9a77c" />
    {/* thatch */}
    <path
      d={`M40 ${G - 540} L 540 ${G - 900} L 1040 ${G - 540} Q 540 ${G - 500} 40 ${G - 540} Z`}
      fill="#c9a24a"
    />
    {[0, 1, 2, 3, 4, 5, 6].map((i) => (
      <line
        key={i}
        x1={140 + i * 135}
        y1={G - 545}
        x2={540}
        y2={G - 880}
        stroke="#a8842f"
        strokeWidth={5}
      />
    ))}
    {/* windows */}
    {[230, 730].map((x) => (
      <g key={x}>
        <rect x={x - 20} y={G - 470} width={160} height={170} fill="#3b6fa8" />
        <rect x={x} y={G - 450} width={120} height={130} fill="#bfe1f4" />
        <rect x={x + 56} y={G - 450} width={8} height={130} fill="#3b6fa8" />
        <rect x={x} y={G - 392} width={120} height={8} fill="#3b6fa8" />
        <rect x={x - 30} y={G - 300} width={180} height={14} fill="#3b6fa8" />
      </g>
    ))}
    {/* door */}
    <rect x={470} y={G - 400} width={140} height={300} fill="#7a4e2b" />
    <circle cx={590} cy={G - 250} r={8} fill="#3d2414" />
    <Sunflower x={60} y={G - 60} h={330} />
  </Frame>
);

// криниця: a shadoof well (журавель), the long pole over a log frame, a bucket on the chain.
export const Well: React.FC = () => (
  <Frame>
    <Sun x={200} y={720} />
    <Cloud x={820} y={780} s={0.8} />
    <Ground />
    {/* post and pole */}
    <rect x={760} y={G - 620} width={34} height={580} fill="#6e4b2a" />
    <path d={`M740 ${G - 640} L 777 ${G - 600} L 814 ${G - 640}`} stroke="#6e4b2a" strokeWidth={18} fill="none" />
    <line x1={980} y1={G - 470} x2={250} y2={G - 900} stroke="#8a5d33" strokeWidth={20} strokeLinecap="round" />
    <rect x={950} y={G - 500} width={70} height={70} rx={10} fill="#7b7b7b" />
    {/* chain and bucket */}
    <line x1={262} y1={G - 893} x2={262} y2={G - 480} stroke="#555" strokeWidth={5} />
    <path d={`M228 ${G - 480} H 296 L 288 ${G - 410} H 236 Z`} fill="#8a8f95" />
    {/* well box */}
    <rect x={130} y={G - 330} width={270} height={280} fill="#8a5d33" />
    {[0, 1, 2, 3, 4].map((i) => (
      <line key={i} x1={130} x2={400} y1={G - 280 + i * 52} y2={G - 280 + i * 52} stroke="#6e4b2a" strokeWidth={6} />
    ))}
    <rect x={115} y={G - 350} width={300} height={30} fill="#6e4b2a" />
    <Wattle x0={850} x1={WIDTH} top={G - 300} bottom={G - 40} />
  </Frame>
);

// ярмарок: market stalls under striped awnings, bunting, watermelons and apples.
const Stall: React.FC<{ x: number; w: number; a: string; b: string }> = ({ x, w, a, b }) => {
  const stripes = 6;
  const sw = w / stripes;
  return (
    <g>
      <rect x={x + 10} y={G - 560} width={14} height={520} fill="#6e4b2a" />
      <rect x={x + w - 24} y={G - 560} width={14} height={520} fill="#6e4b2a" />
      {Array.from({ length: stripes }, (_, i) => (
        <path
          key={i}
          d={`M${x + i * sw} ${G - 640} H ${x + (i + 1) * sw} V ${G - 560} Q ${x + (i + 0.5) * sw} ${G - 520} ${x + i * sw} ${G - 560} Z`}
          fill={i % 2 ? b : a}
        />
      ))}
      <rect x={x} y={G - 300} width={w} height={260} fill="#a0703f" />
      <rect x={x - 10} y={G - 310} width={w + 20} height={24} fill="#7d5530" />
    </g>
  );
};

export const Fair: React.FC = () => (
  <Frame>
    <Cloud x={540} y={700} />
    <Ground hills={false} />
    <Stall x={30} w={460} a="#d9453b" b="#f6efe0" />
    <Stall x={590} w={460} a="#2f7bbf" b="#f6d34a" />
    {/* watermelons on the left counter */}
    {[110, 210, 310, 160, 260].map((x, i) => (
      <ellipse key={i} cx={x} cy={G - 340 - (i > 2 ? 55 : 0)} rx={56} ry={42} fill="#2f7a2f" stroke="#1f5a1f" strokeWidth={6} />
    ))}
    {/* apples on the right counter */}
    {Array.from({ length: 9 }, (_, i) => (
      <circle key={i} cx={680 + (i % 5) * 70 + (i > 4 ? 35 : 0)} cy={G - 335 - (i > 4 ? 45 : 0)} r={28} fill="#d23a2a" />
    ))}
    {/* bunting */}
    <path d={`M0 ${G - 760} Q 540 ${G - 640} 1080 ${G - 760}`} stroke="#6e4b2a" strokeWidth={4} fill="none" />
    {Array.from({ length: 12 }, (_, i) => {
      const x = 45 + i * 90;
      const t = x / 1080;
      const y = G - 760 + 2 * t * (1 - t) * 120; // on the string's curve
      const colors = ["#d9453b", "#f6c21c", "#2f7bbf", "#3a9a4a"];
      return (
        <path key={i} d={`M${x - 26} ${y} H ${x + 26} L ${x} ${y + 56} Z`} fill={colors[i % 4]} />
      );
    })}
  </Frame>
);

// берег: the river bank where the kums fish: water, reeds, a wooden footbridge, a willow.
export const River: React.FC = () => (
  <Frame>
    <Sun x={830} y={720} />
    <Cloud x={260} y={740} s={0.9} />
    <path d={`M0 ${G - 330} Q 540 ${G - 400} 1080 ${G - 340} V ${G} H 0 Z`} fill="#a9c97a" />
    <rect x={0} y={G - 300} width={WIDTH} height={240} fill="#4f9fd0" />
    {[0, 1, 2].map((i) => (
      <path
        key={i}
        d={`M${120 + i * 300} ${G - 220 + i * 50} q 40 -18 80 0 t 80 0`}
        stroke="#bfe3f7"
        strokeWidth={6}
        fill="none"
        strokeLinecap="round"
      />
    ))}
    {/* willow on the far bank */}
    <rect x={130} y={G - 640} width={40} height={340} fill="#6e4b2a" />
    <ellipse cx={150} cy={G - 660} rx={170} ry={120} fill="#6e9b3a" />
    {[60, 110, 160, 210, 250].map((x) => (
      <path key={x} d={`M${x} ${G - 640} Q ${x - 10} ${G - 500} ${x + 6} ${G - 400}`} stroke="#5e8a30" strokeWidth={12} fill="none" />
    ))}
    {/* footbridge */}
    <rect x={720} y={G - 190} width={360} height={26} fill="#8a5d33" />
    {[760, 900, 1040].map((x) => (
      <rect key={x} x={x} y={G - 190} width={18} height={150} fill="#6e4b2a" />
    ))}
    <Ground hills={false} grass="#86ac44" />
    {/* reeds on our bank */}
    {[40, 75, 110, 960, 995, 1030].map((x, i) => (
      <g key={x}>
        <line x1={x} y1={G - 40} x2={x + (i % 2 ? 8 : -8)} y2={G - 300} stroke="#4f7a28" strokeWidth={8} />
        <rect x={x + (i % 2 ? 2 : -14)} y={G - 330} width={14} height={60} rx={7} fill="#6b3d17" />
      </g>
    ))}
  </Frame>
);
