"""Tests for collectible treasure icons and collection-index presentation."""

import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.collection import CollectionBook
from game.hud import collection_entry_rects, draw_collection_index
from game.treasure import (
    CarriedTreasure,
    TREASURE_CATALOG,
    TREASURE_CONDITIONS,
)
from game.treasure_art import ICON_SIZE, draw_treasure_icon


class RecordingFont:
    def __init__(self, size, rendered_text):
        self.font = pygame.font.Font(None, size)
        self.rendered_text = rendered_text

    def render(self, text, *args):
        self.rendered_text.append(text)
        return self.font.render(text, *args)

    def __getattr__(self, name):
        return getattr(self.font, name)


class TreasureArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def render_icon(self, item_index, discovered=True):
        surface = pygame.Surface(
            (ICON_SIZE, ICON_SIZE),
            pygame.SRCALPHA,
        )
        draw_treasure_icon(
            surface,
            item_index,
            (ICON_SIZE // 2, ICON_SIZE // 2),
            size=ICON_SIZE,
            discovered=discovered,
        )
        return surface

    def test_every_catalog_item_has_its_own_visible_icon(self):
        rendered_icons = [
            self.render_icon(item.index)
            for item in TREASURE_CATALOG
        ]
        signatures = [
            pygame.image.tobytes(icon, "RGBA")
            for icon in rendered_icons
        ]

        self.assertEqual(len(signatures), len(TREASURE_CATALOG))
        self.assertEqual(len(set(signatures)), len(TREASURE_CATALOG))
        for icon in rendered_icons:
            self.assertTrue(
                any(icon.get_at((x, y)).a for x in range(ICON_SIZE)
                    for y in range(ICON_SIZE))
            )

    def test_undiscovered_icons_use_one_mystery_image(self):
        mystery_signatures = {
            pygame.image.tobytes(
                self.render_icon(item.index, discovered=False),
                "RGBA",
            )
            for item in TREASURE_CATALOG
        }

        self.assertEqual(len(mystery_signatures), 1)

    def test_story_artifact_icons_have_a_distinct_frame(self):
        ordinary = self.render_icon(TREASURE_CATALOG[0].index)
        artifact = self.render_icon(TREASURE_CATALOG[20].index)

        self.assertNotEqual(
            ordinary.get_at((1, 1)),
            artifact.get_at((1, 1)),
        )
        self.assertEqual(
            artifact.get_at((1, 1))[:3],
            (249, 216, 139),
        )

    def test_collection_layout_fits_all_catalog_entries(self):
        list_panel = pygame.Rect(78, 126, 512, 470)
        entry_rects = collection_entry_rects()
        self.assertEqual(len(entry_rects), len(TREASURE_CATALOG))
        self.assertTrue(
            all(list_panel.contains(rect) for rect in entry_rects)
        )

        small_font = pygame.font.Font(None, 23)
        for item, rect in zip(TREASURE_CATALOG, entry_rects):
            label = f"{item.index:02d}. {item.name}"
            self.assertLessEqual(
                small_font.size(label)[0],
                rect.width - 44,
            )

    def test_undiscovered_entry_hides_its_name_and_details(self):
        with tempfile.TemporaryDirectory() as folder:
            collection = CollectionBook(
                os.path.join(folder, "collection.json")
            )
            rendered_text = []
            screen = pygame.Surface(
                (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
            )
            draw_collection_index(
                screen,
                RecordingFont(28, rendered_text),
                RecordingFont(23, rendered_text),
                RecordingFont(42, rendered_text),
                collection,
                21,
            )

        artifact = TREASURE_CATALOG[20]
        self.assertIn("???", rendered_text)
        self.assertNotIn(artifact.name, rendered_text)
        self.assertNotIn(f"Rarity: {artifact.rarity}", rendered_text)
        self.assertNotIn(artifact.description, rendered_text)

    def test_discovered_artifact_shows_rarity_condition_and_quantity(self):
        with tempfile.TemporaryDirectory() as folder:
            collection = CollectionBook(
                os.path.join(folder, "collection.json")
            )
            artifact = TREASURE_CATALOG[20]
            condition = TREASURE_CONDITIONS[0]
            collection.record(
                CarriedTreasure(artifact, condition, 0)
            )
            rendered_text = []
            screen = pygame.Surface(
                (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
            )
            draw_collection_index(
                screen,
                RecordingFont(28, rendered_text),
                RecordingFont(23, rendered_text),
                RecordingFont(42, rendered_text),
                collection,
                artifact.index,
            )

        self.assertIn(artifact.name, rendered_text)
        self.assertIn(f"Rarity: {artifact.rarity}", rendered_text)
        self.assertIn("STORY ARTIFACT", rendered_text)
        self.assertIn("Quantity collected: 1", rendered_text)
        self.assertIn(f"{condition}: 1", rendered_text)


if __name__ == "__main__":
    unittest.main()
