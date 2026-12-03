"""Lightweight floating particles and sparkles for the beach."""

import math
import random

import pygame

from game import settings


class EnvironmentEffects:
    """Keep a small deterministic set of particles in world coordinates."""

    def __init__(self, world_width, world_height, count=34, shoreline=None):
        randomizer = random.Random(18)
        self.particles = []
        for _ in range(count):
            x = randomizer.randrange(world_width)
            y = self._random_land_y(randomizer, world_height)
            if shoreline is not None:
                y = max(
                    y,
                    round(shoreline.coastline_y(x))
                    + settings.OCEAN_WAVE_RUNUP
                    + 20,
                )
                y = min(y, world_height - 1)
            self.particles.append(
                (
                    x,
                    y,
                    randomizer.random() * math.tau,
                    randomizer.choice((0.3, 0.5, 0.7)),
                )
            )
        self.elapsed = 0.0
        self._firefly_glow = pygame.Surface((17, 17), pygame.SRCALPHA)
        pygame.draw.circle(
            self._firefly_glow,
            (87, 220, 193, 24),
            (8, 8),
            8,
        )
        pygame.draw.circle(
            self._firefly_glow,
            (129, 249, 207, 48),
            (8, 8),
            4,
        )

    @staticmethod
    def _random_land_y(randomizer, world_height):
        if randomizer.random() < 0.58:
            return randomizer.randrange(
                settings.BEACH_OBJECT_MIN_Y,
                settings.BEACH_ZONE_BOTTOM,
            )
        return randomizer.randrange(
            settings.GRASS_FIELD_START_Y + 70,
            world_height,
        )

    def update(self, delta_time):
        self.elapsed += max(0, delta_time)

    def draw(self, screen, camera, enabled=True):
        if not enabled:
            return

        viewport = pygame.Rect(0, 0, *screen.get_size())
        for x, y, phase, speed in self.particles:
            bob = math.sin(self.elapsed * speed + phase) * 5
            screen_point = camera.apply(
                pygame.Rect(round(x), round(y + bob), 2, 2)
            ).center
            if not viewport.collidepoint(screen_point):
                continue

            brightness = (math.sin(self.elapsed * 2 + phase) + 1) / 2
            color = (
                248,
                225 + round(brightness * 25),
                157 + round(brightness * 50),
            )
            pygame.draw.rect(screen, color, (*screen_point, 2, 2))
            if brightness > 0.88:
                pygame.draw.line(
                    screen,
                    (255, 248, 211),
                    (screen_point[0] - 3, screen_point[1]),
                    (screen_point[0] + 4, screen_point[1]),
                )
                pygame.draw.line(
                    screen,
                    (255, 248, 211),
                    (screen_point[0], screen_point[1] - 3),
                    (screen_point[0], screen_point[1] + 4),
                )

    def draw_night_fireflies(self, screen, camera):
        """Add a few softly glowing insects to the darkened world."""
        viewport = pygame.Rect(0, 0, *screen.get_size())
        glow = pygame.transform.scale(
            self._firefly_glow,
            (
                max(1, round(17 * camera.zoom)),
                max(1, round(17 * camera.zoom)),
            ),
        )
        for x, y, phase, speed in self.particles:
            brightness = (
                math.sin(self.elapsed * (2.2 + speed) + phase) + 1
            ) / 2
            if brightness < 0.38:
                continue
            screen_point = camera.apply(
                pygame.Rect(round(x), round(y), 2, 2)
            ).center
            if not viewport.collidepoint(screen_point):
                continue
            glow_rect = glow.get_rect(center=screen_point)
            screen.blit(glow, glow_rect)
            pygame.draw.circle(
                screen,
                (169, 255, 216),
                screen_point,
                max(1, round(camera.zoom)),
            )
