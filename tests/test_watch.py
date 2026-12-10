"""Tests for the buried watch, detector signal, and time-display unlock."""

import json
import os
import random
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.audio import AudioManager
from game.collection import CollectionBook
from game.day_night import DayNightCycle
from game.hud import draw_collection_index, draw_game_hud
from game.player import Player
from game.treasure import (
    CarriedTreasure,
    Treasure,
    TreasureField,
    WATCH_SPAWN_PROBABILITY,
    WATCH_TREASURE,
    WATCH_TREASURE_INDEX,
)
from game.upgrades import UpgradeManager


class WatchDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_watch_is_detectable_and_retrievable_with_the_shovel(self):
        field = TreasureField(
            0,
            Player().rect,
            pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT),
        )
        buried_watch = Treasure(
            pygame.Vector2(500, 700),
            WATCH_TREASURE,
            "Working",
            24,
        )
        field.treasures.append(buried_watch)

        self.assertEqual(field.nearest_treasure((470, 700)), buried_watch)
        self.assertEqual(field.watch_distance((470, 700)), 30)
        self.assertGreater(field.signal_strength((470, 700)), 0)
        self.assertIsNone(field.dig((440, 700)))
        self.assertEqual(field.dig((470, 700)), buried_watch)
        self.assertIsNone(field.watch_distance((470, 700)))

    def test_watch_uses_a_rare_spawn_chance_and_spawns_are_spaced(self):
        self.assertAlmostEqual(WATCH_SPAWN_PROBABILITY, 0.04)
        previous_random_state = random.getstate()
        try:
            random.seed(413)
            field = TreasureField(
                settings.TREASURE_COUNT,
                Player().rect,
                pygame.Rect(
                    0,
                    0,
                    settings.WORLD_WIDTH,
                    settings.WORLD_HEIGHT,
                ),
            )
        finally:
            random.setstate(previous_random_state)

        for index, treasure in enumerate(field.treasures):
            for other in field.treasures[index + 1:]:
                self.assertGreaterEqual(
                    treasure.position.distance_to(other.position),
                    settings.TREASURE_MIN_SPACING,
                )

    def test_detector_uses_a_distinct_watch_signal(self):
        sound_name, _, _ = AudioManager._detector_beep(
            200,
            settings.DETECTOR_RANGE,
            watch_nearby=True,
        )
        self.assertEqual(sound_name, "detector_watch")
        self.assertIn("detector_watch", AudioManager.SOUND_FILES)

    def test_detector_emits_distorted_signal_at_the_sealed_passage(self):
        sound_name, interval, volume = AudioManager._detector_beep(
            None,
            settings.DETECTOR_RANGE,
            detector_anomaly=True,
        )

        self.assertEqual(sound_name, "detector_distorted")
        self.assertGreater(interval, 0)
        self.assertGreater(volume, 0)
        self.assertIn("detector_distorted", AudioManager.SOUND_FILES)

    def test_first_discovery_persists_after_duplicate_sale(self):
        with tempfile.TemporaryDirectory() as folder:
            collection_path = os.path.join(folder, "collection.json")
            progression_path = os.path.join(folder, "upgrades.json")
            collection = CollectionBook(collection_path)
            self.assertFalse(collection.time_display_unlocked)

            first_watch = CarriedTreasure(
                WATCH_TREASURE,
                "Brand New",
                36,
            )
            collection.record(first_watch)
            self.assertTrue(collection.time_display_unlocked)

            progression = UpgradeManager(progression_path)
            progression.carried_treasures.append(
                CarriedTreasure(WATCH_TREASURE, "Working", 24)
            )
            sold = progression.sell_one_treasure(
                WATCH_TREASURE_INDEX,
                "Working",
            )
            self.assertIsNotNone(sold)

            reloaded = CollectionBook(collection_path)
            self.assertTrue(reloaded.time_display_unlocked)
            with open(collection_path, encoding="utf-8") as save_file:
                save_data = json.load(save_file)
            self.assertIn(str(WATCH_TREASURE_INDEX), save_data["items"])

    def test_day_night_advances_without_a_hud_clock_until_unlocked(self):
        cycle = DayNightCycle(start_hour=5.99, day_duration_seconds=86400)
        self.assertTrue(cycle.advance(36))
        self.assertEqual(cycle.phase, "day")

        pygame.font.init()
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        rendered_text = []
        pygame_font = pygame.font.Font(None, 28)

        class RecordingFont:
            def render(self, text, *args):
                rendered_text.append(text)
                return pygame_font.render(text, *args)

            def size(self, text):
                return pygame_font.size(text)

            def get_linesize(self):
                return pygame_font.get_linesize()

        def draw_hud(time_label=None):
            draw_game_hud(
                screen,
                RecordingFont(),
                "",
                0,
                0,
                0,
                20,
                0,
                3,
                0,
                time_label=time_label,
            )

        draw_hud()
        self.assertFalse(
            any(text.startswith("Time:") for text in rendered_text)
        )

        rendered_text.clear()
        draw_hud(cycle.time_label)
        self.assertIn(f"Time: {cycle.time_label}", rendered_text)

    def test_watch_has_pixel_art_in_the_collection_detail(self):
        with tempfile.TemporaryDirectory() as folder:
            collection = CollectionBook(
                os.path.join(folder, "collection.json")
            )
            collection.record(
                CarriedTreasure(WATCH_TREASURE, "Working", 24)
            )
            screen = pygame.Surface(
                (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
            )
            screen.fill((0, 0, 0))
            draw_collection_index(
                screen,
                pygame.font.Font(None, 28),
                pygame.font.Font(None, 23),
                pygame.font.Font(None, 42),
                collection,
                WATCH_TREASURE_INDEX,
            )
            self.assertNotEqual(
                screen.get_at((1116, 214))[:3],
                (0, 0, 0),
            )


if __name__ == "__main__":
    unittest.main()
