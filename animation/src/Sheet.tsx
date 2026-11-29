import { AbsoluteFill } from "remotion";
import { fontFamily } from "./fonts";
import { HERO_ASPECT, Hero } from "./Hero";
import type { Mouth } from "./types";

// The design sheet for Volodymyr's "так" (T11, T12): the heroes side by side, one column
// each, one row per pose of characters/cast.yaml. Rendered as a still, never published:
//   npx remotion still Sheet ../docs/heroes/sheet.png --props='{"heroes":[...]}'

export type SheetProps = { heroes: { who: string; name: string }[] };

// Each pose shown at a frame that catches it well; mouth as the timeline would give it.
const ROWS: { action: string; talking: boolean; mouth: Mouth; frame: number }[] = [
  { action: "idle", talking: false, mouth: 0, frame: 10 },
  { action: "talking", talking: true, mouth: 1, frame: 8 },
  { action: "point", talking: true, mouth: 1, frame: 10 },
  { action: "shrug", talking: true, mouth: 0, frame: 10 },
  { action: "laugh", talking: true, mouth: 2, frame: 5 },
];

const CELL = 430; // hero height on the sheet
const LABEL = 150; // width of the pose column

export const sheetSize = (heroes: number) => ({
  width: LABEL + heroes * Math.ceil(CELL * HERO_ASPECT) + 40,
  height: 110 + ROWS.length * (CELL + 20),
});

export const Sheet: React.FC<SheetProps> = ({ heroes }) => {
  const width = Math.ceil(CELL * HERO_ASPECT);
  return (
    <AbsoluteFill style={{ fontFamily, backgroundColor: "#e9f1df" }}>
      {heroes.map((h, i) => (
        <div
          key={h.who}
          style={{
            position: "absolute",
            top: 30,
            left: LABEL + i * width,
            width,
            textAlign: "center",
            fontSize: 40,
            fontWeight: 800,
            color: "#2a1a12",
          }}
        >
          {h.name}
        </div>
      ))}
      {ROWS.map((row, r) => (
        <div key={row.action}>
          <div
            style={{
              position: "absolute",
              left: 20,
              top: 110 + r * (CELL + 20) + CELL / 2 - 20,
              fontSize: 32,
              color: "#5b4a3a",
            }}
          >
            {row.action}
          </div>
          {heroes.map((h, i) => (
            <Hero
              key={h.who}
              who={h.who}
              name={h.name}
              mouth={row.mouth}
              action={row.talking ? row.action : null}
              talking={row.talking}
              frame={row.frame}
              height={CELL}
              label={false}
              style={{ left: LABEL + i * width, top: 110 + r * (CELL + 20) }}
            />
          ))}
        </div>
      ))}
    </AbsoluteFill>
  );
};
