import { Scene } from "./Scene";

// One scene alone at the reel's size, no heroes, no captions (T33): the image the shared
// renderer assembly draws behind the heroes. `hivewood scenes export` renders it once per
// scene id into assets/scenes/<id>.png.
export type SceneStillProps = { scene: string };

export const SceneStill: React.FC<SceneStillProps> = ({ scene }) => <Scene name={scene} />;
