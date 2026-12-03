"""Tests for hidden-site progression, map boundaries, and artifact placement."""

import json
import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.camera import Camera
from game.locations import (
    HIDDEN_LOCATIONS,
    LOCATION_IDS,
    STARTING_STORY_ARTIFACTS,
)
from game.player import Player
from game.story import StoryJournal
from game.treasure import TreasureField
from game.treasure import EXPEDITION_KEY_INDEX
from game.world import BeachWorld


class HiddenLocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_locations_unlock_in_story_order_and_persist_discovery(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "story.json")
            journal = StoryJournal(save_path)

            self.assertEqual(journal.location_status("forgotten_cove"), "locked")
            self.assertFalse(journal.discover_location("forgotten_cove", 1))

            journal.observe_treasure(12, 1)
            self.assertEqual(
                journal.location_status("forgotten_cove"),
                "unlocked",
            )
            self.assertTrue(journal.discover_location("forgotten_cove", 1))
            self.assertFalse(journal.discover_location("forgotten_cove", 2))

            journal.observe_treasure(6, 2)
            journal.observe_treasure(10, 3)
            self.assertEqual(
                journal.location_status("overgrown_ruins"),
                "unlocked",
            )
            self.assertTrue(journal.discover_location("overgrown_ruins", 3))
            self.assertEqual(
                journal.location_status("sealed_passage"),
                "locked",
            )

            journal.observe_treasure(15, 4)
            self.assertEqual(
                journal.location_status("sealed_passage"),
                "locked",
            )
            self.assertTrue(
                journal.discover_special_artifact(EXPEDITION_KEY_INDEX, 5)
            )
            self.assertEqual(
                journal.location_status("sealed_passage"),
                "unlocked",
            )

            reloaded = StoryJournal(save_path)
            self.assertEqual(
                reloaded.location_status("forgotten_cove"),
                "discovered",
            )
            self.assertEqual(reloaded.discovered_locations["forgotten_cove"], 1)
            self.assertEqual(
                reloaded.unlocked_location_ids,
                LOCATION_IDS,
            )

    def test_existing_story_saves_gain_location_unlock_fields_compatibly(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "story.json")
            with open(save_path, "w", encoding="utf-8") as save_file:
                json.dump(
                    {
                        "version": 1,
                        "found_artifacts": {"12": 1},
                        "discovered_clues": {"stopped_watch": 1},
                    },
                    save_file,
                )

            journal = StoryJournal(save_path)
            self.assertEqual(
                journal.location_status("forgotten_cove"),
                "unlocked",
            )
            with open(save_path, encoding="utf-8") as save_file:
                saved_data = json.load(save_file)
            self.assertIn("unlocked_locations", saved_data)
            self.assertIn("discovered_locations", saved_data)

    def test_story_sites_have_open_entries_and_story_gated_props(self):
        player = Player()
        world = BeachWorld(player.rect)
        cove = HIDDEN_LOCATIONS[0]
        bounds = pygame.Rect(*cove.bounds)
        player.position.update(bounds.centerx, bounds.bottom + 5)
        player.rect.topleft = (round(player.position.x), round(player.position.y))
        player.collision_rect.topleft = (
            player.rect.x + settings.PLAYER_COLLISION_OFFSET[0],
            player.rect.y + settings.PLAYER_COLLISION_OFFSET[1],
        )
        hidden_prop_solids = tuple(
            item.solid_rect
            for item in world.objects
            if getattr(item, "location_id", None) == cove.id
        )
        self.assertTrue(hidden_prop_solids)
        self.assertFalse(any(rect in world.solid_rects for rect in hidden_prop_solids))

        class UpKeys:
            def __getitem__(self, key):
                return key in (pygame.K_w, pygame.K_UP)

        for _ in range(12):
            player.update(UpKeys(), 1 / 30, world.bounds, world.solid_rects)
        self.assertLess(player.collision_rect.top, bounds.bottom)

        world.set_unlocked_locations({"forgotten_cove"})
        self.assertTrue(
            any(rect in world.solid_rects for rect in hidden_prop_solids)
        )
        self.assertFalse(
            any(
                item.kind
                in ("cove_cliff", "ruins_wall", "passage_wall", "location_gate")
                for item in world.objects
            )
        )

    def test_sites_keep_one_river_and_camera_world_coordinates(self):
        player = Player()
        world = BeachWorld(player.rect)
        self.assertIs(world.grass_field.river, world.river)
        self.assertIsNot(world.shoreline, world.river)

        camera = Camera()
        for location in HIDDEN_LOCATIONS:
            player.rect.center = pygame.Rect(*location.bounds).center
            camera.initialized = False
            camera.follow(player.rect, 0, world.bounds)
            screen_rect = camera.apply(pygame.Rect(*location.bounds))
            self.assertGreater(screen_rect.width, 0)
            self.assertGreater(screen_rect.height, 0)
            self.assertGreaterEqual(camera.offset.x, world.bounds.left)
            self.assertGreaterEqual(camera.offset.y, world.bounds.top)
        cove_center_x = HIDDEN_LOCATIONS[0].bounds[0] + HIDDEN_LOCATIONS[0].bounds[2] // 2
        self.assertGreater(
            world.shoreline.coastline_y(cove_center_x),
            world.shoreline.coastline_y(HIDDEN_LOCATIONS[0].bounds[0]),
        )
        self.assertEqual(world.river.bridge_rect.size, (108, 172))

    def test_fixed_story_artifacts_are_clear_and_diggable(self):
        player = Player()
        world = BeachWorld(player.rect)
        world.set_unlocked_locations(LOCATION_IDS)
        field = TreasureField(
            0,
            player.rect,
            world.bounds,
            world.treasure_obstacles,
        )
        spawns = list(STARTING_STORY_ARTIFACTS)
        for location in HIDDEN_LOCATIONS:
            spawns.extend(location.reward_artifacts)

        for spawn in spawns:
            self.assertFalse(
                any(
                    obstacle.collidepoint(spawn.position)
                    for obstacle in world.solid_rects
                )
            )
            field.add_fixed_treasure(
                spawn.treasure_index,
                spawn.position,
                world.solid_rects,
            )

        for spawn in spawns:
            found = field.dig(spawn.position)
            self.assertIsNotNone(found)
            self.assertEqual(found.definition.index, spawn.treasure_index)

    def test_unlocked_location_art_renders_with_existing_camera(self):
        player = Player()
        world = BeachWorld(player.rect)
        world.set_unlocked_locations(LOCATION_IDS)
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        camera = Camera()

        for location in HIDDEN_LOCATIONS:
            bounds = pygame.Rect(*location.bounds)
            player.rect.center = bounds.center
            camera.initialized = False
            camera.follow(player.rect, 0, world.bounds)
            world.draw_ground(screen, camera, 1.0)
            world.draw_objects(screen, camera, 1.0)


if __name__ == "__main__":
    unittest.main()
