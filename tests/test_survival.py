"""Tests for survival progression, bonfires, and monster protection."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.bonfire import Bonfire, BonfireSystem
from game.difficulty import difficulty_scale
from game.day_night import DayNightCycle
from game.hud import draw_game_hud
from game.menus import draw_results_screen
from game.night_monster import NightMonster
from game.player import Player
from game.sand_snake import SandSnake
from game.session import GameSession
from game.world import BeachWorld


class SurvivalProgressTests(unittest.TestCase):
    def test_dawns_increment_the_run_once_and_survive_results(self):
        cycle = DayNightCycle(start_hour=5.99, day_duration_seconds=86400)
        session = GameSession()

        self.assertTrue(cycle.advance(36))
        session.record_survived_days(cycle.dawns_crossed_last_advance)
        self.assertEqual(session.days_survived, 1)

        self.assertFalse(cycle.advance(1))
        self.assertEqual(cycle.dawns_crossed_last_advance, 0)
        self.assertEqual(session.days_survived, 1)

        session.finish_by_monster()
        self.assertEqual(session.days_survived, 1)
        self.assertEqual(GameSession().days_survived, 0)

    def test_difficulty_increases_gradually_and_has_a_hard_cap(self):
        self.assertEqual(difficulty_scale(0), 0)
        self.assertEqual(difficulty_scale(1), 0.1)
        self.assertEqual(difficulty_scale(10), 1)
        self.assertEqual(difficulty_scale(100), 1)
        with self.assertRaises(ValueError):
            difficulty_scale(-1)

    def test_hud_shows_survival_days_without_a_visible_clock(self):
        pygame.font.init()
        screen = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        background = (12, 14, 16)
        screen.fill(background)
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
            days_survived=7,
            survival_health=80,
            survival_energy=45,
        )
        self.assertIn("Days Survived: 7", rendered_text)
        self.assertEqual(screen.get_at((20, 20))[:3], background)
        self.assertEqual(screen.get_at((640, 30))[:3], background)
        self.assertNotEqual(screen.get_at((20, 80))[:3], background)

        fire = Bonfire((0, 0))
        fire.fuel_seconds = 10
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
            nearby_bonfire=fire,
        )
        self.assertIn("Bonfire: LOW", rendered_text)

        session = GameSession()
        session.record_survived_days(7)
        session.finish_by_monster()
        rendered_text.clear()
        draw_results_screen(
            screen,
            RecordingFont(),
            pygame.font.Font(None, 23),
            pygame.font.Font(None, 42),
            session,
            0,
        )
        self.assertIn("Days survived: 7", rendered_text)


class BonfireTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def setUp(self):
        player = Player()
        self.world = BeachWorld(player.rect)
        self.system = BonfireSystem(self.world)

    def _open_beach_position(self):
        for y in range(settings.BEACH_OBJECT_MIN_Y + 45, settings.BEACH_ZONE_BOTTOM - 40, 35):
            for x in range(80, settings.WORLD_WIDTH - 80, 45):
                position = (x, y)
                if self.system.can_place(position):
                    return position
        self.fail("Could not find a clear beach spot for a bonfire test.")

    def test_driftwood_building_and_unsafe_placement(self):
        self.assertGreaterEqual(len(self.system.resource_rects), 3)
        for resource_rect in self.system.resource_rects[:3]:
            player_rect = pygame.Rect(0, 0, 22, 12)
            player_rect.center = resource_rect.center
            self.assertIn("Collected driftwood", self.system.interact(player_rect))

        self.assertEqual(self.system.driftwood, BonfireSystem.BUILD_COST)
        self.assertFalse(
            self.system.can_place(
                (self.world.bounds.centerx, self.world.river.center_y(self.world.bounds.centerx))
            )
        )
        self.assertFalse(
            self.system.can_place(self.world.market_locations[0].rect.center)
        )

        position = self._open_beach_position()
        self.assertTrue(self.system.begin_placement())
        self.assertTrue(self.system.place(position))
        self.assertEqual(self.system.driftwood, 0)
        self.assertEqual(len(self.system.bonfires), 1)
        self.assertTrue(self.system.bonfires[0].burning)
        self.assertEqual(len(self.system.active_protected_areas), 1)

    def test_fuel_warning_extinguishing_and_relighting(self):
        fire = Bonfire((500, 900))
        fire.fuel_seconds = 31
        fire.update(2)
        self.assertTrue(fire.fuel_low)

        fire.update(29)
        self.assertFalse(fire.burning)
        self.assertEqual(fire.fuel_seconds, 0)

        fire.refuel()
        self.assertTrue(fire.burning)
        self.assertEqual(fire.fuel_seconds, Bonfire.REFUEL_SECONDS)
        fire.update(10)
        self.assertEqual(fire.fuel_seconds, Bonfire.REFUEL_SECONDS - 10)

    def test_nearby_fire_consumes_driftwood_to_refuel(self):
        self.system.driftwood = 1
        position = self._open_beach_position()
        fire = Bonfire(position)
        fire.fuel_seconds = 5
        self.system.bonfires.append(fire)
        player_rect = pygame.Rect(0, 0, 22, 12)
        player_rect.center = position

        self.assertEqual(
            self.system.interact(player_rect),
            "Added driftwood to the bonfire.",
        )
        self.assertEqual(fire.fuel_seconds, 125)
        self.assertEqual(self.system.driftwood, 0)
        self.system.update(125)
        self.assertFalse(fire.burning)
        self.assertEqual(self.system.active_protected_areas, ())

        self.system.driftwood = 1
        self.assertEqual(
            self.system.interact(player_rect),
            "Added driftwood to the bonfire.",
        )
        self.assertTrue(fire.burning)
        self.assertEqual(fire.fuel_seconds, Bonfire.REFUEL_SECONDS)

    def test_reset_clears_only_run_local_bonfire_state(self):
        self.system.driftwood = 3
        self.system.collected_resources.add(0)
        self.system.bonfires.append(Bonfire((500, 900)))
        self.system.placement_mode = True

        self.system.reset()

        self.assertEqual(self.system.driftwood, 0)
        self.assertEqual(self.system.collected_resources, set())
        self.assertEqual(self.system.bonfires, [])
        self.assertFalse(self.system.placement_mode)


class ProtectionAndDifficultyTests(unittest.TestCase):
    def test_shadow_stops_at_protection_and_escapes_a_newly_lit_radius(self):
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        monster = NightMonster(bounds, (), seed=8)
        home = monster.dark_areas[0]
        fire_center = pygame.Vector2(home.left + 300, home.top + 260)
        monster.home_area = home
        monster.position.update(fire_center.x - 240, fire_center.y - 54)
        monster._sync_rects()
        monster.state = "chasing"
        monster._night_active = True
        monster.wander_target.update(monster.rect.center)
        protected = ((fire_center, Bonfire.PROTECTION_RADIUS),)

        player = pygame.Rect(0, 0, 22, 12)
        player.center = (fire_center.x + 500, fire_center.y - 54)
        self.assertFalse(monster.update(4.0, True, player, 0, protected))
        self.assertGreaterEqual(
            pygame.Vector2(monster.collision_rect.center).distance_to(fire_center),
            Bonfire.PROTECTION_RADIUS,
        )

        player.center = fire_center
        self.assertFalse(monster.update(0.1, True, player, 0, protected))
        self.assertNotEqual(monster.state, "chasing")

        monster.position.update(fire_center.x, fire_center.y - 54)
        monster._sync_rects()
        self.assertFalse(monster.update(4.0, True, player, 0, protected))
        self.assertGreaterEqual(
            pygame.Vector2(monster.collision_rect.center).distance_to(fire_center),
            Bonfire.PROTECTION_RADIUS,
        )

    def test_sand_snake_is_not_given_bonfire_protection(self):
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        snake = SandSnake(bounds, (), seed=3)
        player = pygame.Rect(1269, 990, 22, 12)
        snake.update(0.1, True, player)
        snake.head_position.update(player.center)
        snake._sync_rects()
        snake.state = "chasing"

        self.assertFalse(snake.update(0.016, True, player))
        self.assertTrue(snake.attack_active)
        self.assertTrue(
            snake.update(snake.ATTACK_SECONDS, True, player)
        )

    def test_both_monsters_receive_capped_run_difficulty(self):
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        player = pygame.Rect(1270, 940, 22, 12)
        shadow = NightMonster(bounds, (), seed=8)
        snake = SandSnake(bounds, (), seed=103)

        shadow.update(0, True, player, 100)
        snake.update(0, True, player, 100)
        self.assertEqual(shadow.current_difficulty, 1)
        self.assertEqual(snake.current_difficulty, 1)


if __name__ == "__main__":
    unittest.main()
