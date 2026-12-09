"""Extract reviewed, non-overwriting sprite crops from the source atlases.

Run from the project root with ``python tools/extract_pixel_art_atlases.py``.
The crop rectangles are (x, y, width, height) in the original 1536 x 1024
source sheets. Source alpha is preserved exactly.
"""

from pathlib import Path

import pygame


ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "assets"
SOURCE_ATLASES = {
    "cottage": ASSET_ROOT / "source_sheets" / "cozy_cottage_pixel_art_asset_atlas.png",
    "environment": ASSET_ROOT / "source_sheets" / "beachcomber_environment_pixel_art_atlas.png",
}


# Keep these crops explicit: some atlas objects overlap by their rectangular
# bounds, so a generic grid slicer can accidentally include neighboring art.
EXTRACTIONS = (
    # Cottage furniture and room fixtures.
    ("cottage", "cottage/interior/furniture/bed_atlas.png", (15, 27, 237, 280)),
    ("cottage", "cottage/interior/furniture/bedside_table_lantern.png", (291, 69, 110, 195)),
    ("cottage", "cottage/interior/furniture/bookshelf_vine.png", (426, 7, 243, 246)),
    ("cottage", "cottage/interior/furniture/storage_chest.png", (676, 111, 201, 146)),
    ("cottage", "cottage/interior/furniture/kitchen_stove_sink.png", (910, 73, 302, 199)),
    ("cottage", "cottage/interior/furniture/table_lantern_mug.png", (15, 306, 270, 180)),
    ("cottage", "cottage/interior/furniture/stool.png", (318, 346, 106, 124)),
    ("cottage", "cottage/interior/furniture/console_plant_seascape.png", (457, 306, 276, 186)),
    ("cottage", "cottage/interior/furniture/palm_planter.png", (757, 293, 151, 199)),
    ("cottage", "cottage/interior/furniture/firewood_barrel.png", (926, 322, 111, 167)),
    ("cottage", "cottage/interior/furniture/open_crate.png", (1057, 349, 133, 132)),
    ("cottage", "cottage/interior/furniture/barrel.png", (1215, 319, 126, 170)),
    ("cottage", "cottage/interior/furniture/anchor_banner_stand.png", (1377, 247, 148, 241)),
    ("cottage", "cottage/interior/furniture/pantry_jar_shelf.png", (1334, 95, 186, 121)),
    ("cottage", "cottage/interior/furniture/hanging_pan.png", (1239, 65, 77, 132)),
    # Cottage rugs, pictures, plants, and small decorations.
    ("cottage", "cottage/interior/decorations/rug_seafoam.png", (15, 509, 290, 152)),
    ("cottage", "cottage/interior/decorations/rug_sand.png", (318, 510, 209, 150)),
    ("cottage", "cottage/interior/decorations/rug_striped.png", (542, 511, 177, 151)),
    ("cottage", "cottage/interior/decorations/rug_round_woven.png", (735, 529, 157, 121)),
    ("cottage", "cottage/interior/decorations/banner_anchor.png", (911, 510, 129, 147)),
    ("cottage", "cottage/interior/decorations/frame_seascape.png", (1064, 516, 137, 137)),
    ("cottage", "cottage/interior/decorations/frame_shell.png", (1232, 523, 118, 122)),
    ("cottage", "cottage/interior/decorations/ship_wheel.png", (1372, 507, 153, 153)),
    ("cottage", "cottage/interior/decorations/shelf_books_plant.png", (851, 676, 193, 143)),
    ("cottage", "cottage/interior/decorations/frame_starfish.png", (1066, 708, 117, 94)),
    ("cottage", "cottage/interior/decorations/fishing_net_wall.png", (1192, 679, 166, 150)),
    ("cottage", "cottage/interior/decorations/hook_rack.png", (1370, 705, 149, 72)),
    ("cottage", "cottage/interior/decorations/palm_large_pot.png", (11, 833, 149, 176)),
    ("cottage", "cottage/interior/decorations/plant_small_pot.png", (166, 863, 108, 142)),
    ("cottage", "cottage/interior/decorations/flower_box.png", (286, 877, 165, 127)),
    ("cottage", "cottage/interior/decorations/flower_vase.png", (463, 859, 91, 137)),
    ("cottage", "cottage/interior/decorations/vial_starfish.png", (572, 868, 70, 117)),
    ("cottage", "cottage/interior/decorations/vial_rolled_map.png", (676, 865, 72, 127)),
    ("cottage", "cottage/interior/decorations/ceramic_jar.png", (776, 867, 84, 123)),
    ("cottage", "cottage/interior/decorations/crate_small.png", (884, 872, 105, 121)),
    ("cottage", "cottage/interior/decorations/canvas_sack.png", (1007, 876, 100, 118)),
    ("cottage", "cottage/interior/decorations/books_stack.png", (1116, 883, 102, 111)),
    ("cottage", "cottage/interior/decorations/palm_small_pot.png", (1222, 857, 93, 137)),
    ("cottage", "cottage/interior/decorations/bucket_small.png", (1327, 865, 89, 120)),
    ("cottage", "cottage/interior/decorations/fishing_rod_wall.png", (1431, 787, 104, 208)),
    # Cottage windows and lighting.
    ("cottage", "cottage/interior/windows/window_ocean.png", (11, 672, 232, 163)),
    ("cottage", "cottage/interior/windows/window_paned.png", (260, 674, 219, 161)),
    ("cottage", "cottage/interior/lighting/lantern_large.png", (589, 686, 67, 133)),
    ("cottage", "cottage/interior/lighting/candlestick.png", (693, 690, 55, 133)),
    ("cottage", "cottage/interior/lighting/lantern_small.png", (774, 686, 59, 124)),
    # Outdoor trees, bushes, and ground plants.
    ("environment", "environment/trees/tree_oak.png", (0, 9, 269, 284)),
    ("environment", "environment/trees/tree_palm.png", (266, 12, 228, 280)),
    ("environment", "environment/trees/tree_flowering.png", (493, 22, 201, 270)),
    ("environment", "environment/trees/tree_coconut_palm.png", (697, 9, 214, 281)),
    ("environment", "environment/trees/tree_pine.png", (898, 13, 161, 277)),
    ("environment", "environment/plants/bush_round_green.png", (1050, 19, 123, 108)),
    ("environment", "environment/plants/bush_round_dark.png", (1183, 19, 129, 108)),
    ("environment", "environment/plants/bush_flowers_pink.png", (1316, 20, 123, 107)),
    ("environment", "environment/plants/bush_flowers_small.png", (1447, 60, 77, 67)),
    ("environment", "environment/plants/leafy_plant_tall.png", (1076, 137, 105, 95)),
    ("environment", "environment/plants/palm_shrub.png", (1195, 142, 105, 98)),
    ("environment", "environment/plants/spiky_grass.png", (1318, 144, 90, 89)),
    ("environment", "environment/plants/grass_tuft_tall.png", (1445, 142, 86, 98)),
    ("environment", "environment/plants/flowers_red.png", (0, 305, 131, 101)),
    ("environment", "environment/plants/flowers_mixed.png", (145, 304, 102, 101)),
    ("environment", "environment/plants/flowers_white.png", (263, 306, 96, 98)),
    ("environment", "environment/plants/flowers_orange.png", (375, 317, 91, 87)),
    ("environment", "environment/plants/flowers_purple.png", (482, 303, 83, 102)),
    ("environment", "environment/grass/grass_clump.png", (583, 321, 120, 62)),
    ("environment", "environment/grass/fern_clump.png", (713, 303, 135, 101)),
    # Outdoor rocks, logs, and ground tiles.
    ("environment", "environment/rocks/rock_cluster_small.png", (859, 310, 106, 105)),
    ("environment", "environment/rocks/rock_cluster_medium.png", (1017, 313, 134, 98)),
    ("environment", "environment/rocks/rock_moss_boulder.png", (1168, 306, 157, 110)),
    ("environment", "environment/rocks/rock_beach_pile.png", (146, 790, 131, 89)),
    ("environment", "environment/beach/driftwood_log.png", (1339, 332, 186, 78)),
    ("environment", "environment/beach/stump.png", (1281, 420, 103, 83)),
    ("environment", "environment/terrain/grass_tile.png", (0, 411, 142, 144)),
    ("environment", "environment/terrain/grass_mottled_tile.png", (142, 411, 142, 144)),
    ("environment", "environment/terrain/sand_tile.png", (284, 411, 142, 144)),
    ("environment", "environment/terrain/sand_stones_tile.png", (426, 411, 142, 144)),
    ("environment", "environment/terrain/grass_sand_edge_tile.png", (568, 411, 142, 144)),
    ("environment", "environment/terrain/coast_edge_tile.png", (710, 411, 142, 144)),
    ("environment", "environment/water/open_water_tile.png", (852, 411, 142, 144)),
    ("environment", "environment/water/surf_tile.png", (994, 411, 142, 144)),
    # Outdoor structures and beach props.
    ("environment", "environment/structures/fence_panel.png", (0, 579, 215, 84)),
    ("environment", "environment/structures/fence_panel_low.png", (0, 674, 215, 81)),
    ("environment", "environment/structures/fence_panel_duplicate.png", (7, 581, 207, 79)),
    ("environment", "environment/structures/signpost.png", (233, 569, 92, 147)),
    ("environment", "environment/structures/short_gate.png", (342, 575, 92, 94)),
    ("environment", "environment/structures/bridge_arch.png", (479, 581, 200, 131)),
    ("environment", "environment/structures/bridge_straight.png", (688, 571, 227, 161)),
    ("environment", "environment/structures/rope_fence.png", (1362, 614, 162, 120)),
    ("environment", "environment/structures/lantern_post.png", (1175, 579, 104, 170)),
    ("environment", "environment/decorations/campfire.png", (6, 767, 136, 130)),
    ("environment", "environment/decorations/treasure_chest.png", (289, 785, 139, 104)),
    ("environment", "environment/decorations/produce_cart.png", (435, 758, 157, 145)),
    ("environment", "environment/structures/market_stall.png", (602, 751, 151, 156)),
    ("environment", "environment/beach/hammock.png", (767, 752, 243, 145)),
    ("environment", "environment/beach/beach_chair.png", (1134, 825, 102, 91)),
    ("environment", "environment/beach/clay_pot.png", (1253, 803, 73, 102)),
    ("environment", "environment/beach/bucket.png", (1336, 809, 72, 88)),
    ("environment", "environment/beach/fishing_net.png", (1426, 758, 101, 138)),
    ("environment", "environment/beach/shell_pink.png", (5, 928, 88, 68)),
    ("environment", "environment/beach/shell_spiral.png", (105, 941, 73, 57)),
    ("environment", "environment/beach/shell_purple.png", (188, 932, 64, 67)),
    ("environment", "environment/beach/shells_purple_and_spiral_atlas_group.png", (188, 932, 113, 67)),
    ("environment", "environment/beach/shell_spiral_small.png", (261, 956, 40, 39)),
    ("environment", "environment/beach/starfish.png", (306, 932, 72, 70)),
    ("environment", "environment/beach/coral_red_alt.png", (394, 932, 92, 77)),
    ("environment", "environment/beach/coral_red_branch_alt.png", (394, 931, 92, 79)),
    ("environment", "environment/beach/coral_red.png", (499, 930, 66, 80)),
    ("environment", "environment/beach/coral_blue.png", (571, 918, 112, 93)),
    ("environment", "environment/beach/seaweed_blue.png", (688, 952, 54, 58)),
    ("environment", "environment/beach/seaweed_green.png", (751, 906, 93, 108)),
    ("environment", "environment/beach/seaweed_green_tall.png", (843, 906, 93, 108)),
    ("environment", "environment/beach/reef_rock_coral_cluster.png", (949, 936, 114, 78)),
    ("environment", "environment/beach/reef_pink_coral_group.png", (1072, 936, 175, 78)),
    ("environment", "environment/beach/coral_pink.png", (1072, 936, 91, 74)),
    ("environment", "environment/beach/seaweed_pink.png", (1176, 944, 70, 69)),
    ("environment", "environment/beach/shell_pink_small.png", (1258, 942, 55, 65)),
    ("environment", "environment/beach/anchor_prop.png", (1434, 910, 91, 100)),
)


def extract_all():
    pending = [
        extraction
        for extraction in EXTRACTIONS
        if not (ASSET_ROOT / extraction[1]).exists()
    ]

    sources = {}
    for key, path in SOURCE_ATLASES.items():
        if not path.is_file():
            raise FileNotFoundError(f"Source atlas is missing: {path}")
        sources[key] = pygame.image.load(str(path))

    for key, relative_path, crop_box in pending:
        source = sources[key]
        rectangle = pygame.Rect(crop_box)
        if not source.get_rect().contains(rectangle):
            raise ValueError(f"Crop rectangle is outside {SOURCE_ATLASES[key]}: {crop_box}")
        output_path = ASSET_ROOT / relative_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        crop = source.subsurface(rectangle).copy()
        pygame.image.save(crop, str(output_path))

    print(
        f"Extracted {len(pending)} PNG crops; "
        f"left {len(EXTRACTIONS) - len(pending)} existing files untouched."
    )


if __name__ == "__main__":
    extract_all()
