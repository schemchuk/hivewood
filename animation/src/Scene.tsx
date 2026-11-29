import { AbsoluteFill } from "remotion";
import { SCENES } from "./scenes";

// The background of an episode: one drawing per scene of scenes/scenes.yaml (T13). An unknown
// name stops the render; `hivewood validate` catches it long before.
export const Scene: React.FC<{ name: string }> = ({ name }) => {
  const Drawing = SCENES[name];
  if (!Drawing) throw new Error(`unknown scene ${JSON.stringify(name)}`);
  return (
    <AbsoluteFill>
      <Drawing />
    </AbsoluteFill>
  );
};
