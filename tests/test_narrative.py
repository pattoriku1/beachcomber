"""Tests for story characters, conversations, and historical records."""

import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.camera import Camera
from game.hud import draw_dialogue_box, draw_story_journal
from game.locations import LOCATION_IDS
from game.narrative import (
    HISTORICAL_RECORDS,
    MONSTER_LORE_ENTRIES,
    DialogueSession,
    NEW_GAME_OPENING_PAGES,
    npc_dialogue_for,
)
from game.npcs import StoryNPCManager
from game.player import Player
from game.story import StoryJournal
from game.treasure import EXPEDITION_KEY_INDEX
from game.world import BeachWorld


class NarrativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_new_game_opening_sets_scene_and_starter_kit_objective(self):
        self.assertIn("eyes open beside the cottage bed", NEW_GAME_OPENING_PAGES[0])
        self.assertIn("no tools or supplies", NEW_GAME_OPENING_PAGES[0])
        self.assertIn("field kit", NEW_GAME_OPENING_PAGES[-1])

    def test_records_are_gated_persistent_and_do_not_advance_milestones(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "story.json")
            journal = StoryJournal(save_path)

            self.assertFalse(journal.discover_record("cove_manifest", 1))
            journal.observe_treasure(12, 1)
            milestone_count = journal.completed_milestones
            self.assertTrue(journal.discover_record("cove_manifest", 1))
            self.assertTrue(journal.discover_record("shoreline_ledger", 1))
            self.assertFalse(journal.discover_record("cove_manifest", 2))
            self.assertFalse(journal.discover_record("shoreline_ledger", 2))
            self.assertEqual(journal.completed_milestones, milestone_count)

            journal.discover_record("damaged_ship_log", 1)
            journal.observe_treasure(6, 1)
            journal.observe_treasure(10, 1)
            journal.discover_location("overgrown_ruins", 1)
            journal.discover_record("research_notebook", 2)
            journal.discover_record("inhabitants_inscription", 2)
            journal.discover_record("ruins_watch_report", 2)
            journal.observe_treasure(15, 2)
            journal.discover_special_artifact(EXPEDITION_KEY_INDEX, 2)
            journal.discover_location("sealed_passage", 3)
            journal.discover_record("sealed_record", 3)
            journal.discover_record("sanctum_inscription", 3)

            self.assertEqual(
                journal.discovered_record_ids,
                {record.id for record in HISTORICAL_RECORDS},
            )
            self.assertEqual(journal.completed_milestones, 4)

            reloaded = StoryJournal(save_path)
            self.assertEqual(
                reloaded.discovered_records,
                journal.discovered_records,
            )
            self.assertEqual(reloaded.discovered_records["sealed_record"], 3)
            self.assertEqual(
                reloaded.monster_lore_discovery_days,
                {"sand_snake": 1, "grassland_shadow": 2},
            )

            screen = pygame.Surface(
                (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
            )
            font = pygame.font.Font(None, 28)
            small_font = pygame.font.Font(None, 20)
            title_font = pygame.font.Font(None, 38)
            draw_story_journal(
                screen,
                font,
                small_font,
                title_font,
                reloaded,
            )

    def test_creature_records_unlock_persistent_entries_and_npc_dialogue(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "story.json")
            journal = StoryJournal(save_path)
            fisherman_before = npc_dialogue_for("old_fisherman", journal)
            researcher_before = npc_dialogue_for("ruins_researcher", journal)
            self.assertFalse(journal.discover_record("ruins_watch_report", 1))

            journal.observe_treasure(12, 1)
            milestone_count = journal.completed_milestones
            self.assertFalse(journal.has_monster_lore("sand_snake"))
            self.assertTrue(journal.discover_record("shoreline_ledger", 1))
            self.assertFalse(journal.discover_record("shoreline_ledger", 2))
            self.assertTrue(journal.has_monster_lore("sand_snake"))
            self.assertEqual(
                journal.completed_milestones,
                milestone_count,
            )
            fisherman_after = npc_dialogue_for("old_fisherman", journal)
            self.assertNotEqual(fisherman_before, fisherman_after)
            self.assertTrue(
                any("stopped watch" in line for line in fisherman_after)
            )

            journal.observe_treasure(6, 2)
            journal.observe_treasure(10, 2)
            fisherman_progressed = npc_dialogue_for(
                "old_fisherman",
                journal,
            )
            self.assertNotEqual(fisherman_after, fisherman_progressed)
            self.assertFalse(journal.has_monster_lore("grassland_shadow"))
            self.assertTrue(journal.discover_record("ruins_watch_report", 2))
            self.assertFalse(journal.discover_record("ruins_watch_report", 3))
            researcher_after = npc_dialogue_for(
                "ruins_researcher",
                journal,
            )
            self.assertNotEqual(researcher_before, researcher_after)
            self.assertTrue(
                any("spyglass" in line for line in researcher_after)
            )

            journal.observe_treasure(15, 3)
            fisherman_secret = npc_dialogue_for("old_fisherman", journal)
            self.assertNotEqual(fisherman_progressed, fisherman_secret)
            advanced_dialogue = npc_dialogue_for(
                "ruins_researcher",
                journal,
            )
            self.assertNotEqual(researcher_after, advanced_dialogue)
            self.assertTrue(
                any("sealed passage" in line for line in advanced_dialogue)
            )

            reloaded = StoryJournal(save_path)
            self.assertEqual(
                reloaded.monster_lore_discovery_days,
                {"sand_snake": 1, "grassland_shadow": 2},
            )
            self.assertEqual(
                len(MONSTER_LORE_ENTRIES),
                len(reloaded.monster_lore_discovery_days),
            )

    def test_story_characters_have_progress_dialogue_and_interaction_bounds(self):
        with tempfile.TemporaryDirectory() as folder:
            journal = StoryJournal(os.path.join(folder, "story.json"))
            manager = StoryNPCManager()
            locked_researcher = manager.story_npcs[2]
            self.assertEqual(len(manager.visible_actors(set())), 2)

            fisherman = manager.story_npcs[0]
            near_rect = pygame.Rect(
                fisherman.rect.centerx - 11,
                fisherman.rect.centery - 6,
                settings.PLAYER_COLLISION_WIDTH,
                settings.PLAYER_COLLISION_HEIGHT,
            )
            self.assertIs(manager.nearby_npc(near_rect, set()), fisherman)

            outside_rect = pygame.Rect(
                fisherman.rect.right
                + manager.INTERACTION_PADDING[0] // 2
                + 1,
                fisherman.rect.y + 20,
                settings.PLAYER_COLLISION_WIDTH,
                settings.PLAYER_COLLISION_HEIGHT,
            )
            self.assertIsNone(manager.nearby_npc(outside_rect, set()))
            self.assertIsNone(
                manager.nearby_npc(locked_researcher.rect, set())
            )
            self.assertIs(
                manager.nearby_npc(
                    locked_researcher.rect,
                    {"overgrown_ruins"},
                ),
                locked_researcher,
            )

            initial_progress = journal.completed_milestones
            initial_lines = npc_dialogue_for(fisherman.npc_id, journal)
            self.assertEqual(journal.completed_milestones, initial_progress)
            conversation = DialogueSession(fisherman.name, initial_lines)
            conversation.reveal_all()
            self.assertTrue(conversation.advance())
            conversation.reveal_all()
            self.assertFalse(conversation.advance())
            screen = pygame.Surface(
                (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
            )
            draw_dialogue_box(
                screen,
                pygame.font.Font(None, 28),
                pygame.font.Font(None, 20),
                conversation,
            )

            journal.observe_treasure(12, 1)
            later_lines = npc_dialogue_for(fisherman.npc_id, journal)
            self.assertNotEqual(initial_lines, later_lines)
            self.assertEqual(journal.completed_milestones, initial_progress + 1)

            camera = Camera()
            camera.follow(
                fisherman.rect,
                0,
                pygame.Rect(0, 0, 2560, 2600),
            )
            fisherman.draw(screen, camera)

    def test_story_npc_spawns_are_walkable(self):
        world = BeachWorld(Player().rect)
        world.set_unlocked_locations(LOCATION_IDS)
        manager = StoryNPCManager()

        for npc in manager.visible_actors(LOCATION_IDS):
            collision_rect = pygame.Rect(
                npc.rect.x + settings.PLAYER_COLLISION_OFFSET[0],
                npc.rect.y + settings.PLAYER_COLLISION_OFFSET[1],
                settings.PLAYER_COLLISION_WIDTH,
                settings.PLAYER_COLLISION_HEIGHT,
            )
            self.assertTrue(world.bounds.contains(collision_rect), npc.name)
            self.assertFalse(
                any(
                    collision_rect.colliderect(solid_rect)
                    for solid_rect in world.solid_rects
                ),
                npc.name,
            )

    def test_historical_records_have_world_art_and_proximity_prompts(self):
        world = BeachWorld(Player().rect)
        record = HISTORICAL_RECORDS[0]
        self.assertIsNone(
            world.nearby_historical_record(pygame.Rect(*record.rect))
        )
        world.set_unlocked_locations({"forgotten_cove"})

        nearby_rect = pygame.Rect(
            record.rect[0] + 4,
            record.rect[1] + 4,
            settings.PLAYER_COLLISION_WIDTH,
            settings.PLAYER_COLLISION_HEIGHT,
        )
        self.assertEqual(world.nearby_historical_record(nearby_rect), record)

        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        camera = Camera()
        camera.follow(
            pygame.Rect(*record.rect),
            0,
            world.bounds,
        )
        world.draw_objects(screen, camera, 0)

        world.set_unlocked_locations(LOCATION_IDS)
        for record in HISTORICAL_RECORDS:
            player_rect = pygame.Rect(
                record.rect[0] + 4,
                record.rect[1] + 4,
                settings.PLAYER_COLLISION_WIDTH,
                settings.PLAYER_COLLISION_HEIGHT,
            )
            self.assertEqual(
                world.nearby_historical_record(player_rect),
                record,
            )
        self.assertIsNone(
            world.nearby_historical_record(pygame.Rect(100, 100, 20, 20))
        )


if __name__ == "__main__":
    unittest.main()
