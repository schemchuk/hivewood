import { Garage, Tavern } from "./indoor";
import { Fair, Fence, Hut, River, Well } from "./outdoor";

// Every scene of scenes/scenes.yaml, by its key (T13). tests/test_scenes.py checks that the
// two lists match, so an episode never names a scene the picture cannot draw.
export const SCENES: Record<string, React.FC> = {
  hut: Hut,
  fence: Fence,
  well: Well,
  tavern: Tavern,
  fair: Fair,
  river: River,
  garage: Garage,
};
