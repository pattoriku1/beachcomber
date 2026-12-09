# Beachcomber art assets

- `cottage/` contains the cottage interior and exterior art.
- `environment/` contains outdoor plants, terrain, water, structures, and props.
- `source_sheets/` preserves the two original atlas PNGs copied from the supplied
  files. Extracted assets are separate transparent PNG crops.

The atlas crop coordinates and non-overwriting extraction command are recorded
in `tools/extract_pixel_art_atlases.py`. In-game code scales sprites with the
cached Pygame loader and nearest-neighbor sampling. Existing procedural drawing
remains as the fallback while each asset is integrated and reviewed.
