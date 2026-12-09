"""Procedural river water, banks, bridge, and river-edge details."""

import math
import random

import pygame

from game import settings
from game.asset_loader import load_highlight_png, load_png


class Riverbank:
    """A walkable river crossing with collidable deep water."""

    HALF_WIDTH = 48
    BANK_WIDTH = 28
    COLLISION_STEP = 32

    def __init__(self, world_bounds):
        self.bounds = world_bounds.copy()
        self.end_x = self.bounds.right
        bridge_x = min(self.bounds.centerx, self.end_x - 280)
        bridge_center_y = round(self.center_y(bridge_x))
        self.bridge_rect = pygame.Rect(
            bridge_x - 54,
            bridge_center_y - 86,
            108,
            172,
        )
        bridge_sprite = load_png("environment/structures/bridge_supplied.png")
        self._bridge_sprite = (
            pygame.transform.scale(bridge_sprite, self.bridge_rect.size)
            if bridge_sprite is not None
            else None
        )
        self._bridge_render_sprite = (
            pygame.transform.scale(
                self._bridge_sprite,
                (
                    max(1, round(self.bridge_rect.width * settings.CAMERA_ZOOM_MAX)),
                    max(1, round(self.bridge_rect.height * settings.CAMERA_ZOOM_MAX)),
                ),
            )
            if self._bridge_sprite is not None
            else None
        )
        water_tile = load_highlight_png(
            "environment/water/open_water_tile.png",
            (
                max(1, round(self.COLLISION_STEP * settings.CAMERA_ZOOM_MAX)),
                max(1, round(16 * settings.CAMERA_ZOOM_MAX)),
            ),
            color_floor=(55, 140, 165),
            opacity=155,
        )
        self._water_detail_tiles = (
            tuple(
                pygame.transform.flip(water_tile, flip_x, flip_y)
                for flip_x, flip_y in (
                    (False, False),
                    (True, False),
                    (False, True),
                    (True, True),
                )
            )
            if water_tile is not None
            else ()
        )
        bridge_clear_left = (
            self.bridge_rect.left - settings.PLAYER_COLLISION_WIDTH / 2
        )
        bridge_clear_right = (
            self.bridge_rect.right + settings.PLAYER_COLLISION_WIDTH / 2
        )
        collisions = []
        for x in range(
            self.bounds.left,
            self.end_x,
            self.COLLISION_STEP,
        ):
            width = min(self.COLLISION_STEP, self.end_x - x)
            center_x = x + width / 2
            if bridge_clear_left <= center_x <= bridge_clear_right:
                continue
            segment = pygame.Rect(
                x,
                round(self.center_y(x + self.COLLISION_STEP / 2))
                - self.HALF_WIDTH,
                width,
                self.HALF_WIDTH * 2,
            )
            collisions.append(segment)
        self.collision_rects = tuple(collisions)
        self.avoidance_rects = tuple(
            pygame.Rect(
                x,
                round(self.center_y(x + self.COLLISION_STEP / 2)) - 112,
                min(self.COLLISION_STEP + 2, self.end_x - x),
                224,
            )
            for x in range(0, self.end_x, self.COLLISION_STEP)
        ) + (self.bridge_rect.inflate(48, 34),)
        self.decorations = self._create_decorations()

    @staticmethod
    def center_y(x):
        return (
            settings.RIVER_BASE_Y
            + math.sin(x * 0.0024 + 0.9) * 55
            + math.sin(x * 0.0061 + 2.3) * 20
        )

    def blocks_world_object(self, rect):
        return any(rect.colliderect(area) for area in self.avoidance_rects)

    def river_wildlife_areas(self):
        areas = []
        for x in (round(self.end_x * 0.22), round(self.end_x * 0.68)):
            center = round(self.center_y(x))
            areas.extend(
                (
                    pygame.Rect(x, center - 116, 340, 48),
                    pygame.Rect(x, center + 68, 340, 48),
                )
            )
        return tuple(area.clip(self.bounds) for area in areas)

    def _create_decorations(self):
        randomizer = random.Random(115)
        decorations = []
        for x in range(42, self.end_x - 20, 78):
            if abs(x - self.bridge_rect.centerx) < 110:
                continue
            side = randomizer.choice((-1, 1))
            kind = randomizer.choice(("rock", "reed", "pebbles"))
            offset = randomizer.randint(8, self.BANK_WIDTH + 18)
            decorations.append(
                (
                    x,
                    round(self.center_y(x))
                    + side * (self.HALF_WIDTH + offset),
                    kind,
                    randomizer.random() * math.tau,
                )
            )
        return tuple(decorations)

    def draw(self, screen, camera, elapsed):
        """Draw curved sandy edges, moving water highlights, and a bridge."""
        viewport = screen.get_rect()
        first_x = max(
            self.bounds.left,
            math.floor(camera.offset.x / self.COLLISION_STEP)
            * self.COLLISION_STEP
            - self.COLLISION_STEP,
        )
        last_x = min(
            self.end_x,
            math.ceil(camera.offset.x + camera.visible_world_width)
            + self.COLLISION_STEP,
        )
        for x in range(first_x, last_x, self.COLLISION_STEP):
            end_x = min(x + self.COLLISION_STEP, self.end_x)
            center_a = self.center_y(x)
            center_b = self.center_y(end_x)
            if not camera.apply(
                pygame.Rect(
                    x,
                    round(
                        min(center_a, center_b)
                        - self.HALF_WIDTH
                        - self.BANK_WIDTH
                    ),
                    max(1, end_x - x),
                    self.HALF_WIDTH * 2 + self.BANK_WIDTH * 2,
                )
            ).colliderect(viewport):
                continue

            self._draw_bank_segment(
                screen,
                camera,
                x,
                end_x,
                center_a,
                center_b,
            )
            self._draw_water_segment(
                screen,
                camera,
                x,
                end_x,
                center_a,
                center_b,
                elapsed,
            )

        self._draw_decorations(screen, camera, elapsed)
        self._draw_bridge(screen, camera)

    def _draw_bank_segment(self, screen, camera, x, end_x, center_a, center_b):
        for side in (-1, 1):
            inner = self.HALF_WIDTH
            outer = self.HALF_WIDTH + self.BANK_WIDTH
            polygon = (
                (x, center_a + side * inner),
                (end_x, center_b + side * inner),
                (end_x, center_b + side * outer),
                (x, center_a + side * outer),
            )
            pygame.draw.polygon(
                screen,
                (224, 199, 151),
                self._screen_points(camera, polygon),
            )
            bank_edge = (
                (x, center_a + side * (inner + 2)),
                (end_x, center_b + side * (inner + 2)),
            )
            pygame.draw.line(
                screen,
                (194, 179, 143),
                *self._screen_points(camera, bank_edge),
                max(1, round(2 * camera.zoom)),
            )

    def _draw_water_segment(
        self,
        screen,
        camera,
        x,
        end_x,
        center_a,
        center_b,
        elapsed,
    ):
        water = (
            (x, center_a - self.HALF_WIDTH),
            (end_x, center_b - self.HALF_WIDTH),
            (end_x, center_b + self.HALF_WIDTH),
            (x, center_a + self.HALF_WIDTH),
        )
        tide = (math.sin(elapsed * 1.4 + x * 0.008) + 1) / 2
        water_color = (
            61,
            145 + round(tide * 17),
            172 + round(tide * 13),
        )
        pygame.draw.polygon(
            screen,
            water_color,
            self._screen_points(camera, water),
        )

        segment_index = x // self.COLLISION_STEP
        if self._water_detail_tiles and segment_index % 3 == 1:
            ripple_offset = round(math.sin(elapsed * 0.8 + x * 0.013) * 3)
            detail_rect = camera.apply(
                pygame.Rect(
                    x + (end_x - x - 28) // 2,
                    round((center_a + center_b) / 2 - 7 + ripple_offset),
                    min(28, end_x - x),
                    16,
                )
            )
            tile = self._water_detail_tiles[segment_index & 3]
            screen.blit(tile, detail_rect.topleft)

        if int((x + elapsed * 48) // 110) % 2:
            reflection_x = x + 7 + round((elapsed * 48) % max(1, end_x - x))
            reflection_y = center_a + math.sin(elapsed * 2.1 + x * 0.02) * 17
            reflection = camera.apply(
                pygame.Rect(round(reflection_x), round(reflection_y), 18, 2)
            )
            pygame.draw.line(
                screen,
                (172, 224, 218),
                reflection.midleft,
                reflection.midright,
                max(1, round(camera.zoom * 2)),
            )

    @staticmethod
    def _screen_points(camera, points):
        return tuple(
            (
                round((x - camera.offset.x) * camera.zoom),
                round((y - camera.offset.y) * camera.zoom),
            )
            for x, y in points
        )

    def _draw_decorations(self, screen, camera, elapsed):
        for x, y, kind, phase in self.decorations:
            rect = camera.apply(pygame.Rect(x - 6, y - 6, 12, 12))
            if not rect.colliderect(screen.get_rect()):
                continue
            if kind == "reed":
                sway = round(math.sin(elapsed * 1.7 + phase) * 2 * camera.zoom)
                base = (rect.centerx, rect.bottom)
                for stem in (-3, 0, 3):
                    pygame.draw.line(
                        screen,
                        (77, 132, 91),
                        base,
                        (rect.centerx + stem + sway, rect.y),
                        max(1, round(camera.zoom)),
                    )
            elif kind == "rock":
                pygame.draw.ellipse(screen, (135, 139, 127), rect)
                pygame.draw.ellipse(
                    screen,
                    (177, 174, 150),
                    pygame.Rect(
                        rect.x + 2,
                        rect.y + 1,
                        max(1, rect.width // 2),
                        max(1, rect.height // 2),
                    ),
                )
            else:
                for pebble_x in (rect.x, rect.centerx, rect.right - 2):
                    pygame.draw.ellipse(
                        screen,
                        (155, 151, 132),
                        (
                            pebble_x,
                            rect.centery,
                            max(2, round(3 * camera.zoom)),
                            max(2, round(2 * camera.zoom)),
                        ),
                    )

    def _draw_bridge(self, screen, camera):
        bridge = camera.apply(self.bridge_rect)
        if not bridge.colliderect(screen.get_rect()):
            return
        if self._bridge_sprite is not None:
            sprite = self._bridge_render_sprite
            if sprite.get_size() != bridge.size:
                sprite = pygame.transform.scale(self._bridge_sprite, bridge.size)
            screen.blit(sprite, bridge.topleft)
            return
        pygame.draw.rect(screen, (91, 69, 49), bridge.inflate(6, 4))
        pygame.draw.rect(screen, (157, 112, 72), bridge)
        plank_step = max(5, round(13 * camera.zoom))
        for plank_y in range(bridge.y + 6, bridge.bottom, plank_step):
            pygame.draw.line(
                screen,
                (113, 80, 55),
                (bridge.x + 3, plank_y),
                (bridge.right - 3, plank_y),
                max(1, round(camera.zoom)),
            )
        for rail_x in (bridge.x + 4, bridge.right - 7):
            pygame.draw.line(
                screen,
                (105, 75, 53),
                (rail_x, bridge.y + 3),
                (rail_x, bridge.bottom - 3),
                max(2, round(4 * camera.zoom)),
            )
            post_step = max(8, round(30 * camera.zoom))
            for post_y in range(
                bridge.y + 8,
                bridge.bottom - 4,
                post_step,
            ):
                pygame.draw.rect(
                    screen,
                    (181, 133, 87),
                    (
                        rail_x - 2,
                        post_y,
                        max(3, round(5 * camera.zoom)),
                        max(3, round(5 * camera.zoom)),
                    ),
                )
