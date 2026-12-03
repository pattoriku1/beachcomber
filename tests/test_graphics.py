"""Focused presentation checks for the beach palette and shell cursor."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.camera import Camera
from game.effects import EnvironmentEffects
from game.shoreline import OceanShoreline
from game.ui import draw_beach_cursor


class BeachGraphicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_shell_cursor_is_visible_and_changes_when_pressed(self):
        normal = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        pressed = pygame.Surface(normal.get_size(), pygame.SRCALPHA)

        draw_beach_cursor(normal, (20, 30), elapsed=0.25)
        draw_beach_cursor(pressed, (20, 30), elapsed=0.25, pressed=True)

        self.assertNotEqual(
            pygame.image.tobytes(normal, "RGBA"),
            pygame.image.tobytes(pressed, "RGBA"),
        )
        visible_colors = {
            normal.get_at((x, y))[:3]
            for x in range(20, 42)
            for y in range(30, 55)
        }
        self.assertIn((255, 242, 207), visible_colors)
        self.assertIn((239, 177, 127), visible_colors)
        self.assertIn((105, 189, 176), visible_colors)

    def test_night_fireflies_remain_visible_over_the_darkened_world(self):
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        screen.fill((7, 12, 24))
        effects = EnvironmentEffects(100, 100, count=0)
        effects.particles = [(50, 50, 1.57, 0.5)]
        effects.draw_night_fireflies(screen, Camera())

        self.assertEqual(screen.get_at((71, 71))[:3], (169, 255, 216))

    def test_ocean_color_transitions_from_deep_water_to_shore(self):
        bounds = pygame.Rect(
            0,
            0,
            settings.WORLD_WIDTH,
            settings.WORLD_HEIGHT,
        )
        shoreline = OceanShoreline(bounds)
        camera = Camera()
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )

        shoreline.draw(screen, camera, elapsed=0.0)
        coast_y = shoreline.coastline_y(500)
        deep = screen.get_at((700, 80))[:3]
        mid = screen.get_at((700, round((coast_y - 170) * camera.zoom)))[:3]
        shallow = screen.get_at(
            (700, round((coast_y - 35) * camera.zoom))
        )[:3]

        self.assertNotEqual(deep, mid)
        self.assertNotEqual(mid, shallow)
