"""Tests for the optional pixel-art PNG loader."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import asset_loader


class AssetLoaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        root_patch = patch.object(
            asset_loader,
            "ASSET_ROOT",
            Path(self.tempdir.name),
        )
        root_patch.start()
        self.addCleanup(root_patch.stop)
        self.addCleanup(asset_loader.clear_png_cache)
        asset_loader.clear_png_cache()

    def _save_surface(self, filename, surface):
        image_path = Path(self.tempdir.name) / filename
        image_path.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(surface, image_path)
        return image_path

    def test_load_png_preserves_rgba_and_caches_source_surface(self):
        source = pygame.Surface((2, 1), pygame.SRCALPHA, 32)
        source.set_at((0, 0), (220, 40, 20, 255))
        source.set_at((1, 0), (5, 10, 15, 0))
        self._save_surface("furniture/bed.png", source)

        loaded = asset_loader.load_png("furniture/bed.png")

        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.get_at((0, 0)), (220, 40, 20, 255))
        self.assertEqual(loaded.get_at((1, 0)).a, 0)
        self.assertIs(loaded, asset_loader.load_png("furniture/bed.png"))

    def test_scaled_png_uses_nearest_neighbor_pixels_and_is_cached(self):
        source = pygame.Surface((2, 2), pygame.SRCALPHA, 32)
        source.set_at((0, 0), (240, 20, 20, 255))
        source.set_at((1, 0), (20, 240, 20, 255))
        source.set_at((0, 1), (20, 20, 240, 255))
        source.set_at((1, 1), (240, 240, 20, 255))
        self._save_surface("quadrants.png", source)

        scaled = asset_loader.load_png("quadrants.png", (4, 4))

        self.assertIsNotNone(scaled)
        self.assertEqual(scaled.get_at((0, 0)), (240, 20, 20, 255))
        self.assertEqual(scaled.get_at((3, 0)), (20, 240, 20, 255))
        self.assertEqual(scaled.get_at((0, 3)), (20, 20, 240, 255))
        self.assertEqual(scaled.get_at((3, 3)), (240, 240, 20, 255))
        self.assertIs(scaled, asset_loader.load_png("quadrants.png", (4, 4)))

    def test_highlight_png_keeps_bright_detail_and_caches_processed_surface(self):
        source = pygame.Surface((3, 1), pygame.SRCALPHA, 32)
        source.set_at((0, 0), (24, 114, 166, 255))
        source.set_at((1, 0), (100, 180, 190, 255))
        source.set_at((2, 0), (190, 220, 232, 255))
        self._save_surface("wave.png", source)

        highlights = asset_loader.load_highlight_png(
            "wave.png",
            (3, 1),
            color_floor=(80, 145, 160),
            opacity=128,
        )

        self.assertEqual(highlights.get_at((0, 0)).a, 0)
        self.assertGreater(highlights.get_at((1, 0)).a, 0)
        self.assertEqual(highlights.get_at((2, 0)).a, 128)
        self.assertIs(
            highlights,
            asset_loader.load_highlight_png(
                "wave.png",
                (3, 1),
                color_floor=(80, 145, 160),
                opacity=128,
            ),
        )

    def test_feathered_tile_softens_edges_and_caches_processed_surface(self):
        source = pygame.Surface((5, 5), pygame.SRCALPHA, 32)
        source.fill((120, 180, 80, 255))
        self._save_surface("terrain/grass.png", source)

        tile = asset_loader.load_feathered_tile(
            "terrain/grass.png",
            (10, 10),
            opacity=128,
            feather=2,
        )

        self.assertEqual(tile.get_at((0, 5)).a, 0)
        self.assertGreater(tile.get_at((2, 5)).a, 0)
        self.assertEqual(tile.get_at((5, 5)).a, 128)
        self.assertIs(
            tile,
            asset_loader.load_feathered_tile(
                "terrain/grass.png",
                (10, 10),
                opacity=128,
                feather=2,
            ),
        )

    def test_missing_optional_png_returns_none_until_cache_is_cleared(self):
        self.assertIsNone(asset_loader.load_png("late/bed.png"))

        source = pygame.Surface((1, 1), pygame.SRCALPHA, 32)
        source.fill((90, 70, 50, 255))
        self._save_surface("late/bed.png", source)
        self.assertIsNone(asset_loader.load_png("late/bed.png"))

        asset_loader.clear_png_cache()
        self.assertIsNotNone(asset_loader.load_png("late/bed.png"))

    def test_rejects_paths_outside_asset_root_and_invalid_sizes(self):
        with self.assertRaises(ValueError):
            asset_loader.load_png("../outside.png")
        with self.assertRaises(ValueError):
            asset_loader.load_png("inside.png", (0, 4))
        with self.assertRaises(ValueError):
            asset_loader.load_highlight_png("inside.png", (2, 2), opacity=256)
        with self.assertRaises(ValueError):
            asset_loader.load_feathered_tile("inside.png", (2, 2), feather=0)


if __name__ == "__main__":
    unittest.main()
