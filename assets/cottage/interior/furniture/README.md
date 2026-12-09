# Furniture sprite notes

## Bed proof of concept

- File: `bed.png`
- Canvas: 176 x 136 pixels, transparent RGBA, drawn at native 1x resolution.
- Screen placement: top-left `(235, 207)` at the current 1280 x 720 window size.
- Keep the current dynamic contact shadow outside the PNG.
- The image should include the visible headboard, mattress, bedding, frame, and
  feet within the canvas. Leave transparent pixels around the bed silhouette.

`bed.png` is the first integrated furniture sprite. The existing procedural
drawing remains as a fallback if the image cannot be loaded.

`bed_atlas.png` is the separately extracted, portrait version from the new
source sheet. It is kept for reference and does not replace the in-game bed.
