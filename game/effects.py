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
        self.burst_particles = []
        self._burst_random = random.Random(73)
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

    def spawn_dig_burst(self, world_pos):
        """Emit short-lived sand/soil particles while digging."""
        for _ in range(5):
            angle = self._burst_random.uniform(-math.pi * 0.9, -math.pi * 0.1)
            speed = self._burst_random.uniform(28, 72)
            self.burst_particles.append(
                [
                    float(world_pos[0]),
                    float(world_pos[1]),
                    math.cos(angle) * speed,
                    math.sin(angle) * speed,
                    0.45,
                    0.45,
                    self._burst_random.choice(((214, 182, 126), (176, 141, 92))),
                    3,
                ]
            )

    def spawn_discovery_burst(self, world_pos):
        """Emit bright golden sparkles when a treasure is unearthed."""
        for idx in range(14):
            angle = idx * (math.tau / 14) + self._burst_random.uniform(-0.15, 0.15)
            speed = self._burst_random.uniform(42, 105)
            self.burst_particles.append(
                [
                    float(world_pos[0]),
                    float(world_pos[1] - 10),
                    math.cos(angle) * speed,
                    math.sin(angle) * speed - 22,
                    0.75,
                    0.75,
                    self._burst_random.choice(((255, 232, 134), (255, 248, 204), (124, 230, 198))),
                    3,
                ]
            )

    def update(self, delta_time):
        dt = max(0.0, delta_time)
        self.elapsed += dt
        alive = []
        for particle in self.burst_particles:
            particle[0] += particle[2] * dt
            particle[1] += particle[3] * dt
            particle[3] += 130 * dt
            particle[4] -= dt
            if particle[4] > 0:
                alive.append(particle)
        self.burst_particles = alive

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

        for px, py, _, _, life, max_life, color, size in self.burst_particles:
            screen_rect = camera.apply(pygame.Rect(round(px), round(py), size, size))
            if viewport.colliderect(screen_rect):
                pygame.draw.rect(screen, color, screen_rect)

    def draw_weather(self, screen, weather, enabled=True):
        """Draw diagonal coastal rain streaks and splashes during rain."""
        if not enabled or weather not in ("rain", "storm"):
            return

        width, height = screen.get_size()
        for idx in range(64):
            rx = (idx * 197 + round(self.elapsed * 210)) % (width + 80) - 40
            ry = (idx * 131 + round(self.elapsed * 540)) % (height + 40) - 20
            pygame.draw.line(
                screen,
                (176, 204, 228),
                (rx, ry),
                (rx - 6, ry + 15),
                1,
            )
            if idx % 5 == 0 and ry > height * 0.25:
                splash_x = (idx * 251 + round(self.elapsed * 18)) % width
                splash_y = (idx * 163) % height
                pulse = round((math.sin(self.elapsed * 10 + idx) + 1) * 2.5)
                if pulse > 1:
                    pygame.draw.ellipse(
                        screen,
                        (192, 218, 236),
                        (splash_x - pulse, splash_y - 1, pulse * 2, 3),
                        1,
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
