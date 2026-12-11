import { Composition, Still } from "remotion";
import { Episode, calculateEpisodeMetadata } from "./Episode";
import { SceneSheet, sceneSheetSize } from "./SceneSheet";
import { SceneStill } from "./SceneStill";
import { Sheet, sheetSize, type SheetProps } from "./Sheet";
import { HEIGHT, WIDTH } from "./theme";
import { MOVE_CLIP_FRAMES, MoveClip, MoveSheet, moveClipSize, moveSheetSize } from "./MoveClip";
import { WALK_CLIP_FRAMES, WalkClip, WalkSheet, walkClipSize, walkSheetSize } from "./WalkClip";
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

const HEROES: SheetProps = {
  heroes: [
    { who: "opanas", name: "кум Опанас" },
    { who: "stepan", name: "кум Степан" },
    { who: "odarka", name: "Одарка" },
    { who: "hryts", name: "дід Гриць Якович" },
    { who: "chort", name: "чорт" },
    { who: "hnidko", name: "кінь Гнідко" },
  ],
};

export const RemotionRoot: React.FC = () => (
  <>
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
  <Still
    id="Sheet"
    component={Sheet}
    {...sheetSize(HEROES.heroes.length)}
    defaultProps={HEROES}
    calculateMetadata={({ props }) => sheetSize(props.heroes.length)}
  />
  <Still id="SceneSheet" component={SceneSheet} {...sceneSheetSize()} />
  <Still
    id="SceneStill"
    component={SceneStill}
    width={WIDTH}
    height={HEIGHT}
    defaultProps={{ scene: "fence" }}
  />
  <Still id="WalkSheet" component={WalkSheet} {...walkSheetSize} />
  <Still id="MoveSheet" component={MoveSheet} {...moveSheetSize} />
  <Composition id="MoveClip" component={MoveClip} durationInFrames={MOVE_CLIP_FRAMES} fps={30} {...moveClipSize} />
  <Composition id="WalkClip" component={WalkClip} durationInFrames={WALK_CLIP_FRAMES} fps={30} {...walkClipSize} />
  </>
);
