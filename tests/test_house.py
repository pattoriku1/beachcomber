"""Tests for the player cottage, sleeping, and related item artwork."""

import os
import tempfile
import unittest
from collections import defaultdict, deque
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game import app as beachcomber_app
from game.asset_loader import load_png
from game.camera import Camera
from game.collection import CollectionBook
from game.core_progression import CoreProgression
from game.customization import CosmeticWardrobe
from game.day_night import DayNightCycle
from game.house import _draw_asset
from game.house import (
    HouseProgress,
    PlayerHouse,
    SLEEP_OPTIONS,
    sleep_button_rects,
)
from game.item_art import ITEM_IDS, draw_item_icon
from game.night_monster import NightMonster
from game.player import Player
from game.preferences import GamePreferences
from game.sand_snake import SandSnake
from game.session import GameSession
from game.story import StoryJournal
from game.upgrades import UpgradeManager
from game.world import BeachWorld


def _player_rect_at(position):
    return pygame.Rect(
        round(position[0]) + settings.PLAYER_COLLISION_OFFSET[0],
        round(position[1]) + settings.PLAYER_COLLISION_OFFSET[1],
        settings.PLAYER_COLLISION_WIDTH,
        settings.PLAYER_COLLISION_HEIGHT,
    )


def _reachable(start, is_goal, bounds, solids, step):
    start = (round(start[0]), round(start[1]))
    pending = deque((start,))
    visited = {start}
    while pending:
        position = pending.popleft()
        collision_rect = _player_rect_at(position)
        if is_goal(collision_rect):
            return True
        for delta_x, delta_y in (
            (step, 0),
            (-step, 0),
            (0, step),
            (0, -step),
        ):
            candidate = (
                position[0] + delta_x,
                position[1] + delta_y,
            )
            if candidate in visited:
                continue
            if not (
                bounds.left
                <= candidate[0]
                <= bounds.right - settings.PLAYER_WIDTH
                and bounds.top
                <= candidate[1]
                <= bounds.bottom - settings.PLAYER_HEIGHT
            ):
                continue
            if any(
                _player_rect_at(candidate).colliderect(solid)
                for solid in solids
            ):
                continue
            visited.add(candidate)
            pending.append(candidate)
    return False


class HouseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_interior_furniture_is_scaled_to_the_player(self):
        house = PlayerHouse()
        bed = house.BED_RECT
        table = house.TABLE_RECT

        self.assertLessEqual(bed.width, settings.PLAYER_WIDTH * 5)
        self.assertLessEqual(bed.height, settings.PLAYER_HEIGHT * 3)
        self.assertLessEqual(table.width, settings.PLAYER_WIDTH * 4)
        self.assertLessEqual(table.height, settings.PLAYER_HEIGHT * 1.5)
        self.assertTrue(house.BED_SOLID.contains(bed))
        self.assertTrue(table.contains(house.TABLE_SOLID))

    def test_bed_sprite_uses_reserved_position_and_keeps_procedural_fallback(self):
        house = PlayerHouse()
        self.assertEqual(house.BED_SPRITE_PATH, "cottage/interior/furniture/bed.png")
        self.assertEqual(house.BED_SPRITE_SIZE, (202, 154))
        self.assertEqual(house.BED_RECT, pygame.Rect(228, 202, 190, 142))
        self.assertEqual(house.BED_SOLID, pygame.Rect(218, 190, 210, 166))
        self.assertEqual(house.BED_INTERACTION_RECT, pygame.Rect(190, 352, 282, 108))
        self.assertEqual(house.BED_SOLID.bottom, 356)

        screen = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        sprite = pygame.Surface(house.BED_SPRITE_SIZE, pygame.SRCALPHA, 32)
        sprite.fill((31, 61, 91, 255))
        with patch("game.house.load_png", return_value=sprite) as load_png:
            house._draw_bed(screen)

        load_png.assert_called_once_with(house.BED_SPRITE_PATH, house.BED_SPRITE_SIZE)
        self.assertEqual(screen.get_at((235, 207)), (31, 61, 91, 255))

        with patch("game.house.load_png", return_value=None):
            with patch.object(house, "_draw_bed_procedural") as procedural:
                house._draw_bed(screen)
        procedural.assert_called_once_with(screen)

    def test_provided_bed_png_loads_and_draws_at_reserved_location(self):
        house = PlayerHouse()
        sprite = load_png(house.BED_SPRITE_PATH, house.BED_SPRITE_SIZE)
        self.assertIsNotNone(sprite)
        self.assertEqual(sprite.get_size(), (202, 154))

        opaque_pixel = next(
            (
                (x, y)
                for y in range(sprite.get_height())
                for x in range(sprite.get_width())
                if sprite.get_at((x, y)).a == 255
            ),
            None,
        )
        self.assertIsNotNone(opaque_pixel)

        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
            32,
        )
        with patch("game.house.load_png", wraps=load_png) as cached_loader:
            house._draw_bed(screen)

        cached_loader.assert_called_once_with(house.BED_SPRITE_PATH, house.BED_SPRITE_SIZE)
        sprite_x, sprite_y = opaque_pixel
        screen_x = house.BED_RECT.x + house.BED_SPRITE_OFFSET[0] + sprite_x
        screen_y = house.BED_RECT.y + house.BED_SPRITE_OFFSET[1] + sprite_y
        self.assertEqual(screen.get_at((screen_x, screen_y)), sprite.get_at(opaque_pixel))

    def test_atlas_seafoam_rug_loads_and_keeps_procedural_fallback(self):
        house = PlayerHouse()
        sprite = load_png(house.BED_RUG_ASSET_PATH, house.BED_RUG_ASSET_SIZE)
        self.assertIsNotNone(sprite)
        self.assertEqual(sprite.get_size(), house.BED_RUG_ASSET_SIZE)

        screen = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        with patch("game.house.load_png", wraps=load_png) as cached_loader:
            house._draw_bed_rug(screen)
        cached_loader.assert_called_once_with(
            house.BED_RUG_ASSET_PATH,
            house.BED_RUG_ASSET_SIZE,
        )

        with patch("game.house.load_png", return_value=None):
            with patch("game.house._draw_rug") as procedural:
                house._draw_bed_rug(screen)
        procedural.assert_called_once_with(
            screen,
            house.BED_RUG_RECT,
            ((73, 91, 80), (119, 126, 101), (92, 107, 86)),
            20,
        )

    def test_cottage_atlas_furniture_and_decor_draw_in_the_existing_layout(self):
        house = PlayerHouse()
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        integrated_assets = {
            "cottage/interior/furniture/bedside_table_lantern.png",
            "cottage/interior/furniture/bookshelf_vine.png",
            "cottage/interior/furniture/storage_chest.png",
            "cottage/interior/furniture/kitchen_stove_sink.png",
            "cottage/interior/furniture/table_lantern_mug.png",
            "cottage/interior/furniture/stool.png",
            "cottage/interior/furniture/console_plant_seascape.png",
            "cottage/interior/decorations/palm_large_pot.png",
            "cottage/interior/decorations/palm_small_pot.png",
            "cottage/interior/decorations/canvas_sack.png",
            "cottage/interior/decorations/rug_round_woven.png",
            "cottage/interior/decorations/frame_shell.png",
            "cottage/interior/decorations/frame_seascape.png",
            "cottage/interior/decorations/ship_wheel.png",
            "cottage/interior/decorations/banner_anchor.png",
            "cottage/interior/decorations/hook_rack.png",
            "cottage/interior/lighting/lantern_large.png",
        }

        with patch("game.house._draw_asset", wraps=_draw_asset) as draw_asset, patch(
            "game.house.load_png",
            wraps=load_png,
        ) as cached_loader:
            house.draw_interior(screen, "day")

        drawn_assets = {
            call.args[1]
            for call in draw_asset.call_args_list
        }
        self.assertTrue(integrated_assets.issubset(drawn_assets))
        loaded_assets = {
            call.args[0]
            for call in cached_loader.call_args_list
        }
        self.assertTrue(
            {
                "cottage/interior/windows/window_ocean.png",
                "cottage/interior/windows/window_paned.png",
            }.issubset(loaded_assets)
        )
        self.assertEqual(house.BED_SOLID, pygame.Rect(218, 190, 210, 166))
        self.assertEqual(house.BED_INTERACTION_RECT, pygame.Rect(190, 352, 282, 108))
        self.assertEqual(house.EXIT_INTERACTION_RECT, pygame.Rect(570, 525, 140, 112))

    def test_bookshelf_atlas_missing_asset_uses_procedural_fallback(self):
        house = PlayerHouse()
        screen = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        with patch("game.house.load_png", return_value=None), patch.object(
            house,
            "_draw_bookshelf",
            wraps=house._draw_bookshelf,
        ) as draw_bookshelf:
            house._draw_bookshelf(screen)
        draw_bookshelf.assert_called_once_with(screen)
        self.assertNotEqual(screen.get_at((509, 163)), (0, 0, 0, 255))

    def test_bed_blocks_entry_but_is_approachable_from_each_side(self):
        house = PlayerHouse()
        bed = house.BED_SOLID
        center_y = bed.centery - settings.PLAYER_COLLISION_OFFSET[1] - (
            settings.PLAYER_COLLISION_HEIGHT // 2
        )
        side_positions = (
            (
                (
                    bed.left
                    - settings.PLAYER_COLLISION_OFFSET[0]
                    - settings.PLAYER_COLLISION_WIDTH,
                    center_y,
                ),
                pygame.Vector2(1, 0),
            ),
            (
                (bed.right - settings.PLAYER_COLLISION_OFFSET[0], center_y),
                pygame.Vector2(-1, 0),
            ),
            (
                (
                    bed.centerx - settings.PLAYER_WIDTH // 2,
                    bed.top
                    - settings.PLAYER_COLLISION_OFFSET[1]
                    - settings.PLAYER_COLLISION_HEIGHT,
                ),
                pygame.Vector2(0, 1),
            ),
            (
                (
                    bed.centerx - settings.PLAYER_WIDTH // 2,
                    bed.bottom - settings.PLAYER_COLLISION_OFFSET[1],
                ),
                pygame.Vector2(0, -1),
            ),
        )
        for position, direction in side_positions:
            player = Player()
            player.set_position(position)
            before = player.position.copy()
            player.update(
                direction,
                0.25,
                house.INTERIOR_BOUNDS,
                house.interior_solids,
            )
            self.assertEqual(player.position, before)

        self.assertTrue(
            house.near_bed(
                _player_rect_at(
                    (
                        bed.centerx - settings.PLAYER_WIDTH // 2,
                        bed.bottom - settings.PLAYER_COLLISION_OFFSET[1],
                    )
                )
            )
        )

        approaches = (
            pygame.Rect(bed.left - 32, bed.top + 24, 30, 34),
            pygame.Rect(bed.right + 4, bed.top + 24, 30, 34),
            pygame.Rect(bed.centerx - 30, bed.top - 32, 60, 30),
            pygame.Rect(bed.centerx - 30, bed.bottom + 2, 60, 30),
        )
        for approach in approaches:
            self.assertTrue(
                _reachable(
                    house.INTERIOR_SPAWN,
                    lambda player_rect, target=approach: player_rect.colliderect(
                        target
                    ),
                    house.INTERIOR_BOUNDS,
                    house.interior_solids,
                    16,
                )
            )

    def test_house_has_a_clear_safe_and_accessible_world_placement(self):
        player = Player()
        world = BeachWorld(player.rect)
        house = world.player_house
        house_rect = house.EXTERIOR_RECT

        self.assertTrue(world.bounds.contains(house_rect))
        self.assertLess(house_rect.bottom, settings.BEACH_ZONE_BOTTOM)
        self.assertFalse(
            player.rect.inflate(250, 250).colliderect(house_rect)
        )
        self.assertFalse(
            any(
                house_rect.colliderect(location.rect)
                for location in world.market_locations
            )
        )
        self.assertFalse(
            any(
                house_rect.colliderect(pygame.Rect(*location.bounds))
                for location in world.hidden_locations.values()
            )
        )
        self.assertFalse(
            any(
                item.kind != "player_house"
                and house_rect.inflate(90, 90).colliderect(item.rect)
                for item in world.objects
            )
        )
        self.assertTrue(
            _reachable(
                player.position,
                house.near_entrance,
                world.bounds,
                world.solid_rects,
                20,
            )
        )

        player.set_position(house.exterior_spawn)
        self.assertTrue(house.near_entrance(player.collision_rect))
        self.assertFalse(
            any(
                player.collision_rect.colliderect(solid)
                for solid in world.solid_rects
            )
        )

    def test_player_can_enter_exit_and_move_inside_the_house(self):
        player = Player()
        house = PlayerHouse()
        exterior_position = house.exterior_spawn.copy()
        player.set_position(exterior_position)

        self.assertTrue(house.enter(player))
        self.assertTrue(house.inside)
        self.assertEqual(player.position, pygame.Vector2(house.INTERIOR_SPAWN))
        self.assertTrue(house.near_exit(player.collision_rect))
        self.assertTrue(
            _reachable(
                player.position,
                house.near_bed,
                house.INTERIOR_BOUNDS,
                house.interior_solids,
                16,
            )
        )
        self.assertTrue(
            _reachable(
                player.position,
                house.near_exit,
                house.INTERIOR_BOUNDS,
                house.interior_solids,
                16,
            )
        )

        previous_position = player.position.copy()
        player.update(
            pygame.Vector2(1, 0),
            0.25,
            house.INTERIOR_BOUNDS,
            house.interior_solids,
        )
        self.assertGreater(player.position.x, previous_position.x)
        self.assertFalse(
            any(
                player.collision_rect.colliderect(solid)
                for solid in house.interior_solids
            )
        )

        self.assertTrue(house.exit(player))
        self.assertFalse(house.inside)
        self.assertEqual(player.position, exterior_position)
        self.assertFalse(house.exit(player))

    def test_new_game_spawn_is_at_bed_and_clear_of_furniture(self):
        player = Player()
        house = PlayerHouse()
        house.enter(
            player,
            spawn_position=house.STARTING_BED_SPAWN,
        )

        self.assertTrue(house.near_bed(player.collision_rect))
        self.assertFalse(
            any(
                player.collision_rect.colliderect(solid)
                for solid in house.interior_solids
            )
        )

    def test_starter_kit_is_reachable_from_the_cottage_spawn(self):
        house = PlayerHouse()
        player = Player()
        house.enter(player)

        self.assertTrue(house.near_starter_kit(player.collision_rect))
        self.assertFalse(
            house.near_starter_kit(
                pygame.Rect(900, 500, 22, 12)
            )
        )

        screen = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        house.draw_interior(screen, "day", starter_kit_available=True)

    def test_workbench_is_interactable_from_a_clear_approach(self):
        house = PlayerHouse()
        player = Player()
        player.set_position((612, 406))

        self.assertTrue(house.near_workbench(player.collision_rect))
        self.assertFalse(
            house.near_workbench(pygame.Rect(900, 500, 22, 12))
        )

    def test_wardrobe_closet_is_interactable_from_outside_its_solid(self):
        house = PlayerHouse()
        player = Player()
        player.set_position((930, 350))

        self.assertTrue(house.near_closet(player.collision_rect))
        self.assertFalse(player.collision_rect.colliderect(house.CLOSET_SOLID))

    def test_doorway_triggers_require_crossing_and_keep_safe_spawn(self):
        house = PlayerHouse()
        door_center = house.EXTERIOR_RECT.centerx
        exterior_threshold = house.exterior_solid_rect.bottom
        outside = pygame.Rect(door_center - 11, exterior_threshold + 3, 22, 12)
        at_door = outside.move(0, -3)

        self.assertTrue(house.crossed_entrance(outside, at_door))
        self.assertFalse(house.crossed_entrance(at_door, outside))
        beside_door = at_door.move(-45, 0)
        self.assertFalse(house.crossed_entrance(outside, beside_door))

        exit_threshold = house.interior_solids[3].top
        inside = pygame.Rect(620, exit_threshold - 14, 22, 12)
        across_exit = inside.move(0, 2)
        self.assertTrue(house.crossed_exit(inside, across_exit))
        outside_gap = pygame.Rect(550, exit_threshold - 14, 22, 12)
        self.assertFalse(
            house.crossed_exit(outside_gap, outside_gap.move(0, 2))
        )

        player = Player()
        doorstep = house.exterior_doorstep_spawn
        player.set_position(doorstep)
        self.assertFalse(player.collision_rect.colliderect(house.exterior_solid_rect))
        self.assertTrue(
            house.enter(player, return_position=doorstep)
        )
        self.assertTrue(house.exit(player))
        self.assertEqual(player.position, doorstep)
        self.assertFalse(player.collision_rect.colliderect(house.exterior_solid_rect))

    def test_bed_is_interactable_and_house_walls_protect_monsters(self):
        house = PlayerHouse()
        player = Player()
        player.set_position((200, 360))
        self.assertTrue(house.near_bed(player.collision_rect))
        self.assertFalse(house.near_exit(player.collision_rect))

        world = BeachWorld(player.rect)
        home = world.player_house
        player.set_position(home.exterior_spawn)
        night_monster = NightMonster(world.bounds, world.solid_rects, seed=2)
        snake = SandSnake(world.bounds, world.solid_rects, seed=2)
        self.assertFalse(
            night_monster.update(
                0.1,
                True,
                player.collision_rect,
                safe_areas=(home.monster_safe_area,),
            )
        )
        self.assertFalse(
            snake.update(
                0.1,
                True,
                player.collision_rect,
                safe_areas=(home.monster_safe_area,),
            )
        )
        self.assertFalse(night_monster.visible)
        self.assertFalse(snake.visible)

    def test_sleeping_skips_one_night_and_daytime_sleep_is_rejected(self):
        cycle = DayNightCycle(start_hour=22, day_duration_seconds=86400)
        self.assertTrue(cycle.advance_until_morning())
        self.assertEqual(cycle.time_label, "6:00 AM")
        self.assertEqual(cycle.phase, "day")
        self.assertEqual(cycle.dawns_crossed_last_advance, 1)
        self.assertFalse(cycle.advance(1))
        self.assertEqual(cycle.dawns_crossed_last_advance, 0)
        with self.assertRaises(ValueError):
            cycle.advance_until_morning()

    def test_home_clock_and_sleep_count_persist_and_reset(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "house.json")
            progress = HouseProgress(save_path)
            progress.record_sleep(6 * 3600)

            restored = HouseProgress(save_path)
            self.assertEqual(restored.start_hour, 6)
            self.assertEqual(restored.sleep_count, 1)

            restored.reset()
            reset = HouseProgress(save_path)
            self.assertEqual(reset.start_hour, settings.IN_GAME_START_HOUR)
            self.assertEqual(reset.sleep_count, 0)

    def test_item_icons_are_distinct_and_drawable_at_hud_size(self):
        icons = []
        for item_id in ITEM_IDS:
            surface = pygame.Surface((32, 32), pygame.SRCALPHA)
            draw_item_icon(surface, item_id, (16, 16), size=24)
            icons.append(pygame.image.tobytes(surface, "RGBA"))
            self.assertTrue(
                any(
                    surface.get_at((x, y)).a
                    for x in range(32)
                    for y in range(32)
                )
            )
        self.assertEqual(len(set(icons)), len(ITEM_IDS))

    def test_house_lamp_and_interior_effects_animate(self):
        house = PlayerHouse()
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        camera = Camera()
        house.draw_interior(screen, "night")
        first_frame = pygame.image.tobytes(screen, "RGBA")
        house.update(0.35)
        screen.fill((0, 0, 0, 0))
        house.draw_interior(screen, "night")
        second_frame = pygame.image.tobytes(screen, "RGBA")
        self.assertNotEqual(first_frame, second_frame)

        screen.fill((0, 0, 0, 0))
        lamp_x, lamp_y = house.exterior_lamp_position
        camera.offset.update(
            lamp_x - settings.WINDOW_WIDTH / (2 * camera.zoom),
            lamp_y - settings.WINDOW_HEIGHT / (2 * camera.zoom),
        )
        house.draw_exterior_glow(screen, camera, True)
        self.assertTrue(
            any(
                screen.get_at((x, y)).a
                for x in range(settings.WINDOW_WIDTH)
                for y in range(settings.WINDOW_HEIGHT)
            )
        )

    def test_interior_draw_layers_player_by_depth(self):
        house = PlayerHouse()
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        draw_order = []
        with patch.object(
            house,
            "_draw_center_table",
            side_effect=lambda target: draw_order.append("table"),
        ), patch.object(
            house,
            "_draw_console",
            side_effect=lambda target: draw_order.append("console"),
        ):
            house.draw_interior(
                screen,
                "day",
                lambda target: draw_order.append("player"),
                player_depth=450,
            )

        self.assertLess(draw_order.index("table"), draw_order.index("player"))
        self.assertLess(draw_order.index("player"), draw_order.index("console"))

    def test_app_sleep_cancel_confirm_progress_and_monster_safety(self):
        with tempfile.TemporaryDirectory() as folder:
            save_root = Path(folder)
            players = []
            worlds = []
            sessions = []
            cycles = []
            state = {
                "frame": -1,
                "cancel_time": None,
                "after_cancel_time": None,
                "monster_calls": 0,
                "calls_during_door": [],
                "calls_during_sleep": [],
                "confirmations": 0,
            }

            def store_factory(store_class, filename):
                return lambda: store_class(save_root / filename)

            def make_player():
                player = Player()
                players.append(player)
                return player

            def make_world(*args):
                world = BeachWorld(*args)
                worlds.append(world)
                return world

            def make_session():
                session = GameSession()
                sessions.append(session)
                return session

            def make_cycle(start_hour):
                cycle = DayNightCycle(
                    start_hour=start_hour,
                    day_duration_seconds=86400,
                )
                cycles.append(cycle)
                return cycle

            class Clock:
                def tick(self, frame_rate):
                    if frame_rate != settings.FPS:
                        raise AssertionError("Unexpected application frame rate.")
                    return 16 if state["frame"] + 1 in (1, 16) else 200

            def next_events():
                frame = state["frame"] + 1
                state["frame"] = frame
                active_player = players[-1] if players else None
                if frame == 1 and active_player is not None:
                    home = worlds[0].player_house
                    active_player.set_position(
                        (
                            home.EXTERIOR_RECT.centerx
                            - settings.PLAYER_WIDTH // 2,
                            home.exterior_solid_rect.bottom
                            + 4
                            - settings.PLAYER_COLLISION_OFFSET[1],
                        )
                    )
                    return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP)]
                if 2 <= frame <= 5:
                    state["calls_during_door"].append(state["monster_calls"])
                if frame == 2:
                    return [pygame.event.Event(pygame.KEYUP, key=pygame.K_UP)]
                if frame == 6 and active_player is not None:
                    active_player.set_position((200, 300))
                    state["daytime_sleep_denied"] = (
                        state["confirmations"] == 0
                    )
                    return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)]
                if frame == 7 and active_player is not None:
                    cycles[0].total_game_seconds = 22 * 3600
                    active_player.set_position((200, 300))
                    return [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_e),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e),
                    ]
                if frame == 8:
                    state["cancel_time"] = cycles[0].total_game_seconds
                    return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)]
                if frame == 9 and active_player is not None:
                    state["after_cancel_time"] = cycles[0].total_game_seconds
                    tired_progress = CoreProgression(
                        save_root / "core_progression.json"
                    )
                    tired_progress.damage_health(35)
                    tired_progress.consume_energy(60)
                    tired_progress.save()
                    active_player.set_position((200, 300))
                    return [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_ESCAPE),
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_e),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e),
                    ]
                if frame == 10:
                    return [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_e),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
                    ]
                if 11 <= frame <= 14:
                    state["calls_during_sleep"].append(state["monster_calls"])
                if frame == 15 and active_player is not None:
                    recovered = CoreProgression(
                        save_root / "core_progression.json"
                    )
                    self.assertEqual(recovered.health, 100)
                    self.assertEqual(recovered.energy, 100)
                    active_player.set_position((620, 400))
                    return [pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN)]
                if frame == 16 and active_player is not None:
                    exit_threshold = worlds[0].player_house.interior_solids[3].top
                    active_player.set_position(
                        (
                            620,
                            exit_threshold
                            - settings.PLAYER_COLLISION_OFFSET[1]
                            - settings.PLAYER_COLLISION_HEIGHT
                            - 4,
                        )
                    )
                    return [
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN),
                    ]
                if frame == 17:
                    return [pygame.event.Event(pygame.KEYUP, key=pygame.K_DOWN)]
                if frame == 21:
                    state["exited_house"] = not worlds[0].player_house.inside
                    return [pygame.event.Event(pygame.QUIT)]
                if frame == 0:
                    return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
                return []

            def monster_update(*args, **kwargs):
                if not args and not kwargs:
                    raise AssertionError("Monster updates need frame data.")
                state["monster_calls"] += 1
                return False

            draw_sleep_confirmation = PlayerHouse.draw_sleep_confirmation

            def record_sleep_confirmation(house, *args, **kwargs):
                state["confirmations"] += 1
                return draw_sleep_confirmation(house, *args, **kwargs)

            def store_replacements():
                return {
                    "CollectionBook": store_factory(
                        CollectionBook,
                        "collection.json",
                    ),
                    "CoreProgression": store_factory(
                        CoreProgression,
                        "core_progression.json",
                    ),
                    "HouseProgress": store_factory(
                        HouseProgress,
                        "house.json",
                    ),
                    "StoryJournal": store_factory(
                        StoryJournal,
                        "story.json",
                    ),
                    "UpgradeManager": store_factory(
                        UpgradeManager,
                        "upgrades.json",
                    ),
                    "CosmeticWardrobe": store_factory(
                        CosmeticWardrobe,
                        "cosmetics.json",
                    ),
                    "GamePreferences": store_factory(
                        GamePreferences,
                        "settings.json",
                    ),
                    "Player": make_player,
                    "BeachWorld": make_world,
                    "GameSession": make_session,
                    "DayNightCycle": make_cycle,
                }

            with ExitStack() as patches:
                for name, replacement in store_replacements().items():
                    patches.enter_context(
                        patch.object(beachcomber_app, name, replacement)
                    )
                patches.enter_context(
                    patch.object(pygame.time, "Clock", Clock)
                )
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
                patches.enter_context(
                    patch.object(
                        NightMonster,
                        "update",
                        new=monster_update,
                    )
                )
                patches.enter_context(
                    patch.object(
                        SandSnake,
                        "update",
                        new=monster_update,
                    )
                )
                patches.enter_context(
                    patch.object(
                        PlayerHouse,
                        "draw_sleep_confirmation",
                        new=record_sleep_confirmation,
                    )
                )
                try:
                    beachcomber_app.run()
                    self.assertFalse(pygame.get_init())
                finally:
                    pygame.init()

            self.assertAlmostEqual(
                state["after_cancel_time"] - state["cancel_time"],
                0.2,
            )
            self.assertTrue(state["daytime_sleep_denied"])
            self.assertEqual(len(state["calls_during_sleep"]), 4)
            self.assertEqual(len(set(state["calls_during_sleep"])), 1)
            self.assertEqual(len(state["calls_during_door"]), 4)
            self.assertEqual(len(set(state["calls_during_door"])), 1)
            self.assertTrue(state["exited_house"])
            self.assertEqual(sessions[0].days_survived, 1)
            self.assertEqual(
                sessions[0].survival_bonus,
                settings.NIGHT_SURVIVAL_BONUS,
            )
            self.assertEqual(cycles[0].phase, "day")
            restored_home = HouseProgress(save_root / "house.json")
            self.assertEqual(restored_home.sleep_count, 1)
            self.assertAlmostEqual(
                restored_home.start_hour,
                cycles[0].hour,
                delta=1e-8,
            )

    def test_sleep_confirmation_has_sleep_and_cancel_choices(self):
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        font = pygame.font.Font(None, 28)
        small_font = pygame.font.Font(None, 23)
        house = PlayerHouse()

        self.assertEqual(SLEEP_OPTIONS, ("Sleep", "Cancel"))
        self.assertEqual(len(sleep_button_rects()), 2)
        house.draw_sleep_confirmation(screen, font, small_font, 0)


if __name__ == "__main__":
    unittest.main()
