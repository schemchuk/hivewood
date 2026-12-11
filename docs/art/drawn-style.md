# Drawn style: the art spec (T39)

For the drawn art of track E (spec 5.8, ADR 008 and 009). His sheets and pictures are in
`art/reference/` (rights in `art/reference/rights.yaml`, all `ai_generated`); the drawn art is
redrawn over them as SVG in `art/drawn/`. Voice, words, world and heroes stay as the brain
and the earlier rounds set them. Everything below is what T40-T42 build to; he reads this page
and says ok before T40 starts.

## Heroes

- **Canvas** 300 x 400 (`viewBox="0 0 300 400"`), the hero stands on y = 400, centred on x = 150,
  full height about 360; the same canvas as the classic heroes, so the stage does not change.
- **File** `art/drawn/heroes/<id>.svg`, ids `opanas stepan odarka hryts chort hnidko`.
  One group per part, found by its `id`; each part is a flat vector shape (no embedded images).
- **Human rig** (Опанас, Степан, Одарка, Гриць Якович), back to front:
  `leg-back`, `arm-back`, `body`, `head`, `leg-front`, `arm-front`. `head` holds `eyes-open`,
  `eyes-closed`, `mouth-closed`, `mouth-open`, `mouth-wide` (and any hat or glasses, so they
  turn with the head). The front arm is the viewer's right.
- **Views** (T53): a hero that walks across the frame has three looks: the front art above (toward
  the viewer), `art/drawn/heroes/<id>-side.svg` (looks right; mirrored to walk left) and
  `<id>-back.svg` (away from the viewer). Same canvas, part ids (the back view has no face parts)
  and feet on y = 400; each has its own joints and `walk` in the rig file. Opanas first.
- **Joint points** in the rig file, in canvas units: `neck` (the head turns round it), `hip`
  and `knee` for each of `leg-front` and `leg-back`, `front` and `back` (shoulders of the two
  arms). A part rotates round its own joint; a missing point fails by name (T40 test).
- **Special rigs** (T45, T46, drawn): чорт adds `tail` and `trident` (horns inside `head`);
  Гнідко is a quadruped: `leg-front-a/b`, `leg-back-a/b` with knees, `mane`, `tail`, `head`
  with `muzzle`.
- **Poses and movements** start with the five of today (`idle talking point shrug laugh`),
  then `walk`, `wave`, `sit`, `carry`, `look_around`, `hands_on_hips`, `head_shake`.
- **Line weight** one outline weight for every hero: 3 units at 300 x 400, round caps and
  joins, colour a dark warm brown (`#3a2a1e`), never pure black. Detail lines (embroidery,
  folds) 1.5 units.
- **Palette** flat fills with one shade tone each, taken from his sheets: skin `#e8b88a`
  (shade `#c98e63`), the shirt's white `#f7f4ee` with embroidery blue `#3f78c4`, jeans
  `#3a6aa8`, leather `#8a5a3a`, hair grey `#9a9a98`. Each hero's own colours are read from his
  sheet when that hero is drawn and listed in the hero's rig file; they are not invented.
- **Faces** follow the sheet's expressions: neutral, glad, surprised, angry; the mouth shapes
  of the lip levels are the same three as classic.

## Scenes

- **Picture** 9:16, 1080 x 1920 when flattened. His pictures are 16:9 (1376 x 768), so a
  scene is redrawn tall, not cropped: the action sits in the middle two thirds.
- **Made from his pictures** (T47): river, well, fence, tavern, garage, forge, fair are his own
  pictures carried on above and below to 9:16 (`tools/drawn_locations.py`), one layer
  `layer-1-back.svg`. The хата too since 2026-12-11 (his word: replace it); my hand-drawn four layers
  (sky, hut, trees and fence, road) are gone.
- **Layers** `art/drawn/scenes/<scene-id>/layer-<n>-<name>.svg`, far to near, for example
  `layer-1-sky`, `layer-2-hut`, `layer-3-trees-fence`, `layer-4-road`; each layer is its own
  SVG on the same 1080 x 1920 canvas, so assembly can move them for parallax. A flattened
  `still.png` sits next to them.
- **Scene ids** carry the time of day: `hata-<time>`, `river-<time>`, `well-<time>`,
  `fence-<time>` (хата, річка, колодязь-журавель, тин). The four have one picture each of the
  four **times of day**: `dawn` (світанок), `morning` (ранок), `golden-evening` (золотий
  вечір), `starry-night` (зоряна ніч). `tavern` (корчма), `garage` (гараж винахідників),
  `forge` (кузня) and `fair` (ярмарок) have one picture each and no time; a script that names a
  time for them fails `validate` by name.
- **Time of day** comes from the script (F24); the palette of a scene follows its picture
  (dawn pink and cool, morning clear blue, golden evening amber, starry night deep blue with
  warm window light).
- **Line and palette** as the heroes: the same outline colour, flat fills with a shade tone,
  so a hero stands in a scene without a seam.

## The switch

`characters/style.yaml`: `heroes` and `scenes`, each `classic` or `drawn`; read on every run by
`hivewood assets`, the own render, `validate` and `build`; no file means `classic` (ADR 008).
`hivewood build --style drawn` makes a pilot build in the drawn art over the file; with no
drawn art it fails by name. The daily release stays `classic` until all six heroes and all
eight locations are done and he says "так" (T49).
