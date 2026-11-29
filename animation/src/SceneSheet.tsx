import { AbsoluteFill } from "remotion";
import { fontFamily } from "./fonts";
import { HERO_ASPECT, Hero } from "./Hero";
import { Scene } from "./Scene";
import { SCENES } from "./scenes";
import { GROUND_Y, HEIGHT, WIDTH } from "./theme";

// The scene sheet for Volodymyr's glance (T13): every scene as a small phone frame with two
// heroes in front, where an episode puts them. Rendered as a still, never published:
//   npx remotion still SceneSheet ../docs/scenes/t13-sheet.png

const SCALE = 0.3;
const COLS = 4;
const GAP = 24;
const LABEL = 56;
const CELL_W = WIDTH * SCALE;
const CELL_H = HEIGHT * SCALE;
const PAIR = ["opanas", "stepan"];

const rows = () => Math.ceil(Object.keys(SCENES).length / COLS);

export const sceneSheetSize = () => ({
  width: Math.ceil(GAP + COLS * (CELL_W + GAP)),
  height: Math.ceil(GAP + rows() * (CELL_H + LABEL + GAP)),
});

export const SceneSheet: React.FC = () => {
  const height = 540;
  const width = height * HERO_ASPECT;
  const slot = (WIDTH - 80) / PAIR.length;
  return (
    <AbsoluteFill style={{ fontFamily, backgroundColor: "#e9f1df" }}>
      {Object.keys(SCENES).map((name, i) => (
        <div
          key={name}
          style={{
            position: "absolute",
            left: GAP + (i % COLS) * (CELL_W + GAP),
            top: GAP + Math.floor(i / COLS) * (CELL_H + LABEL + GAP),
          }}
        >
          <div style={{ height: LABEL, fontSize: 34, fontWeight: 800, color: "#2a1a12" }}>
            {name}
          </div>
          <div style={{ width: CELL_W, height: CELL_H, overflow: "hidden", position: "relative" }}>
            <div
              style={{
                width: WIDTH,
                height: HEIGHT,
                transform: `scale(${SCALE})`,
                transformOrigin: "0 0",
                position: "relative",
              }}
            >
              <Scene name={name} />
              {PAIR.map((who, k) => (
                <Hero
                  key={who}
                  who={who}
                  name={who}
                  mouth={k === 0 ? 1 : 0}
                  action={k === 0 ? "point" : null}
                  talking={k === 0}
                  frame={10}
                  height={height}
                  label={false}
                  style={{ left: 40 + slot * k + (slot - width) / 2, top: GROUND_Y - height + 20 }}
                />
              ))}
            </div>
          </div>
        </div>
      ))}
    </AbsoluteFill>
  );
};
