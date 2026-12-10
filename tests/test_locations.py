"""Tests for hidden-site progression, map boundaries, and artifact placement."""

import json
import os
import tempfile
import unittest
from unittest.mock import patch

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
from game.river import Riverbank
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

    def test_tidefinder_anomaly_only_exists_near_an_unopened_sealed_door(self):
        world = BeachWorld(Player().rect)
        world.set_unlocked_locations({"sealed_passage"})
        sealed_door = next(
            item for item in world.objects if item.kind == "sealed_door"
        )
        door_center = pygame.Vector2(sealed_door.rect.center)

        self.assertTrue(world.tidefinder_anomaly_near(door_center, 10))
        self.assertFalse(
            world.tidefinder_anomaly_near(door_center + (100, 0), 10)
        )

        world.set_sealed_door_opened(True)
        self.assertFalse(world.tidefinder_anomaly_near(door_center, 10))

    def test_tide_pools_follow_the_twice_daily_tide_cycle(self):
        world = BeachWorld(Player().rect)
        period = world.TIDE_PERIOD_HOURS

        world.update_tide(0)
        self.assertEqual(world.tide_phase, "high")
        self.assertAlmostEqual(world.tide_level, 1.0)

        world.update_tide(period / 4)
        self.assertEqual(world.tide_phase, "falling")

        world.update_tide(period / 2)
        self.assertEqual(world.tide_phase, "low")
        self.assertAlmostEqual(world.tide_level, 0.0)

        world.update_tide(period * 3 / 4)
        self.assertEqual(world.tide_phase, "rising")
        self.assertEqual(len(world.tide_pool_rects()), 3)

    def test_tide_cycle_rejects_invalid_hours(self):
        for hour in (-0.1, 24, float("nan"), float("inf"), True):
            with self.subTest(hour=hour):
                with self.assertRaises(ValueError):
                    BeachWorld.tide_level_for_hour(hour)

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

        for _ in range(12):
            player.update(
                pygame.Vector2(0, -1),
                1 / 30,
                world.bounds,
                world.solid_rects,
            )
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
        self.assertIsNotNone(world._pier_sprite)
        self.assertEqual(world._pier_sprite.get_size(), (168, 119))
        self.assertEqual(world.river.bridge_rect.size, (108, 172))
        self.assertIsNotNone(world.river._bridge_sprite)
        self.assertEqual(world.river._bridge_sprite.get_size(), (108, 172))
        self.assertEqual(world._rowboat_sprite.get_size(), (78, 39))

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

    def test_sand_texture_stays_world_anchored_when_camera_scrolls(self):
        world = BeachWorld(Player().rect)
        first_camera = Camera()
        second_camera = Camera()
        first_camera.offset.update(400, 640)
        # 70 world units map to an exact 98 pixel offset at the fixed 1.4 zoom.
        second_camera.offset.update(470, 640)
        first = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        second = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        first.fill(settings.SAND_COLOR)
        second.fill(settings.SAND_COLOR)

        world._draw_sand_terrain(first, first_camera)
        world._draw_sand_terrain(second, second_camera)

        shift = round(70 * first_camera.zoom)
        first_overlap = first.subsurface(
            (shift, 0, settings.WINDOW_WIDTH - shift, settings.WINDOW_HEIGHT)
        )
        second_overlap = second.subsurface(
            (0, 0, settings.WINDOW_WIDTH - shift, settings.WINDOW_HEIGHT)
        )
        self.assertEqual(
            pygame.image.tostring(first_overlap, "RGB"),
            pygame.image.tostring(second_overlap, "RGB"),
        )

    def test_collision_spatial_index_returns_local_solids_in_original_order(self):
        world = BeachWorld(Player().rect)
        target = world.solid_rects[len(world.solid_rects) // 2]
        search_rect = target.inflate(30, 30)

        expected = tuple(
            rect for rect in world.solid_rects if rect.colliderect(search_rect)
        )
        candidates = world.collision_candidates(search_rect)

        self.assertEqual(candidates, expected)
        self.assertLess(len(candidates), len(world.solid_rects))

    def test_atlas_field_sprites_render_without_changing_object_geometry(self):
        player = Player()
        world = BeachWorld(player.rect)
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
            32,
        )

        for kind in ("field_tree", "bush", "field_rock", "flower"):
            item = next(
                item for item in world.grass_field.objects if item.kind == kind
            )
            original_rect = item.rect.copy()
            draw_rect = pygame.Rect(40, 40, *item.rect.size)
            screen.fill((0, 0, 0, 0))

            world.grass_field.draw_object(screen, item, draw_rect, 0.0)

            self.assertEqual(item.rect, original_rect)
            self.assertTrue(screen.get_bounding_rect().size != (0, 0))

    def test_field_trees_keep_procedural_drawing_when_atlas_sprite_is_missing(self):
        player = Player()
        world = BeachWorld(player.rect)
        field = world.grass_field
        item = next(item for item in field.objects if item.kind == "field_tree")
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
            32,
        )

        with patch("game.grass_field.load_png", return_value=None):
            field.draw_object(screen, item, pygame.Rect(40, 40, *item.rect.size), 0)

        self.assertTrue(screen.get_bounding_rect().size != (0, 0))

    def test_river_bridge_keeps_procedural_fallback_when_sprite_is_missing(self):
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        with patch("game.river.load_png", return_value=None):
            river = Riverbank(bounds)
        self.assertIsNone(river._bridge_sprite)

        camera = Camera()
        camera.follow(river.bridge_rect, 0, bounds)
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
            32,
        )
        river._draw_bridge(screen, camera)
        self.assertTrue(screen.get_bounding_rect().size != (0, 0))

    def test_pier_keeps_procedural_fallback_when_atlas_sprite_is_missing(self):
        player = Player()
        world = BeachWorld(player.rect)
        world._pier_sprite = None
        pier_anchor = pygame.Rect(637, 466, 168, 119)
        camera = Camera()
        camera.follow(pier_anchor, 0, world.bounds)
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
            32,
        )

        world._draw_pier_and_rowboat(screen, camera, 0.0)

        self.assertTrue(screen.get_bounding_rect().size != (0, 0))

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
