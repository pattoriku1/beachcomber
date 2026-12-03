"""Irregular ocean coastline, moving surf, and water collision."""

import math
import random

import pygame

from game import settings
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

    def __init__(self, world_bounds):
        self.bounds = world_bounds.copy()
        self.collision_rects = self._create_collision_rects()
        self.ripples = self._create_ripples()
        self.foam_offsets = self._create_foam_offsets()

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
                randomizer.randint(-3, 5),
                randomizer.randint(-3, 3),
                randomizer.randint(3, 8),
                randomizer.randint(6, 14),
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
        self._draw_wet_sand(screen, camera, first_x, last_x, elapsed)
        self._draw_surf(screen, camera, first_x, last_x, elapsed)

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
                pygame.draw.ellipse(screen, color, foam)
            if index % 4 == 0 and surge > 0.45:
                trailing = camera.apply(
                    pygame.Rect(round(x + 4), round(edge_y - 8), 5, 2)
                )
                if trailing.colliderect(screen.get_rect()):
                    pygame.draw.ellipse(screen, (205, 235, 227), trailing)

    @staticmethod
    def _screen_points(camera, points):
        return tuple(
            (
                round((x - camera.offset.x) * camera.zoom),
                round((y - camera.offset.y) * camera.zoom),
            )
            for x, y in points
        )
