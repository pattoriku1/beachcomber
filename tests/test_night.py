"""Focused tests for nighttime gameplay and its persistent settings."""

import json
import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.audio import AudioManager
from game.camera import Camera
from game.day_night import DayNightCycle
from game.night_monster import NightMonster
from game.player import Player
from game.sand_snake import SandSnake
from game.menus import (
    SETTINGS_OPTIONS,
    draw_settings_menu,
    settings_button_rects,
    settings_slider_rects,
)
from game.preferences import GamePreferences
from game.session import GameSession
from game.upgrades import UpgradeManager


class FixedCameraTests(unittest.TestCase):
    def test_zoom_is_fixed_and_follow_remains_smooth_and_clamped(self):
        pygame.init()
        camera = Camera()
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        self.assertEqual(camera.zoom, 1.4)
        with self.assertRaises(AttributeError):
            setattr(camera, "zoom", 1.0)

        camera.follow(pygame.Rect(500, 500, 24, 32), 0, bounds)
        initial_offset = camera.offset.copy()
        camera.follow(pygame.Rect(700, 700, 24, 32), 1 / 60, bounds)
        self.assertGreater(camera.offset.x, initial_offset.x)
        self.assertLess(camera.offset.x, 700 - camera.visible_world_width / 2 + 12)

        camera.follow(pygame.Rect(0, 0, 24, 32), 1, bounds)
        self.assertGreaterEqual(camera.offset.x, bounds.left)
        self.assertGreaterEqual(camera.offset.y, bounds.top)
        self.assertLessEqual(
            camera.offset.x,
            bounds.right - camera.visible_world_width,
        )
        self.assertLessEqual(
            camera.offset.y,
            bounds.bottom - camera.visible_world_height,
        )


class DayNightCycleTests(unittest.TestCase):
    def test_directional_flashlight_masks_are_cached_per_facing(self):
        cycle = DayNightCycle(start_hour=22)
        down = cycle._light_mask(210, 370, "cone_down", 0.34)
        right = cycle._light_mask(370, 210, "cone_right", 0.34)

        self.assertIs(down, cycle._light_mask(210, 370, "cone_down", 0.34))
        self.assertLess(down.get_at((105, 150)).a, down.get_at((8, 150)).a)
        self.assertLess(right.get_at((150, 105)).a, right.get_at((150, 8)).a)

    def test_player_light_is_a_warm_directional_cone_without_a_halo(self):
        pygame.init()
        cycle = DayNightCycle(start_hour=22)
        camera = Camera()
        camera.offset.update(300, 300)
        player = pygame.Rect(500, 500, 20, 24)
        screen = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        screen.fill((180, 180, 180))

        cycle.draw_lighting(screen, camera, player, "down", player_light_enabled=False)
        baseline = screen.copy()
        cycle.draw_lighting(screen, camera, player, "down", player_light_enabled=True)

        origin = camera.apply(player).center
        outside_cone = (origin[0] - 60, origin[1])
        inside_cone = (origin[0], origin[1] + 110)
        self.assertEqual(
            cycle._lighting_surface.get_at(outside_cone).a,
            224,
        )
        self.assertLess(
            cycle._lighting_surface.get_at(inside_cone).a,
            cycle._lighting_surface.get_at(outside_cone).a,
        )
        self.assertGreater(
            screen.get_at(inside_cone).r,
            baseline.get_at(inside_cone).r,
        )

    def test_phase_boundaries_and_dawn_reward_signal(self):
        cycle = DayNightCycle(start_hour=5.99, day_duration_seconds=86400)
        self.assertEqual(cycle.phase, "night")
        self.assertTrue(cycle.advance(36))
        self.assertEqual(cycle.time_label, "6:00 AM")
        self.assertEqual(cycle.phase, "day")
        self.assertEqual(cycle.dawns_crossed_last_advance, 1)
        self.assertFalse(cycle.advance(1))
        self.assertEqual(cycle.dawns_crossed_last_advance, 0)

        cycle = DayNightCycle(start_hour=17.99, day_duration_seconds=86400)
        cycle.advance(36)
        self.assertEqual(cycle.phase, "evening")
        self.assertEqual(cycle.darkness_alpha, 0)
        cycle.advance(3600)
        self.assertGreater(cycle.darkness_alpha, 0)
        self.assertLess(cycle.darkness_alpha, 198)
        cycle.advance(3600)
        self.assertEqual(cycle.phase, "night")
        self.assertEqual(cycle.darkness_alpha, 224)
        self.assertTrue(cycle.advance(36000))
        self.assertEqual(cycle.phase, "day")

    def test_night_lantern_reveals_nearby_world_and_respects_camera(self):
        pygame.init()
        cycle = DayNightCycle(start_hour=22)
        camera = Camera()
        camera.offset.update(300, 820)
        player = pygame.Rect(850, 1020, 22, 12)
        bonfire_position = (player.centerx + 250, player.centery + 90)
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        screen.fill((190, 185, 170))

        cycle.draw_lighting(
            screen,
            camera,
            player,
            "right",
            ambient_lights=((1100, 820),),
            creature_lights=((player.centerx + 320, player.centery),),
            bonfire_lights=(bonfire_position,),
        )

        player_center = camera.apply(player).center
        nearby_pixel = screen.get_at(player_center)
        distant_pixel = screen.get_at((30, 30))
        self.assertGreater(sum(nearby_pixel[:3]), sum(distant_pixel[:3]))
        self.assertGreater(cycle._lighting_surface.get_at(player_center).a, 0)
        self.assertLess(
            cycle._lighting_surface.get_at(player_center).a,
            cycle._lighting_surface.get_at((30, 30)).a,
        )
        creature_center = (
            round((player.centerx + 320 - camera.offset.x) * camera.zoom),
            round((player.centery - camera.offset.y) * camera.zoom),
        )
        self.assertLess(
            cycle._lighting_surface.get_at(creature_center).a,
            cycle._lighting_surface.get_at((30, 30)).a,
        )
        bonfire_center = (
            round((bonfire_position[0] - camera.offset.x) * camera.zoom),
            round((bonfire_position[1] - camera.offset.y) * camera.zoom),
        )
        self.assertLess(
            cycle._lighting_surface.get_at(bonfire_center).a,
            cycle._lighting_surface.get_at((30, 30)).a,
        )

        camera.offset.update(0, 0)
        screen.fill((190, 185, 170))
        cycle.draw_lighting(screen, camera, player, "right")
        ocean_tint = cycle._lighting_surface.get_at((20, 20))[:3]
        beach_tint = cycle._lighting_surface.get_at((20, 650))[:3]
        self.assertNotEqual(ocean_tint, beach_tint)

        camera.offset.y = 1600
        screen.fill((190, 185, 170))
        cycle.draw_lighting(screen, camera, player, "up")
        river_tint = cycle._lighting_surface.get_at((20, 100))[:3]
        grass_tint = cycle._lighting_surface.get_at((20, 450))[:3]
        self.assertNotEqual(river_tint, grass_tint)

        cycle.total_game_seconds = 16 * 3600
        screen.fill((190, 185, 170))
        cycle.draw_lighting(screen, camera, player, "up")
        daylight_pixel = screen.get_at((30, 30))
        self.assertNotEqual(daylight_pixel, (190, 185, 170, 255))
        self.assertGreater(daylight_pixel.r, daylight_pixel.b)


class NightMonsterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_monster_stays_dormant_by_day_then_watches_and_catches(self):
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        monster = NightMonster(bounds, (), seed=8)
        player = pygame.Rect(1270, 940, 22, 12)

        self.assertFalse(monster.update(1.0, False, player))
        self.assertFalse(monster.visible)

        for _ in range(48):
            monster.update(0.25, True, player)
            if monster.visible:
                break
        self.assertTrue(monster.visible)
        self.assertEqual(monster.state, "roaming")

        player.center = monster.rect.center
        self.assertFalse(monster.update(0.1, True, player))
        self.assertEqual(monster.state, "watching")
        self.assertFalse(monster.update(0.1, True, player))
        self.assertEqual(monster.state, "warning")
        self.assertTrue(monster.alert)
        self.assertFalse(monster.update(0.1, True, player))
        self.assertEqual(monster.state, "warning")
        for _ in range(20):
            monster.update(0.1, True, player)
            if monster.state == "chasing":
                break
        self.assertEqual(monster.state, "chasing")
        self.assertFalse(monster.update(0.1, True, player))
        self.assertTrue(monster.attack_active)
        self.assertFalse(monster.update(0.1, True, player))
        self.assertTrue(monster.update(0.1, True, player))

        self.assertFalse(monster.update(0.1, False, player))
        self.assertFalse(monster.visible)

    def test_shadow_attack_and_eating_animations_are_distinct(self):
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        monster = NightMonster(bounds, (), seed=8)
        monster.state = "chasing"
        monster._night_active = True
        monster.position.update(1000, 1000)
        monster._sync_rects()
        player = pygame.Rect(0, 0, 22, 12)
        player.center = monster.rect.center

        self.assertFalse(monster.update(0.016, True, player))
        self.assertTrue(monster.attack_active)
        camera = Camera()
        camera.offset.update(monster.rect.centerx - 400, monster.rect.centery - 250)
        normal = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        striking = pygame.Surface(normal.get_size(), pygame.SRCALPHA)
        monster.attack_timer = 0
        monster.draw(normal, camera)
        monster.attack_timer = monster.ATTACK_SECONDS / 2
        monster.draw(striking, camera)
        self.assertNotEqual(
            pygame.image.tobytes(normal, "RGBA"),
            pygame.image.tobytes(striking, "RGBA"),
        )

        monster.start_eating()
        monster.advance_eating_animation(0.18)
        eating = pygame.Surface(normal.get_size(), pygame.SRCALPHA)
        monster.draw(eating, camera)
        self.assertTrue(monster.visible)
        self.assertEqual(monster.state, "eating")
        self.assertNotEqual(
            pygame.image.tobytes(striking, "RGBA"),
            pygame.image.tobytes(eating, "RGBA"),
        )

    def test_monster_cannot_move_through_solid_obstacle(self):
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        area = pygame.Rect(80, settings.GRASS_FIELD_START_Y + 40, 1000, 500)
        sprite_x = area.left + 100
        sprite_y = area.top + 100
        collision_left = sprite_x + NightMonster.COLLISION_OFFSET[0]
        collision_top = sprite_y + NightMonster.COLLISION_OFFSET[1]
        wall = pygame.Rect(collision_left + 36, collision_top - 20, 28, 80)
        monster = NightMonster(bounds, (wall,), seed=4)
        monster.home_area = area
        monster.position.update(sprite_x, sprite_y)
        monster._sync_rects()

        monster._move_toward(
            (monster.rect.centerx + 120, monster.rect.centery),
            120,
            1.0,
        )

        self.assertFalse(monster.collision_rect.colliderect(wall))
        self.assertLessEqual(monster.collision_rect.right, wall.left)
        self.assertTrue(area.contains(monster.collision_rect))


class SandSnakeTests(unittest.TestCase):
    def setUp(self):
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        self.snake = SandSnake(bounds, (), seed=103)
        self.player = pygame.Rect(1269, 990, 22, 12)

    def test_sand_snake_stays_dormant_by_day_and_inside_beach(self):
        self.assertFalse(self.snake.update(1.0, False, self.player))
        self.assertEqual(self.snake.state, "dormant")
        self.assertFalse(self.snake.visible)

        self.snake.update(0.1, True, self.player)
        self.snake.cooldown = 0
        self.snake.trail_points.clear()
        self.snake.update(0.01, True, self.player)
        self.assertEqual(self.snake.state, "buried")
        self.assertTrue(self.snake.territory.contains(self.snake.collision_rect))

        self.snake.head_position.update(self.territory_position(25, 30))
        self.snake._sync_rects()
        self.snake._move_toward(
            (self.snake.territory.right + 200, self.snake.head_position.y),
            180,
            1.0,
        )
        self.assertTrue(self.snake.territory.contains(self.snake.collision_rect))

    def territory_position(self, from_right, y_offset):
        return (
            self.snake.territory.right - from_right,
            self.snake.territory.top + y_offset,
        )

    def test_sand_snake_warns_emerges_chases_and_catches(self):
        self.snake.update(0.1, True, self.player)
        self.snake.cooldown = 0
        self.snake.trail_points.clear()
        self.snake.update(0.01, True, self.player)

        self.snake.head_position.update(
            self.player.centerx + 250,
            self.player.centery,
        )
        self.snake.facing_left = True
        self.snake._sync_rects()
        self.assertFalse(self.snake.update(0.016, True, self.player))
        self.assertEqual(self.snake.state, "warning")
        self.assertTrue(self.snake.alert)

        self.assertFalse(
            self.snake.update(self.snake.WARNING_SECONDS + 0.05, True, self.player)
        )
        self.assertEqual(self.snake.state, "emerging")
        self.assertTrue(self.snake.visible)
        self.snake.update(self.snake.EMERGE_SECONDS + 0.05, True, self.player)
        self.assertEqual(self.snake.state, "stalking")

        self.assertFalse(self.snake.update(0.05, True, self.player))
        self.assertEqual(self.snake.state, "warning")
        for _ in range(25):
            self.snake.update(0.1, True, self.player)
            if self.snake.state == "chasing":
                break
        self.assertEqual(self.snake.state, "chasing")
        self.player.center = self.snake.collision_rect.center
        self.assertFalse(self.snake.update(0.016, True, self.player))
        self.assertTrue(self.snake.attack_active)
        self.assertFalse(self.snake.update(0.1, True, self.player))
        self.assertTrue(self.snake.update(0.2, True, self.player))

    def test_sand_snake_strike_and_eating_animations_are_distinct(self):
        self.snake.state = "chasing"
        self.snake._night_active = True
        self.snake.head_position.update(
            self.player.centerx + 30,
            self.player.centery,
        )
        self.snake._sync_rects()

        self.assertFalse(self.snake.update(0.016, True, self.player))
        self.assertTrue(self.snake.attack_active)
        camera = Camera()
        camera.offset.update(
            self.snake.rect.centerx - 400,
            self.snake.rect.centery - 250,
        )
        normal = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        striking = pygame.Surface(normal.get_size(), pygame.SRCALPHA)
        self.snake.attack_timer = 0
        self.snake.draw(normal, camera)
        self.snake.attack_timer = self.snake.ATTACK_SECONDS / 2
        self.snake.draw(striking, camera)
        self.assertNotEqual(
            pygame.image.tobytes(normal, "RGBA"),
            pygame.image.tobytes(striking, "RGBA"),
        )

        self.snake.start_eating()
        self.snake.advance_eating_animation(0.18)
        eating = pygame.Surface(normal.get_size(), pygame.SRCALPHA)
        self.snake.draw(eating, camera)
        self.assertTrue(self.snake.visible)
        self.assertEqual(self.snake.state, "eating")
        self.assertNotEqual(
            pygame.image.tobytes(striking, "RGBA"),
            pygame.image.tobytes(eating, "RGBA"),
        )

    def test_player_hit_reaction_is_visible_and_timed(self):
        player = Player()
        render_rect = pygame.Rect(400, 300, player.rect.width, player.rect.height)
        normal = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        hit = pygame.Surface(normal.get_size(), pygame.SRCALPHA)
        player.draw(normal, render_rect=render_rect)

        player.react_to_hit((player.rect.centerx - 1, player.rect.centery))
        player.draw(hit, render_rect=render_rect)
        self.assertNotEqual(
            pygame.image.tobytes(normal, "RGBA"),
            pygame.image.tobytes(hit, "RGBA"),
        )
        self.assertGreater(player.hit_timer, 0)
        player.update_hit_reaction(player.HIT_REACTION_SECONDS)
        self.assertEqual(player.hit_timer, 0)

    def test_sand_snake_cannot_enter_river_or_grass(self):
        self.snake.update(0.1, True, self.player)
        self.snake.cooldown = 0
        self.snake.trail_points.clear()
        self.snake.update(0.01, True, self.player)
        self.snake.head_position.update(
            self.snake.territory.centerx,
            self.snake.territory.bottom - 20,
        )
        self.snake._sync_rects()

        self.snake._move_toward(
            (self.snake.territory.centerx, settings.GRASS_FIELD_START_Y + 400),
            250,
            2.0,
        )

        self.assertTrue(self.snake.territory.contains(self.snake.collision_rect))
        self.assertLess(
            self.snake.collision_rect.centery,
            settings.BEACH_ZONE_BOTTOM,
        )

    def test_sand_snake_avoids_solid_obstacles(self):
        area = self.snake.territory
        self.snake.head_position.update(area.left + 180, area.top + 180)
        self.snake._sync_rects()
        wall = pygame.Rect(
            self.snake.collision_rect.right + 36,
            self.snake.collision_rect.top - 20,
            28,
            70,
        )
        self.snake.solid_rects = (wall,)

        self.snake._move_toward(
            (self.snake.head_position.x + 150, self.snake.head_position.y),
            180,
            1.0,
        )

        self.assertFalse(self.snake.collision_rect.colliderect(wall))
        self.assertTrue(area.contains(self.snake.collision_rect))

    def test_sand_snake_routes_around_obstacle_when_direct_path_is_blocked(self):
        area = self.snake.territory
        self.snake.head_position.update(area.left + 180, area.top + 180)
        self.snake._sync_rects()
        start = pygame.Vector2(self.snake.collision_rect.center)
        wall = pygame.Rect(
            self.snake.collision_rect.right + 24,
            self.snake.collision_rect.top - 20,
            32,
            90,
        )
        self.snake.solid_rects = (wall,)
        target = pygame.Vector2(start.x + 220, start.y)

        for _ in range(180):
            self.snake._move_toward(target, 180, 1 / 30)
            self.assertFalse(self.snake.collision_rect.colliderect(wall))
            if self.snake.collision_rect.left > wall.right:
                break

        self.assertGreater(self.snake.collision_rect.left, wall.right)
        self.assertLess(
            pygame.Vector2(self.snake.collision_rect.center).distance_to(target),
            start.distance_to(target),
        )
        self.assertTrue(area.contains(self.snake.collision_rect))

    def test_monster_sprites_and_sand_trail_render_at_zoom(self):
        pygame.init()
        bounds = pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        screen.fill((10, 12, 16))
        camera = Camera()
        camera.offset.update(1000, 760)

        snake = self.snake
        snake.head_position.update(1260, 1000)
        snake._sync_rects()
        snake.trail_points = [
            pygame.Vector2(1150, 1000),
            pygame.Vector2(1190, 1000),
            pygame.Vector2(1230, 1000),
        ]
        snake.state = "emerging"
        snake.state_timer = snake.EMERGE_SECONDS / 2
        snake.elapsed = 1.0
        snake.draw_trail(screen, camera)
        snake.draw(screen, camera)

        shadow = NightMonster(bounds, ())
        shadow.home_area = shadow.dark_areas[0]
        shadow.position.update(1300, 1000)
        shadow._sync_rects()
        shadow.state = "warning"
        shadow.elapsed = 1.0
        shadow.draw(screen, camera)

        lit_pixels = sum(
            1
            for x in range(220, 520)
            for y in range(220, 380)
            if screen.get_at((x, y))[:3] != (10, 12, 16)
        )
        self.assertGreater(lit_pixels, 100)


class NightPersistenceTests(unittest.TestCase):
    def test_settings_menu_renders_all_audio_controls_in_window(self):
        pygame.font.init()
        screen = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        draw_settings_menu(
            screen,
            pygame.font.Font(None, 28),
            pygame.font.Font(None, 23),
            pygame.font.Font(None, 42),
            0,
            True,
            ambient_volume=0.5,
            monster_volume=0.5,
        )

        self.assertEqual(len(SETTINGS_OPTIONS), 9)
        self.assertEqual(len(settings_slider_rects()), 4)
        self.assertLessEqual(
            settings_button_rects()[-1].bottom,
            settings.WINDOW_HEIGHT,
        )

    def test_audio_manager_uses_separate_night_buses(self):
        with tempfile.TemporaryDirectory() as folder:
            preferences = GamePreferences(os.path.join(folder, "settings.json"))
            preferences.master_volume = 0.5
            preferences.sfx_volume = 0.6
            preferences.ambient_volume = 0.4
            preferences.monster_volume = 0.8
            audio = AudioManager(
                preferences,
                audio_folder=os.path.join(folder, "missing-audio"),
            )
            self.addCleanup(pygame.mixer.quit)
            if not audio.available:
                self.skipTest("Pygame's audio mixer is unavailable.")

            audio.environment_cue_timer = 0
            audio.update(
                0.016,
                False,
                None,
                settings.DETECTOR_RANGE,
                nighttime=True,
                environment_zone=None,
            )
            self.assertFalse(audio.environment_channel.get_busy())
            audio.environment_cue_timer = 0
            audio.update(
                0.016,
                False,
                None,
                settings.DETECTOR_RANGE,
                nighttime=True,
                environment_zone="ruins",
            )
            self.assertTrue(audio.environment_channel.get_busy())

            self.assertAlmostEqual(
                audio.ambient_channel.get_volume(),
                0.2,
                delta=0.01,
            )
            self.assertAlmostEqual(
                audio.monster_channel.get_volume(),
                0.4,
                delta=0.01,
            )
            audio.update(
                0.016,
                False,
                None,
                settings.DETECTOR_RANGE,
                nighttime=True,
                monster_alert=True,
                monster_moving=True,
                player_moving=True,
                monster_position=(720, 340),
                player_position=(400, 340),
                snake_warning=True,
                snake_moving=True,
                snake_position=(580, 400),
            )
            self.assertTrue(audio.ambient_playing)
            self.assertTrue(audio.monster_channel.get_busy())
            self.assertTrue(audio.player_channel.get_busy())
            self.assertTrue(audio.snake_channel.get_busy())
            self.assertIn("sand_movement", audio.sounds)
            self.assertIn("sand_emergence", audio.sounds)
            self.assertIn("shore_rustle", audio.sounds)
            self.assertIn("ruins_creak", audio.sounds)

            audio.play_snake_emergence((400, 340), (580, 400))
            self.assertTrue(audio.snake_channel.get_busy())

            preferences.muted = True
            audio.apply_preferences(preferences)
            self.assertEqual(audio.ambient_channel.get_volume(), 0)
            audio.update(
                0.016,
                False,
                None,
                settings.DETECTOR_RANGE,
                nighttime=False,
            )
            self.assertFalse(audio.ambient_playing)

    def test_audio_settings_load_older_saves_and_persist_new_buses(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "settings.json")
            with open(path, "w", encoding="utf-8") as save_file:
                json.dump(
                    {
                        "version": 1,
                        "zoom": 9.0,
                        "master_volume": 0.7,
                        "sfx_volume": 0.6,
                        "muted": False,
                    },
                    save_file,
                )

            preferences = GamePreferences(path)
            self.assertEqual(
                preferences.ambient_volume,
                settings.DEFAULT_AMBIENT_VOLUME,
            )
            self.assertEqual(
                preferences.monster_volume,
                settings.DEFAULT_MONSTER_VOLUME,
            )
            preferences.ambient_volume = 0.25
            preferences.monster_volume = 0.9
            preferences.save()

            reloaded = GamePreferences(path)
            self.assertEqual(reloaded.ambient_volume, 0.25)
            self.assertEqual(reloaded.monster_volume, 0.9)
            self.assertFalse(hasattr(reloaded, "zoom"))
            with open(path, encoding="utf-8") as save_file:
                self.assertNotIn("zoom", json.load(save_file))

    def test_caught_session_leaves_saved_upgrades_unchanged(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "upgrades.json")
            progression = UpgradeManager(save_path)
            progression.levels["detector"] = 2
            progression.add_coins(40)

            session = GameSession()
            session.record_survived_days(2)
            session.finish_by_monster()
            self.assertEqual(session.end_reason, "caught")
            self.assertEqual(session.days_survived, 2)

            reloaded = UpgradeManager(save_path)
            self.assertEqual(reloaded.coins, 40)
            self.assertEqual(reloaded.levels["detector"], 2)

    def test_dawn_bonus_is_counted_and_persisted(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = os.path.join(folder, "upgrades.json")
            progression = UpgradeManager(save_path)
            session = GameSession()

            progression.add_coins(settings.NIGHT_SURVIVAL_BONUS)
            session.record_survival_bonus(settings.NIGHT_SURVIVAL_BONUS)

            self.assertEqual(
                session.coins_earned,
                settings.NIGHT_SURVIVAL_BONUS,
            )
            self.assertEqual(
                session.survival_bonus,
                settings.NIGHT_SURVIVAL_BONUS,
            )
            self.assertEqual(
                UpgradeManager(save_path).coins,
                settings.NIGHT_SURVIVAL_BONUS,
            )


if __name__ == "__main__":
    unittest.main()
