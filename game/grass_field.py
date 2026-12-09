"""A textured, explorable grassland beyond the riverbank."""

import math
import random
from dataclasses import dataclass

import pygame

from game import settings
from game.asset_loader import load_feathered_tile, load_png


@dataclass(frozen=True)
class FieldObject:
    kind: str
    rect: pygame.Rect
    solid_rect: pygame.Rect


class GrassField:
    """Procedurally place grass, winding paths, and field decorations."""

    OBJECT_SIZES = {
        "field_tree": (70, 88, (22, 56, 26, 29)),
        "bush": (50, 36, (5, 20, 40, 14)),
        "field_rock": (36, 24, (4, 8, 28, 16)),
        "flower": (18, 19, (0, 0, 0, 0)),
    }
    ATLAS_SPRITES = {
        "field_tree": (
            "environment/trees/tree_oak.png",
            "environment/trees/tree_flowering.png",
            "environment/trees/tree_pine.png",
        ),
        "bush": (
            "environment/plants/bush_round_green.png",
            "environment/plants/bush_round_dark.png",
            "environment/plants/bush_flowers_pink.png",
            "environment/plants/bush_flowers_small.png",
        ),
        "field_rock": (
            "environment/rocks/rock_cluster_small.png",
            "environment/rocks/rock_cluster_medium.png",
            "environment/rocks/rock_moss_boulder.png",
        ),
        "flower": (
            "environment/plants/flowers_red.png",
            "environment/plants/flowers_mixed.png",
            "environment/plants/flowers_white.png",
            "environment/plants/flowers_orange.png",
            "environment/plants/flowers_purple.png",
        ),
    }
    GRASS_ACCENT_SPRITES = (
        ("environment/grass/grass_clump.png", (20, 10)),
        ("environment/grass/fern_clump.png", (18, 13)),
    )
    TERRAIN_TILE_SIZE = (142, 144)
    TERRAIN_TILE_STRIDE = (124, 126)
    TERRAIN_TILE_PATHS = (
        "environment/terrain/grass_tile.png",
        "environment/terrain/grass_mottled_tile.png",
    )
    TERRAIN_TILE_OPACITIES = (150, 90)

    def __init__(self, world_bounds, river, shoreline, reserved_areas=()):
        self.bounds = world_bounds.copy()
        self.river = river
        self.shoreline = shoreline
        self.reserved_areas = tuple(reserved_areas)
        self.objects = self._create_objects()
        self.texture_marks = self._create_texture_marks()
        self.transition_details = self._create_transition_details()
        self._terrain_tiles = self._load_terrain_tiles()

    def _load_terrain_tiles(self):
        width, height = self.TERRAIN_TILE_SIZE
        screen_size = (
            max(1, round(width * settings.CAMERA_ZOOM_MAX)),
            max(1, round(height * settings.CAMERA_ZOOM_MAX)),
        )
        variants = []
        for path, opacity in zip(
            self.TERRAIN_TILE_PATHS,
            self.TERRAIN_TILE_OPACITIES,
        ):
            sprite = load_feathered_tile(
                path,
                screen_size,
                opacity=opacity,
                feather=12,
                inset=8,
            )
            if sprite is None:
                continue
            variants.extend(
                pygame.transform.flip(sprite, flip_x, flip_y)
                for flip_x, flip_y in (
                    (False, False),
                    (True, False),
                    (False, True),
                    (True, True),
                )
            )
        return tuple(variants)

    def top_y(self, x):
        """Return the irregular grass edge where it meets the riverbank."""
        return (
            self.river.center_y(x)
            + self.river.HALF_WIDTH
            + self.river.BANK_WIDTH
        )

    def path_y(self, x):
        """A long, gently winding trail with a second branch to the south."""
        main_path = settings.GRASS_FIELD_START_Y + 160 + math.sin(x * 0.0026 + 0.8) * 72
        return main_path

    def _create_texture_marks(self):
        randomizer = random.Random(203)
        marks = []
        colors = ((102, 158, 92), (114, 168, 97), (88, 147, 84), (127, 174, 103))
        for _ in range(520):
            for _ in range(30):
                x = randomizer.randrange(self.bounds.width)
                y = randomizer.randrange(
                    round(self.top_y(x) + 35),
                    self.bounds.bottom,
                )
                if y > self.shoreline.coastline_y(x) + settings.OCEAN_WAVE_RUNUP:
                    marks.append(
                        (
                            x,
                            y,
                            randomizer.randint(4, 15),
                            randomizer.randint(2, 7),
                            randomizer.choice(colors),
                        )
                    )
                    break
        return tuple(marks)

    def _create_transition_details(self):
        """Seed irregular pebbles and grass clumps along the riverbank edge."""
        randomizer = random.Random(841)
        details = []
        for _ in range(210):
            x = randomizer.randrange(self.bounds.width)
            details.append(
                (
                    x,
                    randomizer.randint(-9, 14),
                    randomizer.choice(("pebble", "tuft", "pebble", "stone")),
                    randomizer.randint(2, 6),
                    randomizer.choice(
                        ((190, 172, 133), (205, 187, 148), (153, 141, 116))
                    ),
                )
            )
        return tuple(sorted(details))

    def _create_objects(self):
        randomizer = random.Random(208)
        objects = []
        for kind, count in (
            ("field_tree", 21),
            ("bush", 38),
            ("field_rock", 30),
            ("flower", 110),
        ):
            width, height, solid_offsets = self.OBJECT_SIZES[kind]
            for _ in range(count):
                for _ in range(120):
                    x = randomizer.randint(34, self.bounds.width - width - 34)
                    y = randomizer.randint(
                        round(self.top_y(x) + 38),
                        self.bounds.bottom - height - 24,
                    )
                    rect = pygame.Rect(x, y, width, height)
                    if any(rect.colliderect(area) for area in self.reserved_areas):
                        continue
                    if (
                        rect.top
                        <= self.shoreline.coastline_y(rect.centerx)
                        + settings.OCEAN_WAVE_RUNUP
                    ):
                        continue
                    solid_rect = pygame.Rect(
                        x + solid_offsets[0],
                        y + solid_offsets[1],
                        solid_offsets[2],
                        solid_offsets[3],
                    )
                    if kind == "flower":
                        solid_rect.size = (0, 0)
                    if abs(rect.centery - self.path_y(rect.centerx)) < 56:
                        continue
                    if self.river.blocks_world_object(rect):
                        continue
                    if any(
                        solid_rect.inflate(10, 10).colliderect(item.solid_rect)
                        for item in objects
                        if item.solid_rect.width > 0 and item.solid_rect.height > 0
                    ):
                        continue
                    objects.append(FieldObject(kind, rect, solid_rect))
                    break
        return tuple(sorted(objects, key=lambda item: item.solid_rect.bottom))

    def draw_ground(self, screen, camera, elapsed=0.0):
        """Draw varied grass colors and a curved, walkable dirt trail."""
        viewport = screen.get_rect()
        first_x = max(0, math.floor(camera.offset.x / 48) * 48 - 48)
        last_x = min(
            self.bounds.right,
            math.ceil(camera.offset.x + camera.visible_world_width) + 48,
        )
        for x in range(first_x, last_x, 48):
            next_x = min(x + 48, self.bounds.right)
            top_a = self.top_y(x)
            top_b = self.top_y(next_x)
            polygon = (
                (x, top_a),
                (next_x, top_b),
                (next_x, self.bounds.bottom),
                (x, self.bounds.bottom),
            )
            points = self._screen_points(camera, polygon)
            pygame.draw.polygon(screen, (104, 158, 91), points)

        if self._terrain_tiles:
            tile_width, tile_height = self.TERRAIN_TILE_SIZE
            stride_x, stride_y = self.TERRAIN_TILE_STRIDE
            first_tile_x = max(
                self.bounds.left,
                math.floor(first_x / stride_x) * stride_x,
            )
            last_tile_x = min(
                self.bounds.right,
                math.ceil(last_x / stride_x) * stride_x,
            )
            first_tile_y = max(
                self.bounds.top,
                math.floor(camera.offset.y / stride_y) * stride_y
                - tile_height,
            )
            last_tile_y = min(
                self.bounds.bottom,
                math.ceil(camera.offset.y + camera.visible_world_height)
                + tile_height,
            )
            for tile_x in range(first_tile_x, last_tile_x, stride_x):
                terrain_edge = self.top_y(tile_x + tile_width / 2)
                for tile_y in range(first_tile_y, last_tile_y, stride_y):
                    if tile_y + tile_height < terrain_edge:
                        continue
                    tile_rect = camera.apply(
                        pygame.Rect(tile_x, tile_y, tile_width, tile_height)
                    )
                    if not tile_rect.colliderect(viewport):
                        continue
                    seed = tile_x * 73856093 ^ tile_y * 19349663
                    variation = seed & 3
                    if len(self._terrain_tiles) >= 8 and seed % 7 == 0:
                        variation += 4
                    source_width = min(
                        self._terrain_tiles[variation].get_width(),
                        round((self.bounds.right - tile_x) * camera.zoom),
                    )
                    source_height = min(
                        self._terrain_tiles[variation].get_height(),
                        round((self.bounds.bottom - tile_y) * camera.zoom),
                    )
                    screen.blit(
                        self._terrain_tiles[variation],
                        tile_rect.topleft,
                        pygame.Rect(0, 0, source_width, source_height),
                    )

        for mark_index, (x, y, width, height, color) in enumerate(self.texture_marks):
            mark = camera.apply(pygame.Rect(x, y, width, height))
            if mark.colliderect(viewport):
                pygame.draw.rect(screen, color, mark)
                if mark.width > 4 and mark.height > 2:
                    glint = pygame.Rect(
                        mark.x + 1,
                        mark.y,
                        max(1, mark.width // 3),
                        1,
                    )
                    pygame.draw.line(screen, (144, 184, 112), glint.topleft, glint.topright)
                if mark_index % 4 == 0:
                    scale = camera.zoom
                    sway = round(
                        math.sin(elapsed * 1.35 + x * 0.019 + y * 0.011)
                        * max(0.6, scale)
                    )
                    root = (mark.centerx, mark.bottom + 1)
                    for blade_index, (dx, height) in enumerate(
                        ((-2, 4), (0, 6), (2, 3))
                    ):
                        tip = (
                            root[0] + round(dx * scale) + sway,
                            root[1] - round(height * scale),
                        )
                        pygame.draw.line(
                            screen,
                            (84, 139, 77) if blade_index != 1 else (96, 151, 82),
                            root,
                            tip,
                            max(1, round(scale)),
                        )
                if mark_index % 61 == 0:
                    asset_path, base_size = self.GRASS_ACCENT_SPRITES[
                        (mark_index // 61) % len(self.GRASS_ACCENT_SPRITES)
                    ]
                    accent_size = tuple(
                        max(1, round(dimension * camera.zoom))
                        for dimension in base_size
                    )
                    accent = load_png(asset_path, accent_size)
                    if accent is not None:
                        accent_rect = accent.get_rect(
                            midbottom=(mark.centerx, mark.bottom + 2)
                        )
                        if accent_rect.colliderect(viewport):
                            screen.blit(accent, accent_rect)

        path_points = []
        for x in range(first_x, last_x + 65, 64):
            x = min(x, self.bounds.right)
            path_points.append((x, self.path_y(x)))
        if len(path_points) > 1:
            scaled = self._screen_points(camera, path_points)
            pygame.draw.lines(
                screen,
                (185, 157, 111),
                False,
                scaled,
                max(1, round(58 * camera.zoom)),
            )
            pygame.draw.lines(
                screen,
                (205, 178, 131),
                False,
                scaled,
                max(1, round(44 * camera.zoom)),
            )
            pygame.draw.lines(
                screen,
                (171, 144, 102),
                False,
                scaled,
                max(1, round(2 * camera.zoom)),
            )

        branch_points = (
            (self.bounds.centerx - 110, self.path_y(self.bounds.centerx - 110) + 10),
            (self.bounds.centerx - 50, self.path_y(self.bounds.centerx) + 85),
            (self.bounds.centerx + 25, self.bounds.bottom - 180),
        )
        pygame.draw.lines(
            screen,
            (185, 157, 111),
            False,
            self._screen_points(camera, branch_points),
            max(1, round(43 * camera.zoom)),
        )

        self._draw_transition(screen, camera, first_x, last_x, elapsed)

    def _draw_transition(self, screen, camera, first_x, last_x, elapsed):
        for x, y_offset, kind, size, color in self.transition_details:
            if x < first_x - 16 or x > last_x + 16:
                continue
            y = round(self.top_y(x) + y_offset)
            if kind == "tuft":
                sway = round(math.sin(elapsed * 1.1 + x * 0.024) * camera.zoom)
                root = camera.apply(pygame.Rect(x, y + 8, 1, 1)).topleft
                for blade_index, dx in enumerate((-4, 0, 4)):
                    pygame.draw.line(
                        screen,
                        (76, 127 + blade_index * 6, 70),
                        root,
                        camera.apply(
                            pygame.Rect(x + dx + sway, y - 2 - blade_index, 1, 1)
                        ).topleft,
                        max(1, round(camera.zoom)),
                    )
            else:
                stone = camera.apply(
                    pygame.Rect(x, y, size, max(2, size // 2))
                )
                if stone.colliderect(screen.get_rect()):
                    pygame.draw.rect(screen, color, stone)
                    if stone.width > 2:
                        pygame.draw.line(
                            screen,
                            (220, 202, 161),
                            stone.topleft,
                            (stone.x + max(1, stone.width // 2), stone.y),
                            1,
                        )

    def draw_object(self, screen, item, rect, elapsed):
        """Render one field decoration in the shared world depth layer."""
        if self._draw_atlas_object(screen, item, rect, elapsed):
            return

        if item.kind == "field_tree":
            scale = rect.width / item.rect.width
            seed = item.rect.x * 31 + item.rect.y * 17
            sway = round(math.sin(elapsed * 0.9 + seed * 0.01) * 1.4 * scale)
            trunk_points = (
                (rect.centerx - round(6 * scale), rect.y + round(42 * scale)),
                (rect.centerx + round(6 * scale), rect.y + round(42 * scale)),
                (rect.centerx + round(8 * scale), rect.bottom - round(3 * scale)),
                (rect.centerx - round(9 * scale), rect.bottom - round(3 * scale)),
            )
            pygame.draw.polygon(screen, (112, 78, 51), trunk_points)
            pygame.draw.line(
                screen,
                (157, 111, 69),
                (rect.centerx - round(2 * scale), rect.y + round(47 * scale)),
                (rect.centerx - round(3 * scale), rect.bottom - round(7 * scale)),
                max(1, round(scale)),
            )
            canopy_x = rect.centerx + sway
            canopy_y = rect.y + round(31 * scale)
            variants = (
                ((-31, -2), (-24, -20), (-10, -25), (0, -18), (11, -28), (27, -18), (32, -4), (24, 11), (6, 17), (-15, 14), (-29, 8)),
                ((-29, 2), (-25, -16), (-12, -23), (3, -18), (15, -25), (29, -12), (31, 4), (17, 16), (-3, 13), (-18, 17), (-30, 9)),
                ((-32, -4), (-22, -22), (-5, -27), (10, -19), (25, -22), (33, -6), (27, 11), (9, 16), (-10, 13), (-26, 10)),
            )
            silhouette = variants[abs(seed) % len(variants)]
            pygame.draw.polygon(
                screen,
                (49, 106, 65),
                tuple(
                    (canopy_x + round(px * scale), canopy_y + round(py * scale))
                    for px, py in silhouette
                ),
            )
            clusters = (
                (-18, -7, (66, 128, 71)),
                (-4, -14, (82, 145, 76)),
                (14, -9, (58, 119, 67)),
                (21, 2, (73, 134, 72)),
                (-14, 5, (77, 139, 75)),
                (2, 2, (91, 151, 81)),
            )
            for cluster_index, (dx, dy, color) in enumerate(clusters):
                cluster_sway = round(sway * (0.35 + cluster_index * 0.08))
                patch = pygame.Rect(
                    canopy_x + cluster_sway + round(dx * scale),
                    canopy_y + round(dy * scale),
                    max(2, round((9 + (seed + cluster_index) % 4) * scale)),
                    max(2, round((6 + (seed + cluster_index * 3) % 3) * scale)),
                )
                pygame.draw.rect(screen, color, patch)
            pygame.draw.rect(
                screen,
                (150, 173, 91),
                (canopy_x - round(7 * scale), canopy_y - round(16 * scale), max(2, round(4 * scale)), max(2, round(3 * scale))),
            )
        elif item.kind == "bush":
            scale = rect.width / item.rect.width
            seed = item.rect.x * 19 + item.rect.y * 23
            pygame.draw.polygon(
                screen,
                (48, 100, 61),
                (
                    (rect.x + round(2 * scale), rect.bottom - round(3 * scale)),
                    (rect.x + round(5 * scale), rect.y + round(13 * scale)),
                    (rect.x + round(15 * scale), rect.y + round(6 * scale)),
                    (rect.x + round(25 * scale), rect.y + round(10 * scale)),
                    (rect.x + round(37 * scale), rect.y + round(7 * scale)),
                    (rect.right - round(2 * scale), rect.y + round(18 * scale)),
                    (rect.right - round(6 * scale), rect.bottom - round(3 * scale)),
                ),
            )
            for index, (offset_x, offset_y, color) in enumerate(
                (
                    (7, 16, (70, 127, 69)),
                    (17, 9, (88, 145, 75)),
                    (28, 14, (61, 115, 66)),
                    (38, 18, (78, 135, 72)),
                )
            ):
                patch = pygame.Rect(
                    rect.x + round(offset_x * scale),
                    rect.y + round(offset_y * scale),
                    max(2, round((7 + (seed + index) % 3) * scale)),
                    max(2, round(5 * scale)),
                )
                pygame.draw.rect(screen, color, patch)
            if seed % 4 == 0:
                pygame.draw.rect(
                    screen,
                    (216, 137, 126),
                    (rect.centerx, rect.centery, max(2, round(3 * scale)), max(2, round(2 * scale))),
                )
        elif item.kind == "field_rock":
            seed = item.rect.x * 13 + item.rect.y * 7
            silhouette = (
                (rect.x + round(rect.width * 0.05), rect.bottom - 2),
                (rect.x + round(rect.width * 0.12), rect.y + round(rect.height * 0.46)),
                (rect.x + round(rect.width * 0.35), rect.y + round(rect.height * 0.12)),
                (rect.x + round(rect.width * 0.62), rect.y + round(rect.height * 0.05)),
                (rect.x + round(rect.width * 0.9), rect.y + round(rect.height * 0.38)),
                (rect.right - 1, rect.bottom - 2),
            )
            pygame.draw.polygon(screen, (102, 113, 104), silhouette)
            pygame.draw.polygon(
                screen,
                (151, 157, 137),
                (
                    silhouette[1],
                    silhouette[2],
                    silhouette[3],
                    (rect.x + round(rect.width * 0.55), rect.y + round(rect.height * 0.48)),
                    (rect.x + round(rect.width * 0.24), rect.y + round(rect.height * 0.62)),
                ),
            )
            chip_x = rect.x + round((0.35 + (seed % 25) / 100) * rect.width)
            pygame.draw.rect(screen, (184, 182, 155), (chip_x, rect.y + 4, max(2, rect.width // 7), max(1, rect.height // 7)))
        else:
            scale = rect.width / item.rect.width
            seed = item.rect.x * 11 + item.rect.y * 29
            sway = round(math.sin(elapsed * 1.8 + seed * 0.02) * scale)
            flower_color = (
                (247, 220, 122),
                (240, 151, 165),
                (242, 235, 213),
                (187, 165, 226),
            )[abs(seed) % 4]
            center = rect.center
            pygame.draw.line(
                screen,
                (77, 132, 72),
                (center[0], rect.bottom),
                (center[0] + sway, center[1]),
                max(1, round(scale)),
            )
            pygame.draw.line(
                screen,
                (91, 143, 79),
                (center[0] + sway, center[1] + round(4 * scale)),
                (center[0] + sway - round(4 * scale), center[1] + round(2 * scale)),
                max(1, round(scale)),
            )
            for dx, dy, petal_color in (
                (-2, 0, flower_color),
                (2, 0, flower_color),
                (0, -2, flower_color),
                (0, 2, flower_color),
            ):
                pygame.draw.rect(
                    screen,
                    petal_color,
                    (
                        center[0] + sway + round(dx * scale),
                        center[1] + round(dy * scale),
                        max(2, round(2 * scale)),
                        max(2, round(2 * scale)),
                    ),
                )
            pygame.draw.rect(
                screen,
                (231, 185, 80),
                (center[0] + sway, center[1], max(2, round(2 * scale)), max(2, round(2 * scale))),
            )

    @staticmethod
    def _draw_atlas_object(screen, item, rect, elapsed=0.0):
        paths = GrassField.ATLAS_SPRITES.get(item.kind)
        if paths is None:
            return False

        seed = abs(item.rect.x * 31 + item.rect.y * 17)
        path = paths[seed % len(paths)]
        sprite = load_png(path, rect.size)
        if sprite is None:
            return False
        sway = 0
        if item.kind in ("field_tree", "bush", "flower"):
            amplitude = 1.3 if item.kind == "field_tree" else 0.75
            phase = item.rect.x * 0.013 + item.rect.y * 0.009
            sway = round(math.sin(elapsed * 0.85 + phase) * amplitude)
        screen.blit(sprite, (rect.x + sway, rect.y))
        return True

    @staticmethod
    def _screen_points(camera, points):
        return tuple(
            (
                round((x - camera.offset.x) * camera.zoom),
                round((y - camera.offset.y) * camera.zoom),
            )
            for x, y in points
        )
