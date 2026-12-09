# Cottage interior assets

Interior artwork is stored as PNG files under this directory. Draw pixel art at
its intended 1x size with transparent RGBA backgrounds for individual sprites.
The loader uses nearest-neighbor scaling when a display size is requested.

- `background/` — room wall and floor artwork that sits behind gameplay objects.
- `furniture/` — individually drawn furniture sprites; keep gameplay shadows
  separate unless an asset brief explicitly calls for a painted shadow.
- `decorations/` — rugs, framed art, plants, and small cottage props.
- `windows/`, `doors/`, and `lighting/` — separate fixtures and lighting art.
- `props/` — small decorations and interactive object artwork.
- `animations/` — optional frame sequences for animated interior objects.

Furniture must remain separate from the room background so the existing player
depth sorting, collisions, and interactions continue to work.
