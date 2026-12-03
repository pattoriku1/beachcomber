"""Tests for artifact-driven story progression and journal persistence."""

import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.hud import (
    STORY_JOURNAL_TABS,
    draw_story_journal,
    story_journal_tab_rects,
)
from game.menus import MENU_OPTIONS, main_menu_button_rects
from game.story import StoryJournal


class StoryJournalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_artifacts_unlock_milestones_in_order_and_persist(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "story.json")
            journal = StoryJournal(save_path)

            self.assertEqual(journal.completed_milestones, 0)
            self.assertEqual(journal.current_milestone.id, "arrival")
            self.assertEqual(journal.observe_treasure(1, 1), ())

            self.assertEqual(journal.observe_treasure(20, 4), ())
            self.assertEqual(journal.milestone_status("truth"), "locked")

            arrival = journal.observe_treasure(12, 1)
            self.assertEqual([item.clue.id for item in arrival], ["stopped_watch"])
            self.assertEqual(journal.current_milestone.id, "memories")

            memories = journal.observe_treasure(6, 2)
            self.assertEqual([item.clue.id for item in memories], ["bottle_note"])
            self.assertEqual(journal.milestone_status("truth"), "locked")

            expedition = journal.observe_treasure(10, 3)
            self.assertEqual(
                [item.clue.id for item in expedition],
                ["expedition_spyglass"],
            )
            final_discoveries = journal.observe_treasure(15, 5)
            self.assertEqual(
                [item.clue.id for item in final_discoveries],
                ["sextant_bearing", "buried_chart"],
            )
            self.assertEqual(
                [item.day for item in final_discoveries],
                [5, 4],
            )
            all_discoveries = (
                arrival + memories + expedition + final_discoveries
            )
            self.assertEqual(
                [
                    discovery.clue.treasure_index
                    for discovery in all_discoveries
                ],
                [12, 6, 10, 15, 20],
            )
            notifications = [
                discovery.clue.notification
                for discovery in all_discoveries
            ]
            self.assertEqual(len(notifications), len(set(notifications)))
            expected_lore = {
                12: (
                    "expedition captain",
                    "impossible hour",
                    "reached this island",
                ),
                6: (
                    "damaged expedition letter",
                    "interior",
                    "after sunset",
                ),
                10: ("spyglass", "repeated", "distant cliffs"),
                15: ("coordinates", "ordinary map", "known coast"),
                20: ("deep inland", "expedition", "erased from history"),
            }
            clue_font = pygame.font.Font(None, 23)
            for discovery in all_discoveries:
                description = discovery.clue.description.lower()
                self.assertTrue(
                    all(
                        phrase in description
                        for phrase in expected_lore[
                            discovery.clue.treasure_index
                        ]
                    )
                )
                self.assertLessEqual(clue_font.size(description)[0], 1088)

            self.assertEqual(journal.completed_milestones, 5)
            self.assertIsNone(journal.current_milestone)

            reloaded = StoryJournal(save_path)
            self.assertEqual(reloaded.completed_milestones, 5)
            self.assertTrue(reloaded.is_milestone_complete("truth"))
            self.assertEqual(reloaded.observe_treasure(20, 6), ())

    def test_duplicate_story_artifacts_do_not_repeat_discoveries(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "story.json")
            journal = StoryJournal(save_path)

            first_discovery = journal.observe_treasure(12, 2)
            duplicate_discovery = journal.observe_treasure(12, 3)
            reloaded = StoryJournal(save_path)

            self.assertEqual(len(first_discovery), 1)
            self.assertEqual(duplicate_discovery, ())
            self.assertEqual(reloaded.discovered_clues["stopped_watch"], 2)
            self.assertEqual(reloaded.completed_milestones, 1)

    def test_story_journal_is_available_from_the_main_menu(self):
        self.assertIn("Story Journal", MENU_OPTIONS)
        self.assertEqual(len(main_menu_button_rects()), len(MENU_OPTIONS))

    def test_journal_hides_locked_story_titles_and_clues(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = StoryJournal(os.path.join(folder, "story.json"))
            journal.observe_treasure(12, 1)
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

            draw_story_journal(
                screen,
                RecordingFont(),
                RecordingFont(),
                RecordingFont(),
                journal,
            )

            self.assertIn("The Arrival", rendered_text)
            self.assertIn("The Island That Swallowed Its Past", rendered_text)
            self.assertTrue(
                any(
                    "The Stopped Watch | Found on Day 1 |" in text
                    for text in rendered_text
                )
            )
            self.assertNotIn("The Shoreline Guardian", rendered_text)
            self.assertNotIn("The Shape Beyond the Stones", rendered_text)
            self.assertNotIn("The Truth", rendered_text)
            self.assertNotIn("The Buried Chart", rendered_text)

    def test_journal_reveals_monster_entries_after_their_records(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = StoryJournal(os.path.join(folder, "story.json"))
            journal.observe_treasure(12, 1)
            journal.discover_record("shoreline_ledger", 1)
            journal.observe_treasure(6, 2)
            journal.observe_treasure(10, 3)
            journal.discover_record("ruins_watch_report", 3)

            screen = pygame.Surface(
                (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
            )
            rendered_text = []
            pygame_font = pygame.font.Font(None, 23)

            class RecordingFont:
                def render(self, text, *args):
                    rendered_text.append(text)
                    return pygame_font.render(text, *args)

                def size(self, text):
                    return pygame_font.size(text)

                def get_linesize(self):
                    return pygame_font.get_linesize()

            draw_story_journal(
                screen,
                RecordingFont(),
                RecordingFont(),
                RecordingFont(),
                journal,
                selected_tab="CREATURES",
            )

            self.assertIn("The Shoreline Guardian", rendered_text)
            self.assertIn("The Shape Beyond the Stones", rendered_text)
            self.assertNotIn("The Arrival", rendered_text)
            self.assertTrue(
                any("high-water line" in text for text in rendered_text)
            )
            self.assertTrue(
                any("spyglass faced it" in text for text in rendered_text)
            )

    def test_journal_sections_hide_unrelated_and_locked_entries(self):
        self.assertEqual(len(STORY_JOURNAL_TABS), len(story_journal_tab_rects()))
        with tempfile.TemporaryDirectory() as folder:
            journal = StoryJournal(os.path.join(folder, "story.json"))
            journal.observe_treasure(12, 1)
            journal.discover_record("cove_manifest", 1)
            screen = pygame.Surface(
                (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
            )
            rendered_text = []
            pygame_font = pygame.font.Font(None, 23)

            class RecordingFont:
                def render(self, text, *args):
                    rendered_text.append(text)
                    return pygame_font.render(text, *args)

                def size(self, text):
                    return pygame_font.size(text)

                def get_linesize(self):
                    return pygame_font.get_linesize()

            draw_story_journal(
                screen,
                RecordingFont(),
                RecordingFont(),
                RecordingFont(),
                journal,
                selected_tab="SITES",
            )
            self.assertIn("The Forgotten Cove", rendered_text)
            self.assertNotIn("The Arrival", rendered_text)
            self.assertNotIn("The Sealed Passage", rendered_text)

            rendered_text.clear()
            draw_story_journal(
                screen,
                RecordingFont(),
                RecordingFont(),
                RecordingFont(),
                journal,
                selected_tab="RECORDS",
            )
            self.assertIn("Old Supply Manifest", rendered_text)
            self.assertNotIn("Damaged Ship Log", rendered_text)
            self.assertNotIn("The Shoreline Guardian", rendered_text)

            rendered_text.clear()
            draw_story_journal(
                screen,
                RecordingFont(),
                RecordingFont(),
                RecordingFont(),
                journal,
                selected_tab="ARTIFACTS",
            )
            self.assertNotIn("Expedition Key", rendered_text)
            self.assertIn("Unidentified artifact 2", rendered_text)

    def test_sealed_door_and_story_resolution_persist_and_unlock_collision(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp_dir:
            save_path = Path(temp_dir) / "story.json"
            journal = StoryJournal(save_path)
            self.assertFalse(journal.sealed_door_opened)
            self.assertFalse(journal.story_resolved)

            self.assertTrue(journal.open_sealed_door())
            self.assertFalse(journal.open_sealed_door())
            self.assertTrue(journal.resolve_story())
            self.assertFalse(journal.resolve_story())

            reloaded = StoryJournal(save_path)
            self.assertTrue(reloaded.sealed_door_opened)
            self.assertTrue(reloaded.story_resolved)

            from game.narrative import npc_dialogue_for
            from game.player import Player
            from game.world import BeachWorld

            elias_lines = npc_dialogue_for("old_fisherman", reloaded)
            self.assertIn("lighter", elias_lines[0])

            world = BeachWorld(Player().rect)
            world.set_unlocked_locations({"sealed_passage"})
            closed_solids = len(world.solid_rects)
            world.set_sealed_door_opened(True)
            self.assertLess(len(world.solid_rects), closed_solids)

            reloaded.reset()
            self.assertFalse(reloaded.sealed_door_opened)
            self.assertFalse(reloaded.story_resolved)

    def test_weather_cycle_and_intro_screen_render(self):
        from game.day_night import DayNightCycle
        from game.effects import EnvironmentEffects
        from game.menus import draw_intro_screen
        from game.ui import get_game_font

        pygame.init()
        try:
            cycle = DayNightCycle(start_hour=10)
            self.assertEqual(cycle.weather, "clear")
            cycle.advance(96.0)
            self.assertEqual(cycle.weather, "clear")
            self.assertEqual(cycle.weather_label, "Sunny")

            screen = pygame.Surface((1280, 720), pygame.SRCALPHA)
            effects = EnvironmentEffects(2560, 2600)
            effects.spawn_dig_burst((300, 300))
            effects.spawn_discovery_burst((300, 300))
            effects.update(0.1)
            effects.draw_weather(screen, "rain", enabled=True)

            draw_intro_screen(
                screen,
                get_game_font(28),
                get_game_font(23),
                get_game_font(42, bold=True),
                1.2,
                2.6,
            )
        finally:
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
