// Frame and layout shared by the heroes and the scenes.

export const WIDTH = 1080;
export const HEIGHT = 1920;

// Shorts overlays: the top bar, the title/channel block at the bottom and the button
// column on the right. Captions stay in the upper band, heroes in the middle.
export const SAFE = { top: 260, side: 90, bottom: 560 };

export const HERO_COLOR: Record<string, string> = {
  opanas: "#c0392b",
  stepan: "#2e86c1",
  odarka: "#d35400",
  hryts: "#7d6608",
  chort: "#1c1c1c",
  hnidko: "#8e5b3a",
};

export const GROUND_Y = 1360; // feet of the heroes
