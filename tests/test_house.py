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
from game.camera import Camera
from game.collection import CollectionBook
from game.customization import CosmeticWardrobe
from game.day_night import DayNightCycle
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

    def test_bed_is_interactable_and_house_walls_protect_monsters(self):
        house = PlayerHouse()
        player = Player()
        player.set_position((200, 300))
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
                    return 200

            def next_events():
                frame = state["frame"] + 1
                state["frame"] = frame
                active_player = players[-1] if players else None
                if frame == 1 and active_player is not None:
                    active_player.set_position(
                        worlds[0].player_house.exterior_spawn
                    )
                    return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)]
                if frame == 2 and active_player is not None:
                    active_player.set_position((200, 300))
                    return [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_e),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e),
                    ]
                if frame == 3:
                    state["daytime_sleep_denied"] = (
                        state["confirmations"] == 0
                    )
                    cycles[0].total_game_seconds = 22 * 3600
                    active_player.set_position((200, 300))
                    return [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_e),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e),
                    ]
                if frame == 5:
                    state["after_cancel_time"] = cycles[0].total_game_seconds
                    active_player.set_position((200, 300))
                    return [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_ESCAPE),
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_e),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e),
                    ]
                if frame == 4:
                    state["cancel_time"] = cycles[0].total_game_seconds
                    return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)]
                if frame == 6:
                    return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)]
                if 7 <= frame <= 10:
                    state["calls_during_sleep"].append(state["monster_calls"])
                if frame == 10 and active_player is not None:
                    active_player.set_position(PlayerHouse.INTERIOR_SPAWN)
                    return [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN),
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_e),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e),
                    ]
                if frame == 11:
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
