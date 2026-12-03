"""Tests for permanent exploration artifacts and compass points of interest."""

import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.collection import CollectionBook
from game.hud import collection_entry_rects, draw_game_hud
from game.locations import HIDDEN_LOCATIONS
from game.player import Player
from game.story import StoryJournal
from game.treasure import (
    ANCIENT_COMPASS_INDEX,
    ANCIENT_RELIC_INDEX,
    EXPEDITION_KEY_INDEX,
    SPECIAL_ARTIFACTS_BY_INDEX,
    TREASURE_CATALOG,
    CarriedTreasure,
    TreasureField,
)
from game.upgrades import UpgradeManager
from game.world import BeachWorld


class SpecialArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_artifacts_are_persistent_and_only_spawn_in_their_locations(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "story.json")
            journal = StoryJournal(save_path)

            self.assertFalse(
                journal.discover_special_artifact(
                    ANCIENT_COMPASS_INDEX,
                    1,
                )
            )
            journal.observe_treasure(12, 1)
            self.assertTrue(journal.discover_location("forgotten_cove", 1))
            self.assertTrue(
                journal.discover_special_artifact(
                    ANCIENT_COMPASS_INDEX,
                    2,
                )
            )
            self.assertFalse(
                journal.discover_special_artifact(
                    ANCIENT_COMPASS_INDEX,
                    3,
                )
            )

            journal.observe_treasure(6, 2)
            journal.observe_treasure(10, 3)
            self.assertTrue(journal.discover_location("overgrown_ruins", 3))
            self.assertTrue(
                journal.discover_special_artifact(EXPEDITION_KEY_INDEX, 4)
            )
            self.assertFalse(journal.is_location_unlocked("sealed_passage"))
            journal.observe_treasure(15, 5)
            self.assertTrue(journal.is_location_unlocked("sealed_passage"))
            self.assertTrue(journal.discover_location("sealed_passage", 5))
            self.assertTrue(
                journal.discover_special_artifact(ANCIENT_RELIC_INDEX, 6)
            )

            reloaded = StoryJournal(save_path)
            self.assertEqual(
                reloaded.discovered_special_artifacts,
                {
                    ANCIENT_COMPASS_INDEX: 2,
                    EXPEDITION_KEY_INDEX: 4,
                    ANCIENT_RELIC_INDEX: 6,
                },
            )
            self.assertTrue(reloaded.is_location_unlocked("sealed_passage"))

    def test_key_is_required_to_unlock_passage_but_legacy_unlocks_survive(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "story.json")
            journal = StoryJournal(save_path)
            for item_index, day in ((12, 1), (6, 2), (10, 3), (15, 4)):
                journal.observe_treasure(item_index, day)

            self.assertFalse(journal.is_location_unlocked("sealed_passage"))
            journal.discover_location("overgrown_ruins", 4)
            self.assertTrue(
                journal.discover_special_artifact(EXPEDITION_KEY_INDEX, 5)
            )
            self.assertTrue(journal.is_location_unlocked("sealed_passage"))

            legacy_path = os.path.join(folder, "legacy.json")
            journal.save_path = Path(legacy_path)
            journal.save()
            with open(legacy_path, encoding="utf-8") as save_file:
                saved_data = json.load(save_file)
            saved_data.pop("special_artifacts")
            with open(legacy_path, "w", encoding="utf-8") as save_file:
                json.dump(saved_data, save_file)

            legacy = StoryJournal(legacy_path)
            self.assertTrue(legacy.is_location_unlocked("sealed_passage"))

    def test_old_saves_keep_secret_milestone_location_access(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "old-story.json")
            journal = StoryJournal(save_path)
            for item_index, day in ((12, 1), (6, 2), (10, 3), (15, 4)):
                journal.observe_treasure(item_index, day)

            with open(save_path, encoding="utf-8") as save_file:
                saved_data = json.load(save_file)
            for field in (
                "special_artifacts",
                "discovered_location_clues",
                "unlocked_locations",
                "discovered_locations",
            ):
                saved_data.pop(field, None)
            with open(save_path, "w", encoding="utf-8") as save_file:
                json.dump(saved_data, save_file)

            migrated = StoryJournal(save_path)
            self.assertTrue(migrated.is_location_unlocked("sealed_passage"))

    def test_compass_points_to_unread_clue_only_in_discovered_sites(self):
        player = Player()
        world = BeachWorld(player.rect)
        with tempfile.TemporaryDirectory() as folder:
            journal = StoryJournal(os.path.join(folder, "story.json"))
            cove = HIDDEN_LOCATIONS[0]
            target = pygame.Vector2(
                pygame.Rect(*cove.clue_area).center
            )

            self.assertIsNone(
                world.nearest_point_of_interest(
                    target,
                    journal.discovered_location_ids,
                )
            )
            journal.observe_treasure(12, 1)
            journal.discover_location(cove.id, 1)
            self.assertFalse(
                journal.has_found_artifact(ANCIENT_COMPASS_INDEX)
            )
            self.assertTrue(
                journal.discover_special_artifact(
                    ANCIENT_COMPASS_INDEX,
                    2,
                )
            )
            self.assertEqual(
                world.nearest_point_of_interest(
                    target,
                    journal.discovered_location_ids,
                    journal.discovered_location_clue_ids,
                ),
                target,
            )
            self.assertTrue(journal.discover_location_clue(cove.id, 2))
            self.assertFalse(journal.discover_location_clue(cove.id, 3))
            self.assertIsNone(
                world.nearest_point_of_interest(
                    target,
                    journal.discovered_location_ids,
                    journal.discovered_location_clue_ids,
                )
            )
            self.assertIsNone(
                world.nearby_location_clue(
                    pygame.Rect(target.x, target.y, 1, 1),
                    journal.discovered_location_ids,
                    journal.discovered_location_clue_ids,
                )
            )
            self.assertEqual(
                StoryJournal(journal.save_path).discovered_location_clue_ids,
                frozenset((cove.id,)),
            )

    def test_special_artifacts_are_collection_items_not_sellable_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = StoryJournal(os.path.join(folder, "story.json"))
            journal.observe_treasure(12, 1)
            journal.discover_location("forgotten_cove", 1)
            compass = SPECIAL_ARTIFACTS_BY_INDEX[ANCIENT_COMPASS_INDEX]
            journal.discover_special_artifact(ANCIENT_COMPASS_INDEX, 2)

            collection = CollectionBook(
                os.path.join(folder, "collection.json")
            )
            collection.record(CarriedTreasure(compass, "Working", 0))
            self.assertEqual(collection.quantity(ANCIENT_COMPASS_INDEX), 1)
            self.assertEqual(collection.discovered_count, 1)
            self.assertEqual(
                CollectionBook(collection.save_path).quantity(
                    ANCIENT_COMPASS_INDEX
                ),
                1,
            )

            progression = UpgradeManager(
                os.path.join(folder, "upgrades.json")
            )
            with self.assertRaises(ValueError):
                progression.add_to_backpack(
                    CarriedTreasure(compass, "Working", 0)
                )
            ordinary = TREASURE_CATALOG[0]
            progression.carried_treasures.append(
                CarriedTreasure(ordinary, "Working", 12)
            )
            self.assertIsNotNone(
                progression.sell_one_treasure(ordinary.index, "Working")
            )
            self.assertTrue(
                StoryJournal(journal.save_path).has_found_artifact(
                    ANCIENT_COMPASS_INDEX
                )
            )

    def test_random_treasure_pool_excludes_special_artifacts(self):
        player = Player()
        world = BeachWorld(player.rect)
        field = TreasureField(
            40,
            player.rect,
            world.bounds,
            world.treasure_obstacles,
        )
        self.assertTrue(field.treasures)
        self.assertFalse(
            any(treasure.definition.story_artifact for treasure in field.treasures)
        )
        self.assertEqual(len(collection_entry_rects()), len(TREASURE_CATALOG))
        notifications = [
            artifact.discovery_notification
            for artifact in SPECIAL_ARTIFACTS_BY_INDEX.values()
        ]
        self.assertTrue(all(notifications))
        self.assertEqual(len(notifications), len(set(notifications)))

        font = pygame.font.Font(None, 28)
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        draw_game_hud(
            screen,
            font,
            "",
            0,
            0,
            0,
            len(TREASURE_CATALOG),
            0,
            3,
            0,
            compass_bearing=(1, 0),
        )

    def test_detector_can_detect_story_artifacts(self):
        player = Player()
        world = BeachWorld(player.rect)
        for offset, item_index in enumerate(SPECIAL_ARTIFACTS_BY_INDEX):
            point = (1200 + offset * 120, 600)
            field = TreasureField(0, player.rect, world.bounds)
            treasure = field.add_fixed_treasure(item_index, point)

            self.assertIsNotNone(treasure)
            self.assertEqual(
                field.nearest_treasure(point).definition.index,
                item_index,
            )
            self.assertEqual(field.signal_strength(point), 1)


if __name__ == "__main__":
    unittest.main()
