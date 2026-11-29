import { GROUND_Y, WIDTH } from "../theme";
import { Floor, Frame } from "./common";

const G = GROUND_Y;

// шинок: a village tavern: log wall, a counter, shelves with bottles, a barrel, a lamp.
export const Tavern: React.FC = () => (
  <Frame sky="#7a5533">
    {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((i) => (
      <rect key={i} x={0} y={540 + i * 70} width={WIDTH} height={62} rx={30} fill="#8c6440" />
    ))}
    {/* lamp */}
    <line x1={540} y1={540} x2={540} y2={700} stroke="#3d2414" strokeWidth={5} />
    <path d="M500 700 H 580 L 600 760 H 480 Z" fill="#d8a43c" />
    <circle cx={540} cy={770} r={18} fill="#ffe8a0" />
    {/* shelves */}
    {[760, 900].map((y, r) => (
      <g key={y}>
        <rect x={110} y={y} width={860} height={18} fill="#4e3220" />
        {Array.from({ length: 9 }, (_, i) => {
          const x = 150 + i * 95 + (r ? 40 : 0);
          const colors = ["#3f7d4a", "#8f3a2a", "#d9c27a", "#3d5f8a"];
          return (
            <g key={i}>
              <rect x={x} y={y - 80} width={34} height={80} rx={8} fill={colors[(i + r) % 4]} />
              <rect x={x + 11} y={y - 104} width={12} height={28} fill={colors[(i + r) % 4]} />
            </g>
          );
        })}
      </g>
    ))}
    <Floor />
    {/* counter behind the heroes */}
    <rect x={60} y={G - 330} width={960} height={290} fill="#5e3b22" />
    <rect x={40} y={G - 350} width={1000} height={36} fill="#3d2414" />
    {/* barrel and mugs */}
    <g>
      <ellipse cx={920} cy={G - 420} rx={90} ry={26} fill="#6e4b2a" />
      <rect x={830} y={G - 420} width={180} height={70} fill="#8a5d33" />
      <rect x={830} y={G - 400} width={180} height={10} fill="#3d3d3d" />
      <rect x={900} y={G - 380} width={14} height={36} fill="#3d3d3d" />
    </g>
    {[170, 260].map((x) => (
      <g key={x}>
        <rect x={x} y={G - 420} width={54} height={70} rx={6} fill="#e8d9a8" />
        <path d={`M${x + 54} ${G - 405} q 26 0 26 22 t -26 22`} stroke="#e8d9a8" strokeWidth={9} fill="none" />
        <ellipse cx={x + 27} cy={G - 420} rx={30} ry={12} fill="#fff" />
      </g>
    ))}
  </Frame>
);

// гараж: where the kums tinker: block wall, a pegboard with tools, a workbench, a tyre,
// the front of an old car under a lamp.
export const Garage: React.FC = () => (
  <Frame sky="#9aa0a4">
    {Array.from({ length: 12 }, (_, r) =>
      Array.from({ length: 6 }, (_, c) => (
        <rect
          key={`${r}-${c}`}
          x={c * 190 - (r % 2 ? 95 : 0)}
          y={520 + r * 80}
          width={182}
          height={72}
          fill="#b3b8bb"
        />
      )),
    )}
    {/* lamp */}
    <line x1={540} y1={520} x2={540} y2={640} stroke="#333" strokeWidth={5} />
    <path d="M490 640 H 590 L 610 680 H 470 Z" fill="#4a6a3a" />
    {/* pegboard with tools */}
    <rect x={120} y={720} width={520} height={300} fill="#c9a77c" />
    <g stroke="#3d3d3d" strokeWidth={14} strokeLinecap="round" fill="none">
      <line x1={180} y1={760} x2={180} y2={920} />
      <circle cx={180} cy={760} r={22} />
      <line x1={270} y1={760} x2={270} y2={950} />
      <path d="M250 760 H 290" />
      <line x1={360} y1={770} x2={420} y2={940} />
      <line x1={470} y1={760} x2={470} y2={900} />
      <rect x={445} y={900} width={50} height={60} fill="#c0392b" stroke="none" />
    </g>
    <circle cx={570} cy={850} r={60} fill="none" stroke="#2f7bbf" strokeWidth={14} />
    {/* tyre */}
    <circle cx={900} cy={G - 470} r={110} fill="#2b2b2b" />
    <circle cx={900} cy={G - 470} r={50} fill="#9aa0a4" />
    <Floor color="#7d7f80" seam="#6a6c6d" />
    {/* workbench */}
    <rect x={60} y={G - 330} width={560} height={36} fill="#6e4b2a" />
    <rect x={80} y={G - 300} width={26} height={260} fill="#6e4b2a" />
    <rect x={574} y={G - 300} width={26} height={260} fill="#6e4b2a" />
    <rect x={160} y={G - 380} width={120} height={50} rx={6} fill="#c0392b" />
    {/* old car front, right */}
    <path
      d={`M700 ${G - 40} V ${G - 330} Q 700 ${G - 420} 800 ${G - 440} H ${WIDTH} V ${G - 40} Z`}
      fill="#5b8fa8"
    />
    <circle cx={790} cy={G - 330} r={36} fill="#fff4c2" stroke="#3d3d3d" strokeWidth={8} />
    <rect x={850} y={G - 300} width={230} height={70} fill="#3d3d3d" />
    <rect x={690} y={G - 110} width={WIDTH - 690} height={34} fill="#9a9a9a" />
  </Frame>
);
