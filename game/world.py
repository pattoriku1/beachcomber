"""Generated beach scenery, ground drawing, and solid world objects."""

import math
import random
from dataclasses import dataclass

import pygame

from game import settings
from game.asset_loader import load_feathered_tile, load_png
from game.grass_field import GrassField
from game.house import PlayerHouse
from game.locations import (
    HIDDEN_LOCATIONS,
    HIDDEN_LOCATIONS_BY_ID,
    STARTING_STORY_ARTIFACTS,
)
from game.narrative import HISTORICAL_RECORDS, HISTORICAL_RECORDS_BY_ID
from game.river import Riverbank
from game.shoreline import OceanShoreline
from game.ui import get_game_font, get_scratch_surface


COMPASS_POINT_OF_INTEREST_RANGE = 520


@dataclass(frozen=True)
class WorldObject:
    kind: str
    rect: pygame.Rect
    solid_rect: pygame.Rect
    location_id: str = None
    record_id: str = None


@dataclass(frozen=True)
class MarketLocation:
    key: str
    name: str
    sign: str
    rect: pygame.Rect
    solid_rect: pygame.Rect
    counter_rect: pygame.Rect

    @property
    def interaction_rect(self):
        padding = settings.SHOP_INTERACTION_DISTANCE
        return self.counter_rect.inflate(padding * 2, padding * 2)


class BeachWorld:
    """A larger beach with reusable, asset-free environmental objects."""

    TIDE_PERIOD_HOURS = 12.42
    TIDE_POOL_LAYOUT = ((360, 166, 90), (1420, 194, 100), (1680, 144, 76))

    MARKET_STALLS = {
        "exchange": ((69, 134, 186), (105, 166, 212)),
        "supply": ((79, 152, 102), (226, 190, 110)),
        "upgrade": ((212, 145, 76), (243, 198, 119)),
    }

    OBJECT_SIZES = {
        "palm": (70, 94, (28, 62, 14, 30)),
        "rock": (38, 28, (4, 8, 30, 18)),
        "umbrella": (60, 54, (24, 36, 12, 14)),
        "chair": (46, 42, (6, 18, 34, 20)),
        "driftwood": (62, 24, (5, 7, 52, 12)),
        "hut": (112, 90, (14, 35, 84, 48)),
        "plant": (42, 40, (14, 27, 14, 10)),
        "fence": (114, 36, (3, 3, 108, 30)),
        "sign": (52, 56, (21, 35, 10, 12)),
        "flowerbed": (54, 28, (0, 0, 0, 0)),
    }
    ATLAS_SPRITES = {
        "palm": (
            "environment/trees/tree_palm.png",
        ),
        "rock": (
            "environment/rocks/rock_cluster_small.png",
            "environment/rocks/rock_cluster_medium.png",
            "environment/rocks/rock_moss_boulder.png",
        ),
        "chair": ("environment/beach/beach_chair.png",),
        "driftwood": ("environment/beach/driftwood_log.png",),
        "plant": (
            "environment/plants/leafy_plant_tall.png",
            "environment/grass/fern_clump.png",
        ),
        "fence": (
            "environment/structures/fence_panel.png",
            "environment/structures/fence_panel_low.png",
        ),
        "sign": ("environment/structures/signpost.png",),
    }
    TERRAIN_TILE_SIZE = (142, 144)
    TERRAIN_TILE_STRIDE = (124, 126)
    SAND_TERRAIN_TILE_PATHS = (
        "environment/terrain/sand_tile.png",
        "environment/terrain/sand_stones_tile.png",
    )
    SAND_TERRAIN_TILE_OPACITIES = (22, 30)
    SPATIAL_CELL_SIZE = 256
    DYNAMIC_FALLBACK_KINDS = frozenset(
        ("palm", "plant", "field_tree", "bush", "flower", "sealed_door")
    )

    def __init__(self, starting_player_rect):
        self.bounds = pygame.Rect(
            0,
            0,
            settings.WORLD_WIDTH,
            settings.WORLD_HEIGHT,
        )
        self.market_locations = self._create_market_locations()
        first_market = self.market_locations[0].rect
        last_market = self.market_locations[-1].rect
        self.marketplace_safe_area = pygame.Rect(
            first_market.left - 80,
            first_market.top - 70,
            last_market.right - first_market.left + 160,
            first_market.height + 160,
        )
        self.marketplace_phase = "day"
        self._market_signs = {
            location.key: location.sign
            for location in self.market_locations
        }
        self.sign_font = get_game_font(18)
        self._lantern_glow = self._create_lantern_glow()
        self.shoreline = OceanShoreline(self.bounds)
        self.tide_level = 0.5
        self.tide_phase = "falling"
        self.river = Riverbank(self.bounds)
        self._sand_terrain_tiles = self._load_terrain_tiles(
            self.SAND_TERRAIN_TILE_PATHS
        )
        pier_sprite = load_png(
            "environment/structures/bridge_straight.png",
            (168, 119),
        )
        self._pier_sprite = pier_sprite
        self._pier_render_sprite = (
            pygame.transform.scale(
                self._pier_sprite,
                (
                    max(1, round(168 * settings.CAMERA_ZOOM_MAX)),
                    max(1, round(119 * settings.CAMERA_ZOOM_MAX)),
                ),
            )
            if self._pier_sprite is not None
            else None
        )
        self._rowboat_sprite = load_png(
            "environment/structures/rowboat.png",
            (78, 39),
        )
        self._rowboat_render_cache = {}
        self.player_house = PlayerHouse()
        self.hidden_locations = HIDDEN_LOCATIONS_BY_ID
        location_areas = tuple(
            pygame.Rect(*location.bounds)
            for location in HIDDEN_LOCATIONS
        )
        self.grass_field = GrassField(
            self.bounds,
            self.river,
            self.shoreline,
            reserved_areas=(
                location_areas
                + (self.player_house.EXTERIOR_RECT.inflate(90, 90),)
            ),
        )
        self._unlocked_location_ids = frozenset()
        self._sealed_door_opened = False
        self.objects = self._create_objects(starting_player_rect)
        self.objects.extend(self.grass_field.objects)
        self._procedural_sprite_cache = {}
        self._visible_drawables_key = None
        self._visible_drawables_cache = ()
        self._static_drawable_entries = self._make_static_drawables()
        self._render_grid = self._build_spatial_grid(
            tuple(
                (entry[2].rect, index)
                for index, entry in enumerate(self._static_drawable_entries)
            )
        )
        self._environment_solid_rects = tuple(
            item.solid_rect
            for item in self.objects
            if getattr(item, "location_id", None) is None
            and item.solid_rect.width > 0
            and item.solid_rect.height > 0
        )
        self._rebuild_collision()
        randomizer = random.Random(29)

        def random_beach_point(inset=30):
            x = randomizer.randrange(30, settings.WORLD_WIDTH - 30)
            min_y = max(
                settings.BEACH_OBJECT_MIN_Y,
                round(self.shoreline.coastline_y(x))
                + settings.OCEAN_WAVE_RUNUP
                + inset,
            )
            y = randomizer.randrange(min_y, settings.BEACH_ZONE_BOTTOM)
            return x, y

        self.sand_marks = []
        for _ in range(420):
            x, y = random_beach_point()
            self.sand_marks.append(
                (x, y, randomizer.choice((2, 3, 4)))
            )
        self.sand_details = []
        for _ in range(150):
            x, y = random_beach_point()
            self.sand_details.append(
                (
                    randomizer.choice(("shell", "stone", "starfish", "driftwood", "pebble")),
                    x,
                    y,
                    randomizer.choice((3, 4, 5)),
                )
            )
        self.footprints = []
        for _ in range(13):
            x, y = random_beach_point(80)
            direction = randomizer.choice((-1, 1))
            self.footprints.extend(
                (
                    (x, y, direction),
                    (x + 12, y + 8, -direction),
                    (x + 24, y + 16, direction),
                    (x + 36, y + 24, -direction),
                )
            )

    @classmethod
    def _load_terrain_tiles(cls, paths):
        width, height = cls.TERRAIN_TILE_SIZE
        target_size = (
            max(1, round(width * settings.CAMERA_ZOOM_MAX)),
            max(1, round(height * settings.CAMERA_ZOOM_MAX)),
        )
        variants = []
        opacities = (
            cls.SAND_TERRAIN_TILE_OPACITIES
            if paths == cls.SAND_TERRAIN_TILE_PATHS
            else (170,) * len(paths)
        )
        for path, opacity in zip(paths, opacities):
            sprite = load_feathered_tile(
                path,
                target_size,
                opacity=opacity,
                feather=32,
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

    def _draw_sand_terrain(self, screen, camera):
        if not self._sand_terrain_tiles:
            return
        tile_width, tile_height = self.TERRAIN_TILE_SIZE
        stride_x, stride_y = self.TERRAIN_TILE_STRIDE
        first_x = max(
            self.bounds.left,
            math.floor(camera.offset.x / stride_x) * stride_x,
        )
        last_x = min(
            self.bounds.right,
            math.ceil(camera.offset.x + camera.visible_world_width)
            + tile_width,
        )
        first_view_y = max(
            self.bounds.top,
            math.floor(camera.offset.y / tile_height) * tile_height
            - tile_height,
        )
        last_view_y = min(
            self.bounds.bottom,
            math.ceil(camera.offset.y + camera.visible_world_height)
            + tile_height,
        )
        for tile_x in range(first_x, last_x, stride_x):
            coast_y = self.shoreline.coastline_y(tile_x + tile_width / 2)
            first_y = max(
                self.bounds.top,
                math.floor(coast_y / stride_y) * stride_y,
                first_view_y,
            )
            last_y = min(
                settings.BEACH_ZONE_BOTTOM,
                last_view_y,
            )
            for tile_y in range(first_y, last_y, stride_y):
                cell = tile_x // stride_x + tile_y // stride_y * 31
                seed = cell * 13 ^ tile_x * 17 ^ tile_y * 29
                texture_roll = seed % 9
                use_stone_tile = ((seed >> 4) % 7) == 0
                if texture_roll > (1 if use_stone_tile else 2):
                    continue
                flip_variant = (seed >> 2) & 3
                variant_index = (
                    flip_variant + (4 if use_stone_tile else 0)
                    if len(self._sand_terrain_tiles) >= 8
                    else flip_variant % len(self._sand_terrain_tiles)
                )
                tile = self._sand_terrain_tiles[variant_index]
                jitter_x = ((seed >> 7) & 31) - 16
                jitter_y = ((seed >> 12) & 31) - 16
                draw_x = min(
                    self.bounds.right - 1,
                    max(self.bounds.left, tile_x + jitter_x),
                )
                draw_y = min(
                    self.bounds.bottom - 1,
                    max(self.bounds.top, tile_y + jitter_y),
                )
                tile_rect = camera.apply(
                    pygame.Rect(draw_x, draw_y, tile_width, tile_height)
                )
                if not tile_rect.colliderect(screen.get_rect()):
                    continue
                source_width = min(
                    tile.get_width(),
                    round((self.bounds.right - draw_x) * camera.zoom),
                )
                source_height = min(
                    tile.get_height(),
                    round((self.bounds.bottom - draw_y) * camera.zoom),
                )
                screen.blit(
                    tile,
                    tile_rect.topleft,
                    pygame.Rect(0, 0, source_width, source_height),
                )

    @property
    def solid_rects(self):
        return self._solid_rects

    @property
    def environment_solid_rects(self):
        return self._environment_solid_rects

    @property
    def treasure_obstacles(self):
        return self._treasure_obstacles

    @property
    def unlocked_location_ids(self):
        return self._unlocked_location_ids

    def set_unlocked_locations(self, location_ids):
        """Show unlocked sites and enable their prop collisions."""
        unlocked = frozenset(location_ids)
        unknown = unlocked - self.hidden_locations.keys()
        if unknown:
            raise KeyError(f"Unknown hidden locations: {sorted(unknown)!r}")
        if unlocked == self._unlocked_location_ids:
            return
        self._unlocked_location_ids = unlocked
        self._rebuild_collision()

    def set_sealed_door_opened(self, opened):
        """Open or close the Sealed Passage doorway and update collision."""
        opened = bool(opened)
        if opened == self._sealed_door_opened:
            return
        self._sealed_door_opened = opened
        self._rebuild_collision()

    def near_sealed_door(self, player_rect):
        """Return whether the player is standing beside the Sealed Door."""
        if self._sealed_door_opened or "sealed_passage" not in self._unlocked_location_ids:
            return False
        for item in self.objects:
            if item.kind == "sealed_door":
                return player_rect.colliderect(item.rect.inflate(48, 48))
        return False

    def tidefinder_anomaly_near(self, player_position, radius):
        """Detect the sealed-passage signal distortion within Tidefinder range."""
        if (
            self._sealed_door_opened
            or "sealed_passage" not in self._unlocked_location_ids
            or radius <= 0
        ):
            return False
        sealed_door = next(
            (item for item in self.objects if item.kind == "sealed_door"),
            None,
        )
        if sealed_door is None:
            return False
        return (
            pygame.Vector2(player_position).distance_to(sealed_door.rect.center)
            <= radius
        )

    @classmethod
    def tide_level_for_hour(cls, hour):
        """Return a semidiurnal tide level from 0 (low) to 1 (high)."""
        if (
            type(hour) not in (int, float)
            or not math.isfinite(hour)
            or not 0 <= hour < 24
        ):
            raise ValueError("Tide time must be an hour from 0 up to 24.")
        return (math.cos(math.tau * hour / cls.TIDE_PERIOD_HOURS) + 1) / 2

    def update_tide(self, hour):
        """Update the island tide and the phase used by its tide pools."""
        self.tide_level = self.tide_level_for_hour(hour)
        angle = math.tau * hour / self.TIDE_PERIOD_HOURS
        if self.tide_level >= 0.72:
            self.tide_phase = "high"
        elif self.tide_level <= 0.28:
            self.tide_phase = "low"
        else:
            self.tide_phase = "falling" if math.sin(angle) > 0 else "rising"

    def tide_pool_rects(self):
        """Return the fixed, hand-placed rock pools along the upper beach."""
        return tuple(
            pygame.Rect(
                center_x,
                round(self.shoreline.coastline_y(center_x) + 82),
                width,
                height,
            )
            for center_x, width, height in self.TIDE_POOL_LAYOUT
        )

    def _draw_tide_pools(self, screen, camera, elapsed):
        for index, (world_rect, layout) in enumerate(
            zip(self.tide_pool_rects(), self.TIDE_POOL_LAYOUT)
        ):
            _, width, height = layout
            rect = camera.apply(world_rect)
            if not rect.colliderect(screen.get_rect()):
                continue
            pygame.draw.ellipse(screen, (148, 137, 103), rect.inflate(12, 10))
            pygame.draw.ellipse(screen, (110, 128, 105), rect.inflate(-2, -2))
            exposure = 1.0 - self.tide_level
            water_rect = rect.inflate(
                -round(width * 0.36 * exposure),
                -round(height * 0.38 * exposure),
            )
            if water_rect.width > 0 and water_rect.height > 0:
                water_color = (
                    round(70 + 24 * self.tide_level),
                    round(151 + 30 * self.tide_level),
                    round(152 + 28 * self.tide_level),
                )
                pygame.draw.ellipse(screen, water_color, water_rect)
                glint_x = water_rect.x + round(
                    water_rect.width * (0.3 + 0.4 * ((elapsed + index) % 2))
                )
                glint_y = water_rect.y + water_rect.height // 3
                pygame.draw.ellipse(
                    screen,
                    (188, 222, 199),
                    (
                        glint_x,
                        glint_y,
                        max(2, rect.width // 12),
                        max(1, rect.height // 18),
                    ),
                )

            if self.tide_level < 0.42:
                # Exposed pools reveal small crabs and shell beds at low tide.
                for creature_index, fraction in enumerate((0.16, 0.78, 0.63)):
                    creature_x = rect.x + round(rect.width * fraction)
                    creature_y = rect.bottom - round(
                        rect.height * (0.26 + 0.12 * (creature_index % 2))
                    )
                    radius = max(2, round((4 if creature_index == 1 else 3) * camera.zoom))
                    color = (211, 119, 87) if creature_index == 1 else (227, 190, 124)
                    pygame.draw.circle(
                        screen,
                        color,
                        (creature_x, creature_y),
                        radius,
                    )
                    if creature_index == 1:
                        for direction in (-1, 1):
                            pygame.draw.line(
                                screen,
                                (191, 92, 70),
                                (creature_x, creature_y),
                                (
                                    creature_x + direction * max(3, round(8 * camera.zoom)),
                                    creature_y - max(2, round(4 * camera.zoom)),
                                ),
                                max(1, round(2 * camera.zoom)),
                            )

    def _rebuild_collision(self):
        location_solids = tuple(
            item.solid_rect
            for item in self.objects
            if getattr(item, "location_id", None)
            in self._unlocked_location_ids
            and not (item.kind == "sealed_door" and self._sealed_door_opened)
            and item.solid_rect.width > 0
            and item.solid_rect.height > 0
        )
        self._solid_rects = (
            self._environment_solid_rects
            + self.shoreline.collision_rects
            + self.river.collision_rects
            + location_solids
        )
        self._collision_grid = self._build_spatial_grid(
            tuple(
                (rect, index)
                for index, rect in enumerate(self._solid_rects)
            )
        )
        self._treasure_obstacles = (
            self._solid_rects
            + (self.player_house.EXTERIOR_RECT.inflate(18, 18),)
            + tuple(pygame.Rect(*location.bounds) for location in HIDDEN_LOCATIONS)
            + tuple(
                pygame.Rect(
                    round(spawn.position[0]) - 40,
                    round(spawn.position[1]) - 40,
                    80,
                    80,
                )
                for spawn in STARTING_STORY_ARTIFACTS
            )
            + tuple(location.rect for location in self.market_locations)
        )

    @classmethod
    def _build_spatial_grid(cls, entries):
        """Index ``(rect, payload)`` entries by world-space grid cells."""
        grid = {}
        cell_size = cls.SPATIAL_CELL_SIZE
        for rect, payload in entries:
            if rect.width <= 0 or rect.height <= 0:
                continue
            left = rect.left // cell_size
            right = (rect.right - 1) // cell_size
            top = rect.top // cell_size
            bottom = (rect.bottom - 1) // cell_size
            for cell_y in range(top, bottom + 1):
                for cell_x in range(left, right + 1):
                    grid.setdefault((cell_x, cell_y), []).append(payload)
        return {cell: tuple(payloads) for cell, payloads in grid.items()}

    @classmethod
    def _grid_payloads(cls, grid, rect):
        """Return unique payloads for cells touched by a world-space rect."""
        if rect.width <= 0 or rect.height <= 0:
            return ()
        cell_size = cls.SPATIAL_CELL_SIZE
        left = rect.left // cell_size
        right = (rect.right - 1) // cell_size
        top = rect.top // cell_size
        bottom = (rect.bottom - 1) // cell_size
        found = set()
        for cell_y in range(top, bottom + 1):
            for cell_x in range(left, right + 1):
                found.update(grid.get((cell_x, cell_y), ()))
        return tuple(sorted(found))

    def collision_candidates(self, search_rect):
        """Return nearby solids while preserving the original collision order."""
        return tuple(
            self._solid_rects[index]
            for index in self._grid_payloads(self._collision_grid, search_rect)
            if self._solid_rects[index].colliderect(search_rect)
        )

    def _make_static_drawables(self):
        drawables = []
        for item in self.objects:
            if item.kind in self.MARKET_STALLS:
                drawables.extend(
                    (
                        (item.rect.y + 91, 0, item, "back"),
                        (item.rect.y + 126, 0, item, "counter"),
                        (item.rect.bottom, 0, item, "base"),
                    )
                )
            else:
                drawables.append((item.rect.bottom, 0, item, None))
        return tuple(drawables)

    def _visible_static_drawables(self, screen, camera):
        key = (
            camera.offset.x,
            camera.offset.y,
            camera.zoom,
            screen.get_size(),
        )
        if key == self._visible_drawables_key:
            return self._visible_drawables_cache

        margin = 20 / camera.zoom
        world_view = pygame.Rect(
            math.floor(camera.offset.x - margin),
            math.floor(camera.offset.y - margin),
            math.ceil(screen.get_width() / camera.zoom + margin * 2),
            math.ceil(screen.get_height() / camera.zoom + margin * 2),
        )
        indices = self._grid_payloads(self._render_grid, world_view)
        viewport = screen.get_rect()
        visible = []
        for index in indices:
            entry = self._static_drawable_entries[index]
            depth, kind, item, layer = entry
            screen_rect = camera.apply(item.rect)
            if screen_rect.inflate(20, 20).colliderect(viewport):
                visible.append((depth, kind, item, layer, screen_rect))
        visible.sort(key=lambda entry: entry[0])
        self._visible_drawables_key = key
        self._visible_drawables_cache = tuple(visible)
        return self._visible_drawables_cache

    def location_discovery_rect(self, location_id):
        return pygame.Rect(
            *self.hidden_locations[location_id].discovery_area
        )

    def nearby_location_clue(
        self,
        player_rect,
        discovered_location_ids,
        discovered_location_clue_ids=(),
    ):
        for location in HIDDEN_LOCATIONS:
            if (
                location.id not in discovered_location_ids
                or location.id in discovered_location_clue_ids
            ):
                continue
            clue_area = pygame.Rect(*location.clue_area).inflate(40, 40)
            if player_rect.colliderect(clue_area):
                return location
        return None

    def nearest_point_of_interest(
        self,
        player_position,
        discovered_location_ids,
        discovered_location_clue_ids=(),
    ):
        player_position = pygame.Vector2(player_position)
        candidates = (
            pygame.Vector2(
                pygame.Rect(*location.clue_area).center
            )
            for location in HIDDEN_LOCATIONS
            if location.id in discovered_location_ids
            and location.id not in discovered_location_clue_ids
        )
        nearest = min(
            candidates,
            key=player_position.distance_squared_to,
            default=None,
        )
        if (
            nearest is None
            or player_position.distance_to(nearest)
            > COMPASS_POINT_OF_INTEREST_RANGE
        ):
            return None
        return nearest

    def nearby_historical_record(self, player_rect):
        nearby_records = (
            item
            for item in self.objects
            if getattr(item, "record_id", None) is not None
            and item.location_id in self._unlocked_location_ids
            and player_rect.colliderect(item.rect.inflate(64, 48))
        )
        item = min(
            nearby_records,
            key=lambda record: pygame.Vector2(
                player_rect.center
            ).distance_squared_to(record.rect.center),
            default=None,
        )
        return (
            HISTORICAL_RECORDS_BY_ID[item.record_id]
            if item is not None
            else None
        )

    def nearby_market_location(self, player_rect):
        """Return the closest shop when the player is within counter range."""
        nearby = [
            (
                player_rect.centerx - location.counter_rect.centerx,
                player_rect.centery - location.counter_rect.centery,
                location,
            )
            for location in self.market_locations
            if player_rect.colliderect(location.interaction_rect)
        ]
        if not nearby:
            return None

        _, _, closest_location = min(
            nearby,
            key=lambda item: item[0] ** 2 + item[1] ** 2,
        )
        return closest_location

    def is_near_market_location(self, player_rect, location):
        """Check proximity to one particular counter for mouse interaction."""
        return player_rect.colliderect(location.interaction_rect)

    def set_marketplace_phase(self, phase):
        if phase not in ("day", "evening", "night"):
            raise ValueError(f"Unknown day/night phase: {phase!r}")
        self.marketplace_phase = phase

    def marketplace_sign_text(self, key):
        if key not in self._market_signs:
            raise KeyError(f"Unknown marketplace stall: {key!r}")
        if self.marketplace_phase == "night":
            return "CLOSED"
        if self.marketplace_phase == "evening":
            return "CLOSING"
        return self._market_signs[key]

    @staticmethod
    def _create_lantern_glow():
        radius = round(68 * settings.CAMERA_ZOOM_MAX)
        glow = pygame.Surface(
            (radius * 2 + 1, radius * 2 + 1),
            pygame.SRCALPHA,
        )
        center = (radius, radius)
        for step in range(32, 0, -1):
            ratio = step / 32
            strength = (1 - ratio) ** 1.5
            pygame.draw.circle(
                glow,
                (
                    255,
                    190,
                    104,
                    round(26 * strength),
                ),
                center,
                round(radius * ratio),
            )
        return glow

    def draw_marketplace_lanterns(self, screen, camera):
        if self.marketplace_phase == "day":
            return
        glow_radius = self._lantern_glow.get_width() // 2
        for location in self.market_locations:
            lantern_world_position = (
                location.rect.right - 21,
                location.rect.y + 15,
            )
            screen_position = (
                round(
                    (lantern_world_position[0] - camera.offset.x)
                    * camera.zoom
                ),
                round(
                    (lantern_world_position[1] - camera.offset.y)
                    * camera.zoom
                ),
            )
            screen.blit(
                self._lantern_glow,
                (
                    screen_position[0] - glow_radius,
                    screen_position[1] - glow_radius,
                ),
            )

    def _create_market_locations(self):
        row_width = 3 * 184 + 2 * 32
        start_x = settings.MARKETPLACE_CENTER_X - row_width // 2
        y = settings.MARKETPLACE_Y
        definitions = (
            ("exchange", "Treasure Exchange", "EXCHANGE"),
            ("supply", "Supply Shop", "SUPPLIES"),
            ("upgrade", "Upgrade Booth", "UPGRADE"),
        )
        return tuple(
            MarketLocation(
                key,
                name,
                sign,
                pygame.Rect(start_x + index * 216, y, 184, 142),
                pygame.Rect(start_x + index * 216 + 12, y + 52, 160, 62),
                pygame.Rect(start_x + index * 216 + 16, y + 106, 152, 34),
            )
            for index, (key, name, sign) in enumerate(definitions)
        )

    def _create_objects(self, starting_player_rect):
        randomizer = random.Random(42)
        safe_start = starting_player_rect.inflate(250, 250)
        objects = [
            WorldObject(
                location.key,
                location.rect,
                location.solid_rect,
            )
            for location in self.market_locations
        ]
        objects.append(
            WorldObject(
                "player_house",
                self.player_house.EXTERIOR_RECT,
                self.player_house.exterior_solid_rect,
            )
        )
        for location in self.market_locations:
            objects.append(
                WorldObject(
                    "flowerbed",
                    pygame.Rect(location.rect.x - 16, location.rect.bottom - 18, 54, 28),
                    pygame.Rect(0, 0, 0, 0),
                )
            )
        objects.extend(self._create_hidden_location_objects())
        location_areas = tuple(
            pygame.Rect(*location.bounds).inflate(90, 90)
            for location in HIDDEN_LOCATIONS
        ) + (self.player_house.EXTERIOR_RECT.inflate(90, 90),)
        market_area = pygame.Rect(
            self.market_locations[0].rect.x - 70,
            self.market_locations[0].rect.y - 65,
            self.market_locations[-1].rect.right
            - self.market_locations[0].rect.x
            + 140,
            300,
        )
        bridge = self.river.bridge_rect
        bridge_approach = pygame.Rect(
            bridge.left - 38,
            starting_player_rect.bottom + 24,
            bridge.width + 76,
            max(0, bridge.top - starting_player_rect.bottom - 48),
        )
        object_counts = (
            ("hut", 4),
            ("palm", 12),
            ("rock", 22),
            ("umbrella", 10),
            ("chair", 10),
            ("driftwood", 14),
            ("plant", 18),
            ("fence", 6),
            ("sign", 8),
        )

        for kind, count in object_counts:
            width, height, solid_offsets = self.OBJECT_SIZES[kind]
            for _ in range(count):
                for _ in range(120):
                    x = randomizer.randint(
                        60,
                        settings.WORLD_WIDTH - width - 60,
                    )
                    min_y = max(
                        settings.BEACH_OBJECT_MIN_Y,
                        round(self.shoreline.coastline_y(x))
                        + settings.OCEAN_WAVE_RUNUP
                        + 40,
                    )
                    max_y = settings.BEACH_ZONE_BOTTOM - height - 25
                    if min_y >= max_y:
                        continue
                    y = randomizer.randint(min_y, max_y)
                    object_rect = pygame.Rect(x, y, width, height)
                    solid_rect = pygame.Rect(
                        x + solid_offsets[0],
                        y + solid_offsets[1],
                        solid_offsets[2],
                        solid_offsets[3],
                    )
                    if safe_start.colliderect(solid_rect):
                        continue
                    if market_area.colliderect(object_rect):
                        continue
                    if any(
                        area.colliderect(object_rect)
                        for area in location_areas
                    ):
                        continue
                    if bridge_approach.colliderect(object_rect):
                        continue
                    if self.river.blocks_world_object(object_rect):
                        continue
                    if any(
                        solid_rect.inflate(12, 12).colliderect(other.solid_rect)
                        for other in objects
                    ):
                        continue
                    objects.append(WorldObject(kind, object_rect, solid_rect))
                    break

        return sorted(objects, key=lambda item: item.rect.bottom)

    @staticmethod
    def _create_hidden_location_objects():
        objects = []
        for location in HIDDEN_LOCATIONS:
            for prop in location.interior_props:
                objects.append(
                    WorldObject(
                        prop.kind,
                        pygame.Rect(*prop.rect),
                        pygame.Rect(*prop.solid_rect),
                        location_id=location.id,
                    )
                )
        for record in HISTORICAL_RECORDS:
            objects.append(
                WorldObject(
                    "historical_record",
                    pygame.Rect(*record.rect),
                    pygame.Rect(0, 0, 0, 0),
                    location_id=record.location_id,
                    record_id=record.id,
                )
            )
        return objects

    def add_footprint(self, position, side=1):
        """Leave a temporary footprint when walking on the sandy beach."""
        if position[1] >= settings.BEACH_ZONE_BOTTOM:
            return
        if position[1] <= self.shoreline.coastline_y(position[0]) + 10:
            return
        self.footprints.append([round(position[0]), round(position[1]), side * 2, 0.0])
        if len(self.footprints) > 90:
            self.footprints.pop(0)

    def update_footprints(self, delta_time):
        dt = max(0.0, delta_time)
        kept = []
        for entry in self.footprints:
            if len(entry) == 3:
                kept.append(entry)
                continue
            entry[3] += dt
            if entry[3] < 9.0:
                kept.append(entry)
        self.footprints = kept

    def draw_ground(self, screen, camera, elapsed):
        screen.fill(settings.SAND_COLOR)
        self.grass_field.draw_ground(screen, camera, elapsed)
        self._draw_sand_terrain(screen, camera)

        for x, y, radius in self.sand_marks:
            mark = camera.apply(pygame.Rect(x, y, radius * 2, radius))
            if mark.colliderect(screen.get_rect()):
                color = (
                    settings.SAND_GRAIN_COLOR
                    if (x + y) % 4
                    else settings.SAND_HIGHLIGHT_COLOR
                )
                pygame.draw.rect(screen, color, mark)
                if mark.width >= 4 and mark.height >= 2:
                    pygame.draw.rect(
                        screen,
                        settings.SAND_HIGHLIGHT_COLOR,
                        (mark.x + 1, mark.y, max(1, mark.width // 3), 1),
                    )
                    pygame.draw.rect(
                        screen,
                        (settings.SAND_GRAIN_COLOR[0] - 5,
                         settings.SAND_GRAIN_COLOR[1] - 6,
                         settings.SAND_GRAIN_COLOR[2] - 8),
                        (mark.right - 1, mark.bottom - 1, 1, 1),
                    )

        for kind, x, y, size in self.sand_details:
            detail = camera.apply(
                pygame.Rect(x, y, size * 2, size)
            )
            if not detail.inflate(4, 4).colliderect(screen.get_rect()):
                continue
            if kind == "shell":
                pygame.draw.ellipse(screen, (247, 232, 198), detail)
                pygame.draw.line(screen, (216, 184, 137), detail.midleft, detail.midright, 1)
            elif kind == "starfish":
                center = detail.center
                for arm in range(5):
                    angle = arm * math.tau / 5
                    tip = (
                        round(center[0] + math.cos(angle) * max(5, detail.width)),
                        round(center[1] + math.sin(angle) * max(4, detail.height)),
                    )
                    pygame.draw.line(screen, (230, 119, 82), center, tip, 2)
                pygame.draw.circle(screen, (244, 150, 99), center, 2)
            elif kind == "driftwood":
                pygame.draw.line(screen, (126, 91, 58), (detail.left, detail.centery), (detail.right, detail.centery - 2), max(2, detail.height // 2))
            elif kind == "pebble":
                pygame.draw.ellipse(screen, (150, 145, 132), detail)
                pygame.draw.line(screen, (205, 197, 170), detail.topleft, detail.topright, 1)
            else:
                pygame.draw.ellipse(screen, (177, 157, 125), detail)

        self._draw_tide_pools(screen, camera, elapsed)

        for entry in self.footprints:
            x, y, direction = entry[0], entry[1], entry[2]
            age = entry[3] if len(entry) > 3 else 0.0
            if age > 6.5 and int(age * 4) % 2 == 0:
                continue
            footprint = camera.apply(pygame.Rect(x, y, 5, 8))
            if not footprint.inflate(2, 2).colliderect(screen.get_rect()):
                continue
            footprint.x += direction
            pygame.draw.ellipse(screen, (216, 187, 138), footprint)

        breeze_rows = (
            settings.BEACH_OBJECT_MIN_Y + 100,
            (settings.BEACH_OBJECT_MIN_Y + settings.BEACH_ZONE_BOTTOM) // 2,
            settings.BEACH_ZONE_BOTTOM - 100,
        )
        for index, y in enumerate(breeze_rows):
            world_x = int(elapsed * 38 + index * 570) % settings.WORLD_WIDTH
            gust = camera.apply(pygame.Rect(world_x, y, 28, 1))
            if gust.colliderect(screen.get_rect()):
                pygame.draw.line(
                    screen,
                    (242, 219, 171),
                    gust.topleft,
                    gust.topright,
                    1,
                )
                pygame.draw.line(
                    screen,
                    (242, 219, 171),
                    (gust.x + 6, gust.y + 3),
                    (gust.right - 5, gust.y + 3),
                    1,
                )

        self.shoreline.draw(screen, camera, elapsed)
        self._draw_pier_and_rowboat(screen, camera, elapsed)
        self.river.draw(screen, camera, elapsed)

    def _draw_pier_and_rowboat(self, screen, camera, elapsed):
        """Draw a weathered coastal pier and bobbing rowboat at the surf."""
        pier_world = pygame.Rect(637, 466, 168, 119)
        pier_screen = camera.apply(pier_world)
        if not pier_screen.inflate(140, 60).colliderect(screen.get_rect()):
            return

        # Soft oval water shadow, clipped naturally by the transparent dock art.
        pygame.draw.ellipse(
            screen,
            (32, 92, 108),
            pier_screen.inflate(-10, -10).move(5, 12),
        )
        if self._pier_sprite is not None:
            sprite = self._pier_render_sprite
            if sprite.get_size() != pier_screen.size:
                sprite = pygame.transform.scale(self._pier_sprite, pier_screen.size)
            screen.blit(sprite, pier_screen.topleft)
        else:
            # Keep the existing procedural dock when the atlas art is unavailable.
            for post_x in (pier_screen.x + 6, pier_screen.right - 12):
                for post_y in (
                    pier_screen.y + 10,
                    pier_screen.centery,
                    pier_screen.bottom - 16,
                ):
                    pygame.draw.rect(screen, (88, 59, 38), (post_x, post_y, 7, 16))
                    pygame.draw.rect(screen, (148, 108, 72), (post_x + 1, post_y, 4, 4))

            plank_h = max(4, round(8 * camera.zoom))
            for y in range(pier_screen.y, pier_screen.bottom - plank_h, plank_h + 2):
                pygame.draw.rect(screen, (94, 62, 39), (pier_screen.x, y, pier_screen.width, plank_h + 1))
                pygame.draw.rect(
                    screen,
                    (164, 117, 74) if (y // (plank_h + 2)) % 2 == 0 else (152, 107, 67),
                    (pier_screen.x + 2, y + 1, pier_screen.width - 4, plank_h - 1),
                )

        # Moored rowboat gently bobbing beside the pier
        boat_bob = math.sin(elapsed * 2.1) * 3.5
        boat_world = pygame.Rect(552, round(506 + boat_bob), 78, 39)
        boat_rect = camera.apply(boat_world)
        if boat_rect.colliderect(screen.get_rect()):
            if self._rowboat_sprite is not None:
                boat_sprite = self._rowboat_render_cache.get(boat_rect.size)
                if boat_sprite is None:
                    boat_sprite = pygame.transform.scale(self._rowboat_sprite, boat_rect.size)
                    self._rowboat_render_cache[boat_rect.size] = boat_sprite
                screen.blit(boat_sprite, boat_rect)
            else:
                pygame.draw.ellipse(screen, (38, 104, 118), boat_rect.move(3, 5))
                pygame.draw.ellipse(screen, (96, 62, 38), boat_rect)
                pygame.draw.ellipse(screen, (166, 116, 72), boat_rect.inflate(-6, -6))
                pygame.draw.ellipse(screen, (124, 82, 48), boat_rect.inflate(-14, -12))
        # Mooring rope
        pygame.draw.line(
            screen,
            (204, 178, 131),
            (pier_screen.x + 8, pier_screen.y + 24),
            (boat_rect.right - 6, boat_rect.centery),
            2,
        )

    def draw_objects(
        self,
        screen,
        camera,
        elapsed,
        player_rect=None,
        foreground=False,
        extra_objects=(),
    ):
        """Draw scenery and actors in a shared depth-sorted world layer."""
        viewport = screen.get_rect()
        drawables = list(self._visible_static_drawables(screen, camera))
        drawables.extend(
            (actor.rect.bottom, 1, actor, None, None)
            for actor in extra_objects
        )

        for depth, kind, item, layer, cached_rect in sorted(
            drawables, key=lambda entry: entry[0]
        ):
            is_foreground = (
                player_rect is not None
                and depth > player_rect.bottom
            )
            if player_rect is not None and is_foreground != foreground:
                continue
            location_id = getattr(item, "location_id", None)
            if (
                location_id is not None
                and location_id not in self._unlocked_location_ids
            ):
                continue

            rect = cached_rect or camera.apply(item.rect)
            if not rect.inflate(20, 20).colliderect(viewport):
                continue
            if kind == 0:
                self._draw_object(screen, item, rect, elapsed, layer)
            else:
                item.draw(screen, camera)

    def _draw_object(self, screen, item, rect, elapsed, layer=None):
        self._draw_object_shadow(screen, item, rect, layer)
        sprite_path = self._atlas_sprite_path(item)
        if sprite_path is not None:
            sprite = load_png(sprite_path, rect.size)
            if sprite is not None:
                sway = self._atlas_sway(item, elapsed, rect)
                screen.blit(sprite, rect.move(sway, 0))
                return

        phase = self.marketplace_phase if item.kind in self.MARKET_STALLS else None
        cache_key = (id(item), layer, rect.size, phase)
        if item.kind not in self.DYNAMIC_FALLBACK_KINDS:
            cached = self._procedural_sprite_cache.get(cache_key)
            if cached is None:
                base = pygame.Surface(item.rect.size, pygame.SRCALPHA, 32)
                self._draw_object_shape(
                    base,
                    item,
                    base.get_rect(),
                    elapsed,
                    layer,
                )
                cached = (
                    base
                    if base.get_size() == rect.size
                    else pygame.transform.scale(base, rect.size)
                ).copy()
                self._procedural_sprite_cache[cache_key] = cached
            screen.blit(cached, rect)
            return

        object_surface = get_scratch_surface(item.rect.size)
        self._draw_object_shape(
            object_surface,
            item,
            object_surface.get_rect(),
            elapsed,
            layer,
        )
        scaled_surface = (
            object_surface
            if object_surface.get_size() == rect.size
            else pygame.transform.scale(object_surface, rect.size)
        )
        screen.blit(scaled_surface, rect)

    def _atlas_sprite_path(self, item):
        paths = self.ATLAS_SPRITES.get(item.kind)
        if paths is None:
            paths = self.grass_field.ATLAS_SPRITES.get(item.kind)
        if not paths:
            return None
        seed = abs(item.rect.x * 31 + item.rect.y * 17)
        return paths[seed % len(paths)]

    @staticmethod
    def _atlas_sway(item, elapsed, rect):
        scale = rect.width / max(1, item.rect.width)
        if item.kind == "palm":
            return round(math.sin(elapsed * 1.2 + item.rect.x) * 1.5 * scale)
        if item.kind == "field_tree":
            seed = item.rect.x * 31 + item.rect.y * 17
            return round(math.sin(elapsed * 0.9 + seed * 0.01) * 1.4 * scale)
        if item.kind in ("bush", "flower"):
            phase = item.rect.x * 0.013 + item.rect.y * 0.009
            amplitude = 0.75 if item.kind == "bush" else 1.3
            return round(math.sin(elapsed * 0.85 + phase) * amplitude * scale)
        return 0

    @staticmethod
    def _draw_object_shadow(screen, item, rect, layer):
        if item.kind in BeachWorld.MARKET_STALLS and layer != "back":
            return
        if item.kind == "palm":
            shadow = pygame.Rect(
                rect.centerx - rect.width // 5,
                rect.bottom - rect.height // 5,
                round(rect.width * 1.15),
                max(5, round(rect.height * 0.24)),
            )
        elif item.kind == "field_tree":
            shadow = pygame.Rect(
                rect.x + rect.width // 6,
                rect.bottom - rect.height // 5,
                round(rect.width * 1.1),
                max(5, round(rect.height * 0.23)),
            )
        elif item.kind in ("hut", "ruins_house"):
            shadow = pygame.Rect(
                rect.x + rect.width // 4,
                rect.bottom - max(4, rect.height // 8),
                round(rect.width * 0.9),
                max(6, round(rect.height * 0.28)),
            )
        elif item.kind in (
            "rock",
            "umbrella",
            "chair",
            "driftwood",
            "sign",
            "field_rock",
            "bush",
        ):
            shadow = pygame.Rect(
                rect.x + rect.width // 5,
                rect.bottom - max(3, rect.height // 5),
                round(rect.width * 0.7),
                max(3, round(rect.height * 0.2)),
            )
        else:
            return
        shadow_color = (
            (91, 119, 72)
            if item.kind in ("field_tree", "bush", "field_rock")
            else settings.SAND_SHADOW_COLOR
        )
        pygame.draw.ellipse(screen, shadow_color, shadow)

    def _draw_object_shape(self, screen, item, rect, elapsed, layer=None):
        sprite_paths = self.ATLAS_SPRITES.get(item.kind)
        if sprite_paths:
            seed = abs(item.rect.x * 31 + item.rect.y * 17)
            sprite_path = sprite_paths[seed % len(sprite_paths)]
            sprite = load_png(sprite_path, rect.size)
            if sprite is not None:
                if item.kind == "palm":
                    sway = round(math.sin(elapsed * 1.2 + item.rect.x) * 1.5)
                    screen.blit(sprite, rect.move(sway, 0))
                else:
                    screen.blit(sprite, rect)
                return

        if item.kind in self.grass_field.OBJECT_SIZES:
            self.grass_field.draw_object(screen, item, rect, elapsed)
        elif item.kind in self.MARKET_STALLS:
            self._draw_market_stall(screen, item.kind, rect, layer)
        elif item.kind == "player_house":
            self.player_house.draw_exterior(screen, rect)
        elif item.kind == "cove_shipwreck":
            self._draw_shipwreck(screen, rect)
        elif item.kind == "cove_debris":
            self._draw_debris(screen, rect, (131, 92, 58))
        elif item.kind == "cove_crate":
            self._draw_crate(screen, rect)
        elif item.kind == "cove_logbook":
            self._draw_clue_book(screen, rect)
        elif item.kind == "ruins_house":
            self._draw_ruined_house(screen, rect)
        elif item.kind == "ruins_column":
            self._draw_column(screen, rect)
        elif item.kind == "ruins_vines":
            self._draw_vines(screen, rect)
        elif item.kind == "ruins_marker":
            self._draw_ruins_marker(screen, rect)
        elif item.kind == "ruins_stones":
            self._draw_debris(screen, rect, (122, 128, 111))
        elif item.kind == "passage_arch":
            self._draw_passage_arch(screen, rect)
        elif item.kind == "passage_rune":
            self._draw_passage_rune(screen, rect)
        elif item.kind == "sealed_door":
            self._draw_sealed_door(screen, rect, self._sealed_door_opened, elapsed)
        elif item.kind == "passage_debris":
            self._draw_debris(screen, rect, (102, 110, 106))
        elif item.kind == "flowerbed":
            pygame.draw.ellipse(screen, (72, 128, 72), rect.inflate(-2, -2))
            pygame.draw.ellipse(screen, (98, 162, 86), rect.inflate(-8, -8))
            flower_colors = ((238, 124, 128), (249, 219, 104), (168, 212, 242))
            for idx in range(5):
                fx = rect.x + 8 + idx * max(4, (rect.width - 16) // 4)
                fy = rect.y + 8 + (idx % 2) * 8
                pygame.draw.circle(screen, flower_colors[idx % 3], (fx, fy), 3)
                pygame.draw.circle(screen, (255, 246, 198), (fx, fy), 1)
        elif item.kind == "historical_record":
            self._draw_historical_record(screen, item.record_id, rect)
        elif item.kind == "snake_tracks":
            self._draw_snake_tracks(screen, rect)
        elif item.kind == "snake_warning_sign":
            self._draw_warning_sign(
                screen,
                rect,
                (112, 78, 51),
                (198, 169, 119),
                (92, 116, 105),
            )
        elif item.kind == "ruins_marked_tree":
            self._draw_marked_tree(screen, rect)
        elif item.kind == "ruins_warning_sign":
            self._draw_warning_sign(
                screen,
                rect,
                (79, 83, 68),
                (145, 143, 111),
                (72, 98, 79),
            )
        elif item.kind == "palm":
            base_x = rect.centerx
            base_y = rect.bottom - 8
            top = (
                base_x + round(math.sin(elapsed * 1.2 + item.rect.x) * 2),
                rect.y + 16,
            )
            trunk = [
                (base_x - 8, base_y),
                (base_x + 7, base_y),
                (top[0] + 5, top[1]),
                (top[0] - 4, top[1]),
            ]
            pygame.draw.polygon(screen, (111, 73, 48), trunk)
            pygame.draw.polygon(
                screen,
                (158, 111, 70),
                [
                    (base_x - 4, base_y - 2),
                    (base_x + 2, base_y - 2),
                    (top[0] + 2, top[1] + 2),
                    (top[0] - 2, top[1] + 3),
                ],
            )
            for bark_y in range(base_y - 14, top[1] + 8, -14):
                bark_x = base_x + (bark_y - base_y) // 14
                pygame.draw.line(
                    screen,
                    (105, 70, 47),
                    (bark_x - 4, bark_y),
                    (bark_x + 4, bark_y - 2),
                    2,
                )
            leaf_sway = math.sin(
                elapsed * 1.7 + item.rect.x * 0.03
            ) * 5
            for index in range(7):
                angle = math.tau * index / 7 + leaf_sway * 0.025
                end = (
                    top[0] + round(math.cos(angle) * 31),
                    top[1] + round(math.sin(angle) * 21),
                )
                pygame.draw.line(screen, (43, 98, 65), top, end, 5)
                pygame.draw.line(screen, (111, 174, 87), top, end, 2)
                perpendicular = pygame.Vector2(
                    -math.sin(angle),
                    math.cos(angle),
                )
                direction = pygame.Vector2(end) - pygame.Vector2(top)
                for leaflet_index in range(1, 6):
                    progress = leaflet_index / 6
                    stem = pygame.Vector2(top) + direction * progress
                    leaflet_length = round(
                        math.sin(progress * math.pi) * 8
                    )
                    for side in (-1, 1):
                        tip = stem + perpendicular * leaflet_length * side
                        pygame.draw.line(
                            screen,
                            (64, 133, 73),
                            stem,
                            tip,
                            3,
                        )
                        pygame.draw.line(
                            screen,
                            (139, 190, 96),
                            (round(stem.x), round(stem.y)),
                            (
                                round(stem.x + (tip.x - stem.x) * 0.72),
                                round(stem.y + (tip.y - stem.y) * 0.72),
                            ),
                            1,
                        )
                pygame.draw.polygon(
                    screen,
                    (49, 112, 72),
                    [
                        top,
                        end,
                        (
                            top[0] + round(math.cos(angle + 0.42) * 18),
                            top[1] + round(math.sin(angle + 0.42) * 14),
                        ),
                    ],
                )
            pygame.draw.circle(screen, (74, 139, 78), top, 7)
            pygame.draw.circle(screen, (147, 183, 94), (top[0] - 2, top[1] - 2), 3)
        elif item.kind == "rock":
            pygame.draw.ellipse(screen, (127, 132, 119), rect)
            pygame.draw.ellipse(
                screen,
                (160, 164, 145),
                (rect.x + 5, rect.y + 4, rect.width // 2, rect.height // 2),
            )
        elif item.kind == "umbrella":
            center = (rect.centerx, rect.y + 21)
            pygame.draw.rect(
                screen,
                (129, 94, 60),
                (center[0] - 2, center[1], 4, rect.height - 18),
            )
            pygame.draw.ellipse(
                screen,
                (221, 110, 93),
                (rect.x + 4, rect.y + 2, rect.width - 8, 34),
            )
            pygame.draw.polygon(
                screen,
                (246, 190, 113),
                [
                    (rect.centerx, rect.y + 4),
                    (rect.right - 5, rect.y + 19),
                    (rect.centerx, rect.y + 33),
                ],
            )
        elif item.kind == "chair":
            color = (62, 131, 150)
            pygame.draw.polygon(
                screen,
                color,
                [
                    (rect.x + 8, rect.y + 5),
                    (rect.x + 36, rect.y + 13),
                    (rect.x + 27, rect.y + 28),
                    (rect.x + 4, rect.y + 20),
                ],
            )
            pygame.draw.line(screen, (125, 86, 56), (rect.x + 5, rect.y + 18), (rect.x + 13, rect.bottom), 3)
            pygame.draw.line(screen, (125, 86, 56), (rect.x + 35, rect.y + 23), (rect.x + 30, rect.bottom), 3)
            pygame.draw.line(screen, (125, 86, 56), (rect.x + 10, rect.y + 24), (rect.x + 37, rect.y + 34), 3)
        elif item.kind == "driftwood":
            pygame.draw.line(
                screen,
                (130, 94, 62),
                rect.midleft,
                rect.midright,
                8,
            )
            pygame.draw.line(
                screen,
                (154, 117, 78),
                (rect.centerx, rect.centery),
                (rect.centerx - 14, rect.y + 1),
                4,
            )
        elif item.kind == "plant":
            base = (rect.centerx, rect.bottom - 3)
            sway = round(
                math.sin(elapsed * 1.4 + item.rect.x * 0.02) * 2
            )
            for leaf_index in range(5):
                leaf_x = rect.x + 7 + leaf_index * 7
                leaf_y = rect.y + 12 + abs(2 - leaf_index) * 2
                pygame.draw.line(
                    screen,
                    (79, 125, 76),
                    base,
                    (leaf_x + sway, leaf_y + 7),
                    2,
                )
                pygame.draw.ellipse(
                    screen,
                    (74, 145, 92),
                    (leaf_x - 2 + sway, leaf_y, 10, 7),
                )
            pygame.draw.circle(
                screen,
                (240, 191, 131),
                (base[0], base[1] - 4),
                3,
            )
        elif item.kind == "fence":
            rail_y = rect.y + 12
            pygame.draw.rect(
                screen,
                (150, 106, 69),
                (rect.x + 3, rail_y, rect.width - 6, 6),
            )
            pygame.draw.rect(
                screen,
                (128, 88, 59),
                (rect.x + 3, rail_y + 15, rect.width - 6, 6),
            )
            for post_x in range(rect.x + 6, rect.right - 4, 22):
                pygame.draw.rect(
                    screen,
                    (171, 125, 82),
                    (post_x, rect.y + 3, 7, rect.height - 4),
                )
                pygame.draw.polygon(
                    screen,
                    (171, 125, 82),
                    [
                        (post_x, rect.y + 5),
                        (post_x + 3, rect.y),
                        (post_x + 7, rect.y + 5),
                    ],
                )
        elif item.kind == "sign":
            board = pygame.Rect(rect.x + 5, rect.y + 6, rect.width - 10, 24)
            pygame.draw.rect(
                screen,
                (133, 87, 54),
                (rect.centerx - 3, rect.y + 25, 6, rect.height - 25),
            )
            pygame.draw.rect(screen, (144, 99, 62), board)
            pygame.draw.rect(
                screen,
                (194, 150, 98),
                board.inflate(-4, -4),
            )
            pygame.draw.circle(
                screen,
                (102, 120, 79),
                board.center,
                4,
            )
        else:
            self._draw_hut(screen, rect)

    @staticmethod
    def _draw_historical_record(screen, record_id, rect):
        record = HISTORICAL_RECORDS_BY_ID[record_id]
        if record.visual == "paper":
            pygame.draw.rect(screen, (111, 77, 49), rect.move(2, 2))
            pygame.draw.rect(screen, (224, 204, 157), rect)
            pygame.draw.rect(screen, (143, 111, 68), rect, 2)
            pygame.draw.line(
                screen,
                (150, 117, 75),
                (rect.x + 7, rect.y + 10),
                (rect.right - 7, rect.y + 10),
                2,
            )
            pygame.draw.line(
                screen,
                (150, 117, 75),
                (rect.x + 7, rect.y + 17),
                (rect.right - 10, rect.y + 17),
                2,
            )
            pygame.draw.line(
                screen,
                (150, 117, 75),
                (rect.x + 7, rect.y + 24),
                (rect.right - 14, rect.y + 24),
                2,
            )
        elif record.visual == "stone":
            pygame.draw.polygon(
                screen,
                (75, 82, 72),
                (
                    (rect.x + 3, rect.y + 5),
                    (rect.right - 5, rect.y + 2),
                    (rect.right - 2, rect.bottom - 5),
                    (rect.x + 7, rect.bottom - 2),
                ),
            )
            pygame.draw.line(
                screen,
                (193, 184, 142),
                (rect.x + 12, rect.y + 10),
                (rect.x + 29, rect.y + 8),
                2,
            )
            pygame.draw.line(
                screen,
                (193, 184, 142),
                (rect.x + 18, rect.y + 12),
                (rect.x + 15, rect.bottom - 10),
                2,
            )
            pygame.draw.line(
                screen,
                (193, 184, 142),
                (rect.x + 28, rect.y + 12),
                (rect.right - 11, rect.bottom - 9),
                2,
            )
        else:
            pygame.draw.rect(screen, (62, 69, 66), rect)
            pygame.draw.rect(screen, (131, 135, 117), rect, 2)
            pygame.draw.line(
                screen,
                (34, 41, 40),
                (rect.x + 6, rect.y + 8),
                (rect.right - 6, rect.bottom - 8),
                2,
            )
            pygame.draw.circle(
                screen,
                (190, 133, 63),
                rect.center,
                max(3, rect.height // 6),
            )

    @staticmethod
    def _draw_snake_tracks(screen, rect):
        track_color = (163, 128, 83)
        for index in range(3):
            y = rect.y + 5 + index * 9
            points = (
                (rect.x + 3, y + 3),
                (rect.x + 26, y),
                (rect.x + 52, y + 5),
                (rect.x + 78, y + 1),
                (rect.right - 4, y + 4),
            )
            pygame.draw.lines(
                screen,
                track_color,
                False,
                points,
                max(1, rect.height // 10),
            )
        for x in (rect.x + 8, rect.right - 15):
            pygame.draw.ellipse(
                screen,
                (143, 111, 73),
                (x, rect.y + 11, 8, 5),
            )

    @staticmethod
    def _draw_warning_sign(screen, rect, wood_color, board_color, mark_color):
        pygame.draw.rect(
            screen,
            (72, 57, 42),
            (rect.centerx - 3, rect.y + 25, 6, rect.height - 25),
        )
        board = pygame.Rect(rect.x + 2, rect.y + 2, rect.width - 4, 27)
        pygame.draw.rect(screen, wood_color, board)
        pygame.draw.rect(screen, board_color, board.inflate(-4, -4))
        pygame.draw.line(
            screen,
            mark_color,
            (board.x + 7, board.y + 10),
            (board.right - 7, board.y + 10),
            2,
        )
        pygame.draw.line(
            screen,
            mark_color,
            (board.centerx, board.y + 7),
            (board.centerx, board.bottom - 6),
            2,
        )
        pygame.draw.line(
            screen,
            mark_color,
            (board.x + 8, board.bottom - 6),
            (board.centerx, board.y + 8),
            2,
        )
        pygame.draw.line(
            screen,
            mark_color,
            (board.centerx, board.y + 8),
            (board.right - 8, board.bottom - 6),
            2,
        )

    @staticmethod
    def _draw_marked_tree(screen, rect):
        pygame.draw.ellipse(
            screen,
            (71, 79, 63),
            (rect.x + 4, rect.bottom - 18, rect.width - 8, 16),
        )
        pygame.draw.polygon(
            screen,
            (93, 79, 57),
            (
                (rect.x + 15, rect.bottom - 10),
                (rect.x + 18, rect.y + 32),
                (rect.x + 24, rect.y + 8),
                (rect.x + 31, rect.y + 31),
                (rect.right - 10, rect.bottom - 12),
            ),
        )
        pygame.draw.line(
            screen,
            (160, 143, 100),
            (rect.centerx, rect.y + 46),
            (rect.centerx, rect.y + 76),
            2,
        )
        pygame.draw.line(
            screen,
            (160, 143, 100),
            (rect.x + 16, rect.y + 61),
            (rect.centerx, rect.y + 48),
            2,
        )
        pygame.draw.line(
            screen,
            (160, 143, 100),
            (rect.centerx, rect.y + 48),
            (rect.right - 13, rect.y + 61),
            2,
        )

    @staticmethod
    def _draw_shipwreck(screen, rect):
        hull = (
            (rect.x + 8, rect.y + rect.height // 2),
            (rect.right - 8, rect.y + rect.height // 2),
            (rect.right - 34, rect.bottom - 10),
            (rect.x + 32, rect.bottom - 10),
        )
        pygame.draw.polygon(screen, (105, 67, 45), hull)
        pygame.draw.polygon(
            screen,
            (148, 101, 62),
            (
                (rect.x + 18, rect.y + rect.height // 2 + 8),
                (rect.right - 22, rect.y + rect.height // 2 + 8),
                (rect.right - 40, rect.bottom - 18),
                (rect.x + 39, rect.bottom - 18),
            ),
        )
        for y in range(rect.y + rect.height // 2 + 12, rect.bottom - 14, 14):
            pygame.draw.line(
                screen,
                (91, 62, 44),
                (rect.x + 38, y),
                (rect.right - 40, y),
                3,
            )
        mast_x = rect.centerx - 18
        pygame.draw.line(
            screen,
            (91, 63, 45),
            (mast_x, rect.y + 12),
            (mast_x + 9, rect.bottom - 14),
            7,
        )
        pygame.draw.polygon(
            screen,
            (191, 177, 139),
            [
                (mast_x + 10, rect.y + 26),
                (mast_x + 71, rect.y + 53),
                (mast_x + 11, rect.y + 67),
            ],
        )
        pygame.draw.polygon(
            screen,
            (124, 113, 91),
            [
                (mast_x + 17, rect.y + 42),
                (mast_x + 55, rect.y + 54),
                (mast_x + 19, rect.y + 58),
            ],
        )

    @staticmethod
    def _draw_debris(screen, rect, color):
        pygame.draw.line(
            screen,
            (77, 70, 59),
            rect.midleft,
            rect.midright,
            max(4, rect.height // 4),
        )
        pygame.draw.line(
            screen,
            color,
            (rect.x + rect.width // 4, rect.y + rect.height - 2),
            (rect.centerx, rect.y + 2),
            max(3, rect.height // 5),
        )
        pygame.draw.line(
            screen,
            color,
            (rect.centerx, rect.y + 3),
            (rect.right - 4, rect.bottom - 5),
            max(3, rect.height // 5),
        )

    @staticmethod
    def _draw_crate(screen, rect):
        pygame.draw.rect(screen, (104, 71, 47), rect)
        pygame.draw.rect(screen, (159, 112, 66), rect.inflate(-5, -5))
        pygame.draw.line(
            screen,
            (95, 62, 42),
            rect.topleft,
            rect.bottomright,
            3,
        )
        pygame.draw.line(
            screen,
            (95, 62, 42),
            rect.topright,
            rect.bottomleft,
            3,
        )

    @staticmethod
    def _draw_clue_book(screen, rect):
        pygame.draw.rect(screen, (91, 62, 46), rect)
        pygame.draw.rect(screen, (194, 170, 124), rect.inflate(-5, -5))
        pygame.draw.line(
            screen,
            (102, 78, 55),
            (rect.centerx, rect.y + 4),
            (rect.centerx, rect.bottom - 4),
            3,
        )
        pygame.draw.line(
            screen,
            (58, 91, 82),
            (rect.x + 13, rect.y + 12),
            (rect.x + 25, rect.y + 17),
            3,
        )

    @staticmethod
    def _draw_ruined_house(screen, rect):
        wall_rect = pygame.Rect(
            rect.x + 8,
            rect.y + 35,
            rect.width - 16,
            rect.height - 42,
        )
        pygame.draw.rect(screen, (62, 76, 62), wall_rect)
        pygame.draw.rect(screen, (127, 132, 105), wall_rect.inflate(-6, -5))
        pygame.draw.rect(
            screen,
            (164, 155, 117),
            (wall_rect.x + 3, wall_rect.y + 3, wall_rect.width - 6, 8),
        )
        for row in range(3):
            y = wall_rect.y + 18 + row * 20
            offset = 10 if row % 2 else 0
            for column in range(4):
                x = wall_rect.x + 10 + column * 36 + offset
                if x + 26 >= wall_rect.right:
                    continue
                pygame.draw.rect(
                    screen,
                    (139 + row * 3, 137 + column * 2, 108),
                    (x, y, 25, 13),
                )
                pygame.draw.line(
                    screen,
                    (100, 107, 86),
                    (x + 3, y + 3),
                    (x + 20, y + 3),
                    1,
                )
        roof_points = (
            (rect.x + 2, rect.y + 38),
            (rect.x + 28, rect.y + 17),
            (rect.centerx - 5, rect.y + 3),
            (rect.centerx + 22, rect.y + 16),
            (rect.right - 4, rect.y + 34),
            (rect.right - 8, rect.y + 45),
            (rect.centerx + 4, rect.y + 27),
            (rect.x + 22, rect.y + 46),
        )
        pygame.draw.polygon(screen, (68, 78, 60), roof_points)
        pygame.draw.polygon(
            screen,
            (104, 119, 84),
            (
                (rect.x + 12, rect.y + 35),
                (rect.x + 28, rect.y + 19),
                (rect.centerx, rect.y + 7),
                (rect.right - 27, rect.y + 20),
                (rect.right - 12, rect.y + 35),
                (rect.centerx, rect.y + 26),
            ),
        )
        for offset in (0, 1, 2):
            pygame.draw.line(
                screen,
                (79, 91, 67),
                (rect.x + 24 + offset * 8, rect.y + 34 + offset * 3),
                (rect.centerx - 5 + offset * 8, rect.y + 9 + offset * 5),
                3,
            )
        pygame.draw.rect(
            screen,
            (58, 60, 49),
            (rect.centerx - 19, rect.centery - 2, 38, rect.height // 2 + 5),
        )
        pygame.draw.rect(
            screen,
            (89, 74, 56),
            (rect.centerx - 15, rect.centery + 2, 30, rect.height // 2),
        )
        pygame.draw.rect(
            screen,
            (54, 80, 71),
            (rect.x + 20, rect.y + 53, 24, 21),
        )
        pygame.draw.rect(
            screen,
            (179, 173, 132),
            (rect.x + 18, rect.y + 51, 28, 4),
        )
        pygame.draw.line(
            screen,
            (75, 120, 71),
            (rect.x + 14, rect.y + 40),
            (rect.x + 22, rect.bottom - 5),
            4,
        )
        pygame.draw.ellipse(
            screen,
            (78, 138, 76),
            (rect.x + 11, rect.y + 54, 17, 15),
        )

    @staticmethod
    def _draw_hut(screen, rect):
        body = pygame.Rect(
            rect.x + 12,
            rect.y + 34,
            rect.width - 24,
            rect.height - 39,
        )
        pygame.draw.rect(screen, (101, 69, 48), body.inflate(4, 3))
        pygame.draw.rect(screen, (232, 199, 144), body)
        pygame.draw.rect(
            screen,
            (247, 220, 166),
            (body.x + 3, body.y + 3, body.width - 6, body.height - 6),
        )

        roof = (
            (rect.x + 2, rect.y + 37),
            (rect.x + 24, rect.y + 16),
            (rect.centerx, rect.y + 3),
            (rect.right - 23, rect.y + 17),
            (rect.right - 2, rect.y + 37),
            (rect.right - 11, rect.y + 42),
            (rect.centerx, rect.y + 23),
            (rect.x + 11, rect.y + 42),
        )
        pygame.draw.polygon(screen, (107, 65, 45), roof)
        pygame.draw.polygon(
            screen,
            (174, 100, 62),
            (
                (rect.x + 12, rect.y + 35),
                (rect.x + 28, rect.y + 19),
                (rect.centerx, rect.y + 7),
                (rect.right - 27, rect.y + 20),
                (rect.right - 12, rect.y + 35),
                (rect.centerx, rect.y + 26),
            ),
        )
        for index in range(5):
            x = rect.x + 26 + index * 14
            pygame.draw.line(
                screen,
                (206, 133, 79),
                (rect.centerx, rect.y + 8),
                (x, rect.y + 34),
                2,
            )
        pygame.draw.line(
            screen,
            (111, 69, 47),
            (rect.x + 8, rect.y + 37),
            (rect.right - 8, rect.y + 37),
            5,
        )

        door = pygame.Rect(
            rect.centerx - 11,
            rect.y + 54,
            22,
            rect.bottom - (rect.y + 54) - 5,
        )
        pygame.draw.ellipse(
            screen,
            (91, 61, 43),
            (door.x, door.y - 7, door.width, 16),
        )
        pygame.draw.rect(screen, (91, 61, 43), door)
        pygame.draw.circle(
            screen,
            (232, 187, 105),
            (door.right - 5, door.centery + 3),
            2,
        )

        window = pygame.Rect(rect.x + 19, rect.y + 48, 23, 21)
        pygame.draw.rect(screen, (101, 69, 47), window.inflate(4, 4))
        pygame.draw.rect(screen, (104, 174, 177), window)
        pygame.draw.line(
            screen,
            (244, 224, 172),
            window.midtop,
            window.midbottom,
            2,
        )
        pygame.draw.line(
            screen,
            (244, 224, 172),
            window.midleft,
            window.midright,
            2,
        )
        pygame.draw.rect(
            screen,
            (134, 83, 55),
            (window.x - 3, window.bottom + 2, window.width + 6, 5),
        )
        pygame.draw.circle(
            screen,
            (233, 150, 100),
            (window.x + 4, window.bottom - 1),
            3,
        )
        pygame.draw.circle(
            screen,
            (245, 204, 117),
            (window.centerx, window.bottom - 2),
            3,
        )

    @staticmethod
    def _draw_column(screen, rect):
        pygame.draw.ellipse(
            screen,
            (86, 97, 81),
            (rect.x + 2, rect.bottom - 20, rect.width - 4, 18),
        )
        pygame.draw.rect(
            screen,
            (145, 147, 120),
            (rect.x + 8, rect.y + 12, rect.width - 16, rect.height - 28),
        )
        pygame.draw.rect(
            screen,
            (170, 164, 129),
            (rect.x + 3, rect.y + 7, rect.width - 6, 14),
        )
        pygame.draw.rect(
            screen,
            (105, 116, 94),
            (rect.x, rect.bottom - 20, rect.width, 14),
        )

    @staticmethod
    def _draw_vines(screen, rect):
        for index in range(5):
            x = rect.x + 8 + index * max(1, rect.width // 5)
            pygame.draw.line(
                screen,
                (56, 112, 67),
                (x, rect.y),
                (x + (index % 2) * 9, rect.bottom),
                3,
            )
            pygame.draw.ellipse(
                screen,
                (77, 141, 77),
                (x - 4, rect.y + 11 + index * 4, 10, 7),
            )

    @staticmethod
    def _draw_ruins_marker(screen, rect):
        pygame.draw.rect(screen, (86, 94, 78), rect)
        pygame.draw.rect(
            screen,
            (151, 148, 119),
            rect.inflate(-8, -8),
        )
        center = rect.center
        pygame.draw.line(
            screen,
            (67, 103, 88),
            (center[0], rect.y + 15),
            (center[0], rect.bottom - 16),
            4,
        )
        pygame.draw.line(
            screen,
            (67, 103, 88),
            (rect.x + 24, center[1] + 8),
            (center[0], rect.y + 17),
            4,
        )
        pygame.draw.line(
            screen,
            (67, 103, 88),
            (center[0], rect.y + 17),
            (rect.right - 22, center[1] + 8),
            4,
        )

    @staticmethod
    def _draw_passage_arch(screen, rect):
        pygame.draw.rect(screen, (50, 59, 59), rect)
        pygame.draw.rect(
            screen,
            (103, 111, 101),
            (rect.x + 12, rect.y + 12, rect.width - 24, rect.height - 12),
        )
        pygame.draw.rect(
            screen,
            (37, 45, 48),
            (rect.x + rect.width // 3, rect.y + rect.height // 3,
             rect.width // 3, rect.height * 2 // 3),
        )
        pygame.draw.line(
            screen,
            (151, 139, 103),
            (rect.x + 12, rect.y + 14),
            (rect.right - 12, rect.y + 14),
            8,
        )

    @staticmethod
    def _draw_passage_rune(screen, rect):
        pygame.draw.rect(screen, (70, 78, 76), rect)
        pygame.draw.rect(screen, (116, 123, 108), rect.inflate(-8, -8))
        symbol = (202, 177, 105)
        center_x = rect.centerx
        pygame.draw.line(
            screen,
            symbol,
            (center_x, rect.y + 18),
            (center_x, rect.bottom - 16),
            4,
        )
        pygame.draw.line(
            screen,
            symbol,
            (rect.x + 22, rect.centery),
            (rect.right - 22, rect.centery),
            4,
        )
        pygame.draw.circle(screen, symbol, rect.center, 7, 3)

    @staticmethod
    def _draw_sealed_door(screen, rect, opened=False, elapsed=0.0):
        if opened:
            pygame.draw.rect(screen, (48, 56, 56), rect)
            inner = rect.inflate(-16, -12)
            pygame.draw.rect(screen, (20, 34, 42), inner)
            pulse = round((math.sin(elapsed * 2.6) + 1) * 14)
            pygame.draw.ellipse(
                screen,
                (76 + pulse, 162 + pulse, 174 + pulse // 2),
                inner.inflate(-18, -16),
            )
            pygame.draw.rect(screen, (88, 98, 91), (rect.x + 6, rect.y + 6, 22, rect.height - 12))
            pygame.draw.rect(screen, (88, 98, 91), (rect.right - 28, rect.y + 6, 22, rect.height - 12))
            return

        pygame.draw.rect(screen, (48, 56, 56), rect)
        pygame.draw.rect(screen, (88, 98, 91), rect.inflate(-10, -10))
        for y in range(rect.y + 22, rect.bottom - 10, 28):
            pygame.draw.line(
                screen,
                (54, 64, 62),
                (rect.x + 7, y),
                (rect.right - 7, y),
                3,
            )
        pygame.draw.circle(
            screen,
            (194, 157, 87),
            (rect.centerx, rect.centery),
            max(4, rect.width // 16),
        )

    def _draw_market_stall(self, screen, key, rect, layer=None):
        roof_color, accent_color = self.MARKET_STALLS[key]
        if layer not in ("counter", "base"):
            pygame.draw.rect(
                screen,
                (117, 81, 55),
                (rect.x + 10, rect.y + 38, rect.width - 20, 53),
            )
            pygame.draw.rect(
                screen,
                (235, 206, 154),
                (rect.x + 16, rect.y + 48, rect.width - 32, 43),
            )

            pygame.draw.rect(
                screen,
                roof_color,
                (rect.x + 4, rect.y + 27, rect.width - 8, 24),
            )
            stripe_width = (rect.width - 8) // 6
            for stripe_index in range(6):
                stripe_color = (
                    settings.HUD_PANEL_COLOR
                    if stripe_index % 2 == 0
                    else roof_color
                )
                stripe_x = rect.x + 4 + stripe_index * stripe_width
                pygame.draw.rect(
                    screen,
                    stripe_color,
                    (stripe_x, rect.y + 27, stripe_width, 24),
                )
                pygame.draw.polygon(
                    screen,
                    stripe_color,
                    [
                        (stripe_x, rect.y + 49),
                        (stripe_x + stripe_width - 1, rect.y + 49),
                        (stripe_x + stripe_width - 1, rect.y + 57),
                        (stripe_x + stripe_width // 2, rect.y + 52),
                        (stripe_x, rect.y + 57),
                    ],
                )

            sign_rect = pygame.Rect(rect.x + 20, rect.y + 3, rect.width - 40, 23)
            pygame.draw.rect(screen, (117, 81, 55), sign_rect.inflate(4, 4))
            sign_color = (
                (112, 62, 49)
                if self.marketplace_phase == "night"
                else (190, 132, 57)
                if self.marketplace_phase == "evening"
                else accent_color
            )
            sign_text_color = (
                (255, 232, 185)
                if self.marketplace_phase != "day"
                else settings.HUD_TEXT_COLOR
            )
            pygame.draw.rect(screen, sign_color, sign_rect)
            sign = self.sign_font.render(
                self.marketplace_sign_text(key),
                True,
                sign_text_color,
            )
            screen.blit(sign, sign.get_rect(center=sign_rect.center))

            lantern_rect = pygame.Rect(rect.right - 27, rect.y + 7, 11, 17)
            pygame.draw.rect(
                screen,
                (91, 66, 47),
                lantern_rect.inflate(4, 4),
                border_radius=2,
            )
            lantern_color = (
                (255, 204, 102)
                if self.marketplace_phase != "day"
                else (148, 112, 69)
            )
            pygame.draw.rect(screen, lantern_color, lantern_rect, border_radius=2)
            pygame.draw.rect(
                screen,
                (255, 241, 190),
                (lantern_rect.x + 3, lantern_rect.y + 3, 3, 7),
            )
            for post_x in (rect.x + 12, rect.right - 20):
                pygame.draw.rect(
                    screen,
                    (103, 68, 47),
                    (post_x, rect.y + 49, 8, 78),
                )
                pygame.draw.line(
                    screen,
                    (191, 139, 88),
                    (post_x + 2, rect.y + 54),
                    (post_x + 2, rect.y + 119),
                    2,
                )
            pygame.draw.line(
                screen,
                (246, 224, 181),
                (rect.x + 7, rect.y + 28),
                (rect.right - 7, rect.y + 28),
                2,
            )

        if layer not in ("back", "base"):
            pygame.draw.rect(
                screen,
                (127, 86, 56),
                (rect.x + 8, rect.y + 91, rect.width - 16, 20),
            )
            pygame.draw.rect(
                screen,
                accent_color,
                (rect.x + 16, rect.y + 95, rect.width - 32, 8),
            )
            counter = pygame.Rect(
                rect.x + 14,
                rect.y + 104,
                rect.width - 28,
                22,
            )
            pygame.draw.rect(screen, (117, 81, 55), counter)
            pygame.draw.rect(
                screen,
                (175, 121, 76),
                counter.inflate(-4, -5),
            )
            pygame.draw.circle(
                screen,
                (239, 211, 154),
                (rect.x + 39, rect.y + 99),
                5,
            )
            pygame.draw.circle(
                screen,
                (92, 151, 129),
                (rect.x + 39, rect.y + 97),
                3,
            )
            pygame.draw.rect(
                screen,
                (215, 164, 97),
                (rect.right - 49, rect.y + 94, 10, 7),
            )
            pygame.draw.rect(
                screen,
                (247, 220, 164),
                (rect.right - 47, rect.y + 91, 6, 4),
            )

        if layer in (None, "base"):
            pygame.draw.rect(
                screen,
                (117, 81, 55),
                (rect.x + 10, rect.y + 126, rect.width - 20, 16),
            )
            pygame.draw.line(
                screen,
                (186, 132, 82),
                (rect.x + 13, rect.y + 130),
                (rect.right - 13, rect.y + 130),
                2,
            )
            pygame.draw.rect(
                screen,
                (91, 62, 45),
                (rect.x + 14, rect.y + 141, rect.width - 28, 3),
            )
