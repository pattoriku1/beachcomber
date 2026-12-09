"""Irregular ocean coastline, moving surf, and water collision."""

import math
import random

import pygame

from game import settings
from game.asset_loader import load_highlight_png, load_png
from game.locations import HIDDEN_LOCATIONS_BY_ID


def _mix_color(start, end, amount):
    return tuple(
        round(a + (b - a) * amount)
        for a, b in zip(start, end)
    )


class OceanShoreline:
    """Keep a broad ocean north of a naturally curved beach shoreline."""

    SEGMENT_WIDTH = 16
    COLLISION_STEP = 32
    WET_SAND_DEPTH = 44
    WATER_TILE_SIZE = (284, 288)
    WATER_TILE_SOURCE_SIZE = (142, 144)
    FOAM_TILE_SPACING = 220

    def __init__(self, world_bounds):
        self.bounds = world_bounds.copy()
        self.collision_rects = self._create_collision_rects()
        self.ripples = self._create_ripples()
        self.foam_offsets = self._create_foam_offsets()
        self._water_tile_variants = self._load_water_tile_variants()
        self._foam_sprite_variants = self._load_foam_sprite_variants()

    def _load_water_tile_variants(self):
        width, height = self.WATER_TILE_SIZE
        tile = load_highlight_png(
            "environment/water/open_water_tile.png",
            (
                max(1, round(width * settings.CAMERA_ZOOM_MAX)),
                max(1, round(height * settings.CAMERA_ZOOM_MAX)),
            ),
            color_floor=(65, 150, 170),
            opacity=110,
        )
        if tile is None:
            return ()
        return tuple(
            pygame.transform.flip(tile, flip_x, flip_y)
            for flip_x, flip_y in (
                (False, False),
                (True, False),
                (False, True),
                (True, True),
            )
        )

    def _load_foam_sprite_variants(self):
        source = load_highlight_png(
            "environment/water/surf_tile.png",
            self.WATER_TILE_SOURCE_SIZE,
            color_floor=(130, 165, 175),
            opacity=230,
        )
        if source is None:
            return ()
        band_specs = ((50, 38), (108, 36))
        variants = []
        for top, height in band_specs:
            crop = source.subsurface(
                pygame.Rect(0, top, source.get_width(), height)
            ).copy()
            scaled = pygame.transform.scale(
                crop,
                (
                    max(1, round(crop.get_width() * settings.CAMERA_ZOOM_MAX)),
                    max(1, round(crop.get_height() * settings.CAMERA_ZOOM_MAX)),
                ),
            )
            variants.extend(
                (scaled, pygame.transform.flip(scaled, True, False))
            )
        return tuple(variants)

    @staticmethod
    def coastline_y(x):
        """Return the curved beach edge below the ocean."""
        base_y = (
            settings.OCEAN_SHORELINE_Y
            + math.sin(x * 0.0026 + 0.7)
            * settings.OCEAN_SHORELINE_AMPLITUDE
            + math.sin(x * 0.0071 + 2.0)
            * settings.OCEAN_SHORELINE_DETAIL_AMPLITUDE
        )
        cove_x, _, cove_width, _ = HIDDEN_LOCATIONS_BY_ID[
            "forgotten_cove"
        ].bounds
        distance = abs(x - (cove_x + cove_width / 2)) / (cove_width / 2)
        if distance >= 1:
            return base_y
        inlet_depth = 130 * (1 + math.cos(math.pi * distance)) / 2
        return base_y + inlet_depth

    def _create_collision_rects(self):
        colliders = []
        for x in range(self.bounds.left, self.bounds.right, self.COLLISION_STEP):
            width = min(self.COLLISION_STEP, self.bounds.right - x)
            coast_y = round(
                max(
                    self.coastline_y(x),
                    self.coastline_y(x + width / 2),
                    self.coastline_y(x + width),
                )
                + settings.OCEAN_WAVE_RUNUP
                + 2
            )
            if coast_y > self.bounds.top:
                colliders.append(
                    pygame.Rect(
                        x,
                        self.bounds.top,
                        width,
                        coast_y - self.bounds.top,
                    )
                )
        return tuple(colliders)

    def _create_ripples(self):
        randomizer = random.Random(64)
        return tuple(
            (
                randomizer.uniform(0, self.bounds.width),
                randomizer.uniform(24, settings.OCEAN_SHORELINE_Y * 0.55),
                randomizer.uniform(11, 25),
                randomizer.uniform(15, 54),
                randomizer.random() * math.tau,
            )
            for _ in range(100)
        )

    @staticmethod
    def _create_foam_offsets():
        randomizer = random.Random(49)
        return tuple(
            (
                randomizer.randint(-5, 10),
                randomizer.randint(-4, 4),
                randomizer.randint(2, 9),
                randomizer.randint(4, 12),
                randomizer.choice(
                    ((226, 242, 231), (190, 224, 225), (236, 245, 231))
                ),
            )
            for _ in range(220)
        )

    def _wave_edge(self, x, elapsed):
        slow_swell = math.sin(elapsed * 0.72 - x * 0.0038 + 0.8)
        cross_swell = math.sin(elapsed * 0.43 - x * 0.0102 + 2.3) * 0.38
        fine_swell = math.sin(elapsed * 1.08 - x * 0.0019 + 3.7) * 0.16
        surge = (slow_swell + cross_swell + fine_swell) / 3.08 + 0.5
        surge = max(0.0, min(1.0, surge))
        return (
            self.coastline_y(x) + 2 + round(surge * settings.OCEAN_WAVE_RUNUP),
            surge,
        )

    def draw(self, screen, camera, elapsed):
        """Draw open water above the beach and its advancing surf edge."""
        self._draw_ocean(screen, camera)
        first_x = max(
            self.bounds.left,
            math.floor(camera.offset.x / self.SEGMENT_WIDTH)
            * self.SEGMENT_WIDTH
            - self.SEGMENT_WIDTH,
        )
        last_x = min(
            self.bounds.right,
            math.ceil(camera.offset.x + camera.visible_world_width)
            + self.SEGMENT_WIDTH,
        )
        self._draw_ocean_surface(screen, camera, elapsed)
        self._draw_ocean_tiles(screen, camera, elapsed)
        self._draw_wet_sand(screen, camera, first_x, last_x, elapsed)
        self._draw_surf(screen, camera, first_x, last_x, elapsed)

    def _draw_ocean_tiles(self, screen, camera, elapsed):
        if not self._water_tile_variants:
            return
        tile_width, tile_height = self.WATER_TILE_SIZE
        first_x = max(
            self.bounds.left,
            math.floor(camera.offset.x / tile_width) * tile_width
            - tile_width,
        )
        last_x = min(
            self.bounds.right,
            math.ceil(camera.offset.x + camera.visible_world_width)
            + tile_width,
        )
        first_y = max(
            self.bounds.top,
            math.floor(camera.offset.y / tile_height) * tile_height
            - tile_height,
        )
        last_view_y = min(
            self.bounds.bottom,
            math.ceil(camera.offset.y + camera.visible_world_height)
            + tile_height,
        )
        drift_x = round(math.sin(elapsed * 0.23) * 2)
        drift_y = round(math.cos(elapsed * 0.19) * 1)
        viewport = screen.get_rect()
        for tile_x in range(first_x, last_x, tile_width):
            coast_y = (
                self.coastline_y(tile_x + tile_width / 2)
                + settings.OCEAN_WAVE_RUNUP
            )
            tile_end_y = min(last_view_y, math.ceil(coast_y / tile_height) * tile_height)
            for tile_y in range(first_y, tile_end_y, tile_height):
                tile_rect = camera.apply(
                    pygame.Rect(tile_x, tile_y, tile_width, tile_height)
                ).move(drift_x, drift_y)
                if not tile_rect.colliderect(viewport):
                    continue
                seed = tile_x * 73856093 ^ tile_y * 19349663
                tile = self._water_tile_variants[seed % len(self._water_tile_variants)]
                screen.blit(tile, tile_rect.topleft)

    def _draw_ocean(self, screen, camera):
        viewport = screen.get_rect()
        first_x = max(
            self.bounds.left,
            math.floor(camera.offset.x / self.SEGMENT_WIDTH)
            * self.SEGMENT_WIDTH
            - self.SEGMENT_WIDTH,
        )
        last_x = min(
            self.bounds.right,
            math.ceil(camera.offset.x + camera.visible_world_width)
            + self.SEGMENT_WIDTH,
        )
        coast_points = [
            (min(x, last_x), self.coastline_y(min(x, last_x)))
            for x in range(
                first_x,
                last_x + self.SEGMENT_WIDTH,
                self.SEGMENT_WIDTH,
            )
        ]
        ocean_points = coast_points + [
            (min(last_x, self.bounds.right), self.bounds.top),
            (first_x, self.bounds.top),
        ]
        points = self._screen_points(camera, ocean_points)
        if pygame.Rect(
            min(point[0] for point in points),
            min(point[1] for point in points),
            max(point[0] for point in points) - min(point[0] for point in points) + 1,
            max(point[1] for point in points) - min(point[1] for point in points) + 1,
        ).colliderect(viewport):
            pygame.draw.polygon(screen, settings.OCEAN_COLOR, points)

    def _draw_ocean_surface(self, screen, camera, elapsed):
        viewport = screen.get_rect()
        first_x = max(
            self.bounds.left,
            math.floor(camera.offset.x / self.SEGMENT_WIDTH)
            * self.SEGMENT_WIDTH
            - self.SEGMENT_WIDTH,
        )
        last_x = min(
            self.bounds.right,
            math.ceil(camera.offset.x + camera.visible_world_width)
            + self.SEGMENT_WIDTH,
        )
        mid_depth_points = []
        deep_depth_points = []
        for x in range(first_x, last_x + self.SEGMENT_WIDTH, self.SEGMENT_WIDTH):
            x = min(x, self.bounds.right)
            coast_y = self.coastline_y(x)
            wave = math.sin(elapsed * 0.34 - x * 0.004) * 7
            mid_depth_points.append((x, max(0, coast_y - 115 + wave)))
            deep_depth_points.append((x, max(0, coast_y - 245 + wave * 1.4)))

        ocean_top = ((first_x, 0), (last_x, 0))
        deep_points = deep_depth_points + list(reversed(ocean_top))
        pygame.draw.polygon(
            screen,
            (42, 112, 137),
            self._screen_points(camera, deep_points),
        )
        mid_points = (
            mid_depth_points
            + list(reversed(deep_depth_points))
        )
        pygame.draw.polygon(
            screen,
            (59, 145, 161),
            self._screen_points(camera, mid_points),
        )

        for ripple_index, (offset, depth, speed, length, phase) in enumerate(self.ripples):
            ripple_x = (offset + elapsed * speed) % max(
                1,
                self.bounds.width - round(length),
            )
            ripple_y = (
                self.coastline_y(ripple_x)
                - depth
                + math.sin(elapsed * 1.1 + phase) * 5
            )
            rect = camera.apply(
                pygame.Rect(
                    round(ripple_x),
                    round(ripple_y),
                    round(length),
                    3,
                )
            )
            if rect.colliderect(viewport):
                color = (
                    (112, 190, 195)
                    if ripple_index % 3
                    else (91, 174, 190)
                )
                pygame.draw.ellipse(screen, color, rect)

    def _draw_wet_sand(self, screen, camera, first_x, last_x, elapsed):
        dry_sand = settings.SAND_COLOR
        wet_sand = (183, 166, 137)
        for x in range(first_x, last_x, self.SEGMENT_WIDTH):
            next_x = min(x + self.SEGMENT_WIDTH, self.bounds.right)
            center_x = x + (next_x - x) / 2
            edge_y, surge = self._wave_edge(center_x, elapsed)
            band_top = round(edge_y)
            for layer in range(5):
                top = band_top + round(self.WET_SAND_DEPTH * layer / 5)
                bottom = band_top + round(self.WET_SAND_DEPTH * (layer + 1) / 5)
                amount = (1 - (layer + 0.5) / 5) * (0.12 + surge * 0.42)
                rect = camera.apply(
                    pygame.Rect(x, top, max(1, next_x - x), max(1, bottom - top))
                )
                if rect.colliderect(screen.get_rect()):
                    pygame.draw.rect(
                        screen,
                        _mix_color(dry_sand, wet_sand, amount),
                        rect,
                    )

    def _draw_surf(self, screen, camera, first_x, last_x, elapsed):
        edge_points = []
        coast_points = []
        for x in range(first_x, last_x + self.SEGMENT_WIDTH, self.SEGMENT_WIDTH):
            x = min(x, self.bounds.right)
            edge_y, _ = self._wave_edge(x, elapsed)
            edge_points.append((x, edge_y))
            coast_points.append((x, self.coastline_y(x)))

        surf_points = edge_points + list(reversed(coast_points))
        pygame.draw.polygon(
            screen,
            settings.SHALLOW_WATER_COLOR,
            self._screen_points(camera, surf_points),
        )

        for index, (x, offsets) in enumerate(
            zip(
                range(first_x, last_x + self.SEGMENT_WIDTH, self.SEGMENT_WIDTH),
                self.foam_offsets,
            )
        ):
            x = min(x, self.bounds.right)
            edge_y, surge = self._wave_edge(x, elapsed)
            x_offset, y_offset, foam_width, foam_height, color = offsets
            foam = camera.apply(
                pygame.Rect(
                    round(x + x_offset),
                    round(edge_y + y_offset),
                    foam_width,
                    foam_height,
                )
            )
            if foam.colliderect(screen.get_rect()):
                foam_band = pygame.Rect(
                    foam.x + round(foam.width * 0.15),
                    foam.centery,
                    max(1, round(foam.width * 0.7)),
                    max(1, round(foam.height * 0.35)),
                )
                pygame.draw.rect(screen, color, foam_band)
                if foam.width >= 5:
                    fleck_x = foam.left if index % 2 else foam.right - 2
                    fleck = pygame.Rect(
                        fleck_x,
                        foam.y + (1 if index % 3 else 0),
                        max(1, foam.width // 3),
                        max(1, foam.height // 3),
                    )
                    pygame.draw.rect(screen, (241, 248, 235), fleck)
            if index % 4 == 0 and surge > 0.45:
                trailing = camera.apply(
                    pygame.Rect(round(x + 4), round(edge_y - 8), 5, 2)
                )
                if trailing.colliderect(screen.get_rect()):
                    pygame.draw.ellipse(screen, (205, 235, 227), trailing)

        self._draw_foam_sprites(screen, camera, elapsed)

    def _draw_foam_sprites(self, screen, camera, elapsed):
        if not self._foam_sprite_variants:
            return
        first_x = (
            math.floor(camera.offset.x / self.FOAM_TILE_SPACING)
            * self.FOAM_TILE_SPACING
            - self.FOAM_TILE_SPACING
        )
        last_x = min(
            self.bounds.right,
            math.ceil(camera.offset.x + camera.visible_world_width)
            + self.FOAM_TILE_SPACING,
        )
        viewport = screen.get_rect()
        for tile_x in range(first_x, last_x, self.FOAM_TILE_SPACING):
            center_x = tile_x + self.WATER_TILE_SOURCE_SIZE[0] / 2
            edge_y, _ = self._wave_edge(center_x, elapsed)
            animation_phase = elapsed * 0.45 + tile_x * 0.008
            frame_index = (int(elapsed * 0.45) + tile_x // self.FOAM_TILE_SPACING) & 1
            sprite_index = frame_index * 2 + (tile_x // self.FOAM_TILE_SPACING & 1)
            sprite = self._foam_sprite_variants[sprite_index]
            world_height = round(
                sprite.get_height() / camera.zoom
            )
            float_offset = round(math.sin(animation_phase) * 2)
            top = round(edge_y - world_height * (0.72 if frame_index == 0 else 0.18) + float_offset)
            foam_rect = camera.apply(
                pygame.Rect(
                    tile_x,
                    top,
                    self.WATER_TILE_SOURCE_SIZE[0],
                    world_height,
                )
            )
            if foam_rect.colliderect(viewport):
                screen.blit(sprite, foam_rect.topleft)

    @staticmethod
    def _screen_points(camera, points):
        return tuple(
            (
                round((x - camera.offset.x) * camera.zoom),
                round((y - camera.offset.y) * camera.zoom),
            )
            for x, y in points
        )
