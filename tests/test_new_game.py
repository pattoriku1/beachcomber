"""Reset and restart coverage for the confirmed New Game flow."""

import json
import os
import tempfile
import unittest
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import app as beachcomber_app
from game import settings
from game.collection import CollectionBook
from game.core_progression import CoreProgression, MAX_ENERGY, MAX_HEALTH
from game.customization import (
    DEFAULT_EQUIPPED,
    STARTER_COSMETIC_IDS,
    CosmeticWardrobe,
)
from game.preferences import GamePreferences
from game.house import HouseProgress
from game.player import Player
from game.story import StoryJournal
from game.treasure import (
    ANCIENT_COMPASS_INDEX,
    CarriedTreasure,
    SPECIAL_ARTIFACTS_BY_INDEX,
    TREASURE_CATALOG,
    Treasure,
)
from game.upgrades import UPGRADE_CATALOG, UpgradeManager


class NewGameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def save_paths(self, save_root):
        return {
            "collection": save_root / "collection.json",
            "core": save_root / "core_progression.json",
            "upgrades": save_root / "upgrades.json",
            "cosmetics": save_root / "cosmetics.json",
            "story": save_root / "story.json",
            "house": save_root / "house.json",
            "settings": save_root / "settings.json",
        }

    def run_app_with_events(self, save_root, events_by_frame):
        save_paths = self.save_paths(save_root)
        frame = {"index": -1}
        players = []

        def store_factory(store_class, save_name):
            return lambda: store_class(save_paths[save_name])

        def make_player():
            player = Player()
            players.append(player)
            return player

        class Clock:
            def tick(self, frame_rate):
                if frame_rate != settings.FPS:
                    raise AssertionError("Unexpected application frame rate.")
                return 16

        def next_events():
            frame["index"] += 1
            return events_by_frame.get(frame["index"], [])

        replacements = {
            "CollectionBook": store_factory(CollectionBook, "collection"),
            "CoreProgression": store_factory(CoreProgression, "core"),
            "UpgradeManager": store_factory(UpgradeManager, "upgrades"),
            "CosmeticWardrobe": store_factory(CosmeticWardrobe, "cosmetics"),
            "StoryJournal": store_factory(StoryJournal, "story"),
            "HouseProgress": store_factory(HouseProgress, "house"),
            "GamePreferences": store_factory(GamePreferences, "settings"),
            "Player": make_player,
        }
        with ExitStack() as patches:
            for name, replacement in replacements.items():
                patches.enter_context(
                    patch.object(beachcomber_app, name, replacement)
                )
            patches.enter_context(patch.object(pygame.time, "Clock", Clock))
            patches.enter_context(
                patch.object(pygame.event, "get", side_effect=next_events)
            )
            patches.enter_context(
                patch.object(
                    pygame.key,
                    "get_pressed",
                    return_value=defaultdict(bool),
                )
            )
            try:
                beachcomber_app.run()
                self.assertFalse(pygame.get_init())
            finally:
                pygame.init()
        return players

    def populate_progress(self, save_root):
        paths = self.save_paths(save_root)
        item = TREASURE_CATALOG[0]
        treasure = Treasure(pygame.Vector2(10, 20), item, "Brand New", 25)

        collection = CollectionBook(paths["collection"])
        collection.record(treasure)
        collection.record(
            CarriedTreasure(
                SPECIAL_ARTIFACTS_BY_INDEX[ANCIENT_COMPASS_INDEX],
                "Working",
                0,
            )
        )

        core = CoreProgression(paths["core"])
        core.damage_health(35)
        core.consume_energy(40)
        core.save()

        progression = UpgradeManager(paths["upgrades"])
        progression.coins = 825
        progression.levels["detector"] = 2
        progression.carried_treasures.append(
            CarriedTreasure(item, "Brand New", 25)
        )
        progression.collection_discoveries_synced = True
        progression.save()

        wardrobe = CosmeticWardrobe(paths["cosmetics"])
        wardrobe.owned.add("sailor_cap")
        wardrobe.equipped["headwear"] = "sailor_cap"
        wardrobe.save()

        journal = StoryJournal(paths["story"])
        journal.observe_treasure(12, 1)
        journal.unlocked_locations.add("forgotten_cove")
        journal.discovered_locations["forgotten_cove"] = 1
        journal.discovered_location_clues["forgotten_cove"] = 1
        journal.discovered_records["damaged_ship_log"] = 1
        journal.discovered_special_artifacts[ANCIENT_COMPASS_INDEX] = 1
        journal.save()

        HouseProgress(paths["house"]).record_sleep(6 * 3600)

        preferences = GamePreferences(paths["settings"])
        preferences.muted = True
        preferences.save()
        return paths

    def test_confirm_resets_saved_progress_and_restart_stays_fresh(self):
        with tempfile.TemporaryDirectory() as folder:
            save_root = Path(folder)
            paths = self.populate_progress(save_root)
            preferences_before = paths["settings"].read_bytes()
            events = {
                0: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)],
                1: [
                    pygame.event.Event(pygame.KEYUP, key=pygame.K_DOWN),
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
                ],
                2: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
                3: [pygame.event.Event(pygame.QUIT)],
            }

            players = self.run_app_with_events(save_root, events)

            self.assertEqual(len(players), 2)
            collection = CollectionBook(paths["collection"])
            core = CoreProgression(paths["core"])
            progression = UpgradeManager(paths["upgrades"])
            wardrobe = CosmeticWardrobe(paths["cosmetics"])
            journal = StoryJournal(paths["story"])
            house_progress = HouseProgress(paths["house"])
            self.assertEqual(collection.total_collected, 0)
            self.assertEqual(core.health, MAX_HEALTH)
            self.assertEqual(core.energy, MAX_ENERGY)
            self.assertFalse(collection.time_display_unlocked)
            self.assertEqual(progression.coins, 0)
            self.assertEqual(progression.levels, {
                key: 1 for key in UPGRADE_CATALOG
            })
            self.assertFalse(progression.owns_equipment("detector"))
            self.assertFalse(progression.owns_equipment("shovel"))
            self.assertEqual(progression.carried_treasures, [])
            self.assertEqual(wardrobe.owned, set(STARTER_COSMETIC_IDS))
            self.assertEqual(wardrobe.equipped, DEFAULT_EQUIPPED)
            self.assertEqual(journal.found_artifacts, {})
            self.assertEqual(journal.discovered_clues, {})
            self.assertEqual(journal.unlocked_locations, set())
            self.assertEqual(journal.discovered_locations, {})
            self.assertEqual(journal.discovered_location_clues, {})
            self.assertEqual(journal.discovered_records, {})
            self.assertEqual(journal.discovered_special_artifacts, {})
            self.assertEqual(house_progress.sleep_count, 0)
            self.assertAlmostEqual(
                house_progress.start_hour,
                settings.IN_GAME_START_HOUR,
                delta=0.01,
            )
            self.assertEqual(paths["settings"].read_bytes(), preferences_before)

            self.run_app_with_events(
                save_root,
                {0: [pygame.event.Event(pygame.QUIT)]},
            )
            self.assertEqual(CollectionBook(paths["collection"]).total_collected, 0)
            self.assertEqual(UpgradeManager(paths["upgrades"]).coins, 0)
            self.assertEqual(StoryJournal(paths["story"]).found_artifacts, {})
            self.assertEqual(HouseProgress(paths["house"]).sleep_count, 0)

    def test_collecting_starter_kit_grants_and_saves_both_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            save_root = Path(folder)
            events = {
                0: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)],
                1: [
                    pygame.event.Event(pygame.KEYUP, key=pygame.K_DOWN),
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
                ],
                2: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
            }
            for page_input in range(10):
                keydown_frame = 3 + page_input * 2
                events[keydown_frame] = [
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
                ]
                events[keydown_frame + 1] = [
                    pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN)
                ]
            events[23] = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d)]
            events[55] = [pygame.event.Event(pygame.KEYUP, key=pygame.K_d)]
            events[56] = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)]
            events[57] = [pygame.event.Event(pygame.QUIT)]

            self.run_app_with_events(save_root, events)

            progression = UpgradeManager(
                self.save_paths(save_root)["upgrades"]
            )
            self.assertTrue(progression.owns_equipment("detector"))
            self.assertTrue(progression.owns_equipment("shovel"))
            self.assertFalse(progression.starter_kit_available)

    def test_uncollected_starter_kit_survives_reload(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = Path(folder) / "upgrades.json"
            progression = UpgradeManager(save_path)
            progression.reset()

            loaded = UpgradeManager(save_path)

            self.assertTrue(loaded.starter_kit_available)
            self.assertFalse(loaded.owns_equipment("detector"))
            self.assertFalse(loaded.owns_equipment("shovel"))
            self.assertTrue(loaded.collect_starter_kit())
            reloaded = UpgradeManager(save_path)
            self.assertFalse(reloaded.starter_kit_available)
            self.assertTrue(reloaded.owns_equipment("detector"))
            self.assertTrue(reloaded.owns_equipment("shovel"))

    def test_legacy_upgrade_save_keeps_equipment_access(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = Path(folder) / "upgrades.json"
            progression = UpgradeManager(save_path)
            progression.save()
            save_data = json.loads(save_path.read_text(encoding="utf-8"))
            save_data.pop("equipment")
            save_path.write_text(json.dumps(save_data), encoding="utf-8")

            loaded = UpgradeManager(save_path)

            self.assertTrue(loaded.owns_equipment("detector"))
            self.assertTrue(loaded.owns_equipment("shovel"))

    def test_cancel_preserves_all_existing_save_files(self):
        with tempfile.TemporaryDirectory() as folder:
            save_root = Path(folder)
            paths = self.populate_progress(save_root)
            originals = {
                name: path.read_bytes()
                for name, path in paths.items()
            }
            events = {
                0: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)],
                1: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
                2: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)],
                3: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
                4: [pygame.event.Event(pygame.QUIT)],
            }

            players = self.run_app_with_events(save_root, events)

            self.assertEqual(len(players), 1)
            self.assertEqual(
                {
                    name: path.read_bytes()
                    for name, path in paths.items()
                },
                originals,
            )

    def test_menu_exposes_continue_and_new_game_with_confirmation_buttons(self):
        from game.menus import (
            MENU_OPTIONS,
            NEW_GAME_CONFIRMATION_OPTIONS,
            NEW_GAME_CONFIRMATION_TEXT,
            main_menu_button_rects,
            new_game_confirmation_button_rects,
        )

        self.assertIn("Continue", MENU_OPTIONS)
        self.assertIn("New Game", MENU_OPTIONS)
        self.assertEqual(len(main_menu_button_rects()), len(MENU_OPTIONS))
        self.assertEqual(len(new_game_confirmation_button_rects()), 2)
        self.assertEqual(NEW_GAME_CONFIRMATION_OPTIONS, ("Confirm", "Cancel"))
        self.assertEqual(
            NEW_GAME_CONFIRMATION_TEXT,
            "Start a new adventure? All existing game progress will be permanently reset.",
        )


if __name__ == "__main__":
    unittest.main()
