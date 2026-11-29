import { Composition } from "remotion";
import { Episode, calculateEpisodeMetadata } from "./Episode";
import { HEIGHT, WIDTH } from "./theme";
import type { Timeline } from "./types";

// One composition for every episode: the episode is data (the timeline passed with --props),
// never new code (ADR 005.3). The default props are a silent sample for the studio.
const SAMPLE: Timeline = {
  format: 1,
  episode: "studio",
  title: "Зразок",
  scene: "fence",
  fps: 30,
  duration: 60,
  seconds: 2,
  stand_in: [],
  lines: [],
  heroes: {},
};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Episode"
    component={Episode}
    durationInFrames={60}
    fps={30}
    width={WIDTH}
    height={HEIGHT}
    calculateMetadata={calculateEpisodeMetadata}
    defaultProps={SAMPLE}
  />
);
