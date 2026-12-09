# Preserved source atlases

The supplied cottage and environment atlases are preserved here as PNG source
files. Both are 1536 x 1024 RGBA images. Their backgrounds are transparent; a
small number of background pixels carry alpha 1, while object outlines and
softly shaded edges use stronger alpha values. Extracted crops preserve the
source alpha so crisp outlines and intentional edge shading remain intact.

Crop names, dimensions, coordinates, and output paths are listed in
`tools/extract_pixel_art_atlases.py`. That tool skips existing output files and
does not overwrite them.

Some crops are composites where separate source objects overlap or touch. They
are retained as reference art and are not automatically wired into gameplay.
