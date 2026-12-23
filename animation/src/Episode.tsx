import { Audio } from "@remotion/media";
import {
  AbsoluteFill,
  CalculateMetadataFunction,
  Sequence,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { fontFamily } from "./fonts";
import { HERO_ASPECT, Hero } from "./Hero";
import { DrawnScene, DrawnStage } from "./DrawnStage";
import { Scene } from "./Scene";
import { GROUND_Y, SAFE, WIDTH } from "./theme";
import type { Line, Mouth, Timeline } from "./types";

export const calculateEpisodeMetadata: CalculateMetadataFunction<Timeline> = ({
  props,
}) => ({
  durationInFrames: Math.max(1, props.duration),
  fps: props.fps,
  defaultOutName: "video",
});

// Who is on screen: every hero with a line, in order of the first line; the narrator is
// heard and captioned, never drawn (T78).
export const NARRATOR = "narrator";
const castOf = (lines: Line[]) =>
  [...new Set(lines.map((l) => l.who))].filter((who) => who !== NARRATOR);

const mouthAt = (line: Line, frame: number): Mouth => {
  const level = Number(line.mouth[frame - line.start] ?? "0");
  return (level === 1 || level === 2 ? level : 0) as Mouth;
};

const Stage: React.FC<{ timeline: Timeline }> = ({ timeline }) => {
  const frame = useCurrentFrame();
  const cast = castOf(timeline.lines);
  const current = timeline.lines.find((l) => l.start <= frame && frame < l.end);
  const height = cast.length > 3 ? 470 : 540;
  const width = height * HERO_ASPECT;
  const slot = (WIDTH - 2 * 40) / cast.length;
  return (
    <AbsoluteFill>
      {cast.map((who, i) => {
        const talking = current?.who === who;
        return (
          <Hero
            key={who}
            who={who}
            name={timeline.heroes[who]?.name ?? who}
            mouth={talking && current ? mouthAt(current, frame) : 0}
            action={talking && current ? current.action : null}
            talking={talking}
            frame={frame}
            height={height}
            style={{
              left: 40 + slot * i + (slot - width) / 2,
              top: GROUND_Y - height + 20,
              transform: `scale(${talking ? 1.06 : 1})`,
              transformOrigin: "50% 100%",
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};

// Burned-in caption (spec: every line, Ukrainian), in the upper band clear of the Shorts UI.
// No fade-in: the first frame is the cover (ADR 005.5) and must show the first line.
const Caption: React.FC<{ line: Line; name: string }> = ({ line, name }) => (
  <AbsoluteFill style={{ top: SAFE.top, alignItems: "center" }}>
    <div
      style={{
        margin: `0 ${SAFE.side}px`,
        padding: "26px 40px",
        borderRadius: 32,
        backgroundColor: "rgba(0, 0, 0, 0.66)",
        textAlign: "center",
      }}
    >
      <div
        style={{
          color: "#ffd27a",
          fontSize: 38,
          fontWeight: 800,
          marginBottom: 6,
        }}
      >
        {name}
      </div>
      <div style={{ color: "#fff", fontSize: 60, fontWeight: 700, lineHeight: 1.22 }}>
        {line.text}
      </div>
    </div>
  </AbsoluteFill>
);

export const Episode: React.FC<Timeline> = (timeline) => (
  <AbsoluteFill style={{ fontFamily, backgroundColor: "#000" }}>
    {timeline.style?.scenes === "drawn" ? <DrawnScene name={timeline.scene} layers={timeline.scene_layers} /> : <Scene name={timeline.scene} />}
    {timeline.style?.heroes === "drawn" && timeline.staging ? (
      <DrawnStage
        lines={timeline.lines}
        staging={timeline.staging}
        mouthAt={mouthAt}
        heroes={timeline.heroes}
      />
    ) : (
      <Stage timeline={timeline} />
    )}
    {timeline.lines.map((line, i) => {
      // The caption stays up through the breath after the line, until the next one starts.
      const next = timeline.lines[i + 1];
      const until = next ? next.start : timeline.staging ? line.end + 20 : timeline.duration;
      return (
        <Sequence
          key={line.index}
          from={line.start}
          durationInFrames={Math.max(1, until - line.start)}
          name={`${line.who} ${line.index}`}
        >
          <Audio src={staticFile(line.audio)} />
          {line.sfx
            .filter((event) => event.audio)
            .map((event) => (
              <Sequence
                key={event.name}
                from={event.start - line.start}
                name={`sfx ${event.name}`}
                layout="none"
              >
                <Audio src={staticFile(event.audio!)} />
              </Sequence>
            ))}
          <Caption line={line} name={timeline.heroes[line.who]?.name ?? line.who} />
        </Sequence>
      );
    })}
  </AbsoluteFill>
);
