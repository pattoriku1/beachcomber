"""Tests for marketplace hours, shopkeeper behavior, and nighttime safety."""

import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.camera import Camera
from game.night_monster import NightMonster
from game.npcs import ShopkeeperManager, marketplace_services_available
from game.player import Player
from game.sand_snake import SandSnake
from game.treasure import CarriedTreasure, TREASURE_CATALOG
from game.upgrades import UpgradeManager
from game.world import BeachWorld


class MarketplaceScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def setUp(self):
        player = Player()
        self.world = BeachWorld(player.rect)
        self.shopkeepers = ShopkeeperManager(self.world.market_locations)

    def test_services_are_open_by_day_and_close_at_night(self):
        self.assertTrue(marketplace_services_available("day"))
        self.assertTrue(marketplace_services_available("evening"))
        self.assertFalse(marketplace_services_available("night"))
        with self.assertRaises(ValueError):
            marketplace_services_available("midnight")

    def test_shopkeepers_close_and_reopen_with_transition_dialogue(self):
        self.shopkeepers.update(0, "day")
        self.assertEqual(len(self.shopkeepers.visible_actors), 3)

        self.shopkeepers.update(0.1, "evening")
        self.assertIn("closing soon", self.shopkeepers.transition_dialogue)
        self.assertEqual(len(self.shopkeepers.visible_actors), 3)

        self.shopkeepers.update(0.1, "night")
        self.assertEqual(self.shopkeepers.visible_actors, ())

        self.shopkeepers.update(0.1, "day")
        self.assertIn("open", self.shopkeepers.transition_dialogue)
        self.assertEqual(len(self.shopkeepers.visible_actors), 3)

    def test_shopkeepers_stand_inside_their_own_stalls(self):
        for shopkeeper in self.shopkeepers.actors:
            self.assertTrue(
                shopkeeper.location.rect.contains(shopkeeper.rect),
                shopkeeper.name,
            )
            self.assertEqual(
                shopkeeper.rect.centerx,
                shopkeeper.location.rect.centerx,
            )

    def test_player_and_shopkeepers_remain_visible_at_market_counter(self):
        pygame.init()
        location = self.world.market_locations[0]
        camera = Camera()
        camera.offset.update(location.rect.left - 40, location.rect.top - 50)
        player = Player()
        player.rect.topleft = (location.rect.left + 20, location.rect.top + 72)
        player.collision_rect.topleft = (
            player.rect.x + settings.PLAYER_COLLISION_OFFSET[0],
            player.rect.y + settings.PLAYER_COLLISION_OFFSET[1],
        )
        self.assertTrue(
            self.world.is_near_market_location(
                player.collision_rect,
                location,
            )
        )

        screen = pygame.Surface((settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT))
        screen.fill((10, 12, 16))
        self.world.draw_objects(
            screen,
            camera,
            0,
            player.rect,
            foreground=False,
            extra_objects=self.shopkeepers.visible_actors,
        )
        expected_player = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        player_screen_rect = camera.apply(player.rect)
        player.draw(screen, render_rect=player_screen_rect)
        player.draw(expected_player, render_rect=player_screen_rect)
        self.world.draw_objects(
            screen,
            camera,
            0,
            player.rect,
            foreground=True,
            extra_objects=self.shopkeepers.visible_actors,
        )

        player_region = expected_player.get_bounding_rect(min_alpha=1)
        player_matches = sum(
            expected_player.get_at((x, y)).a > 0
            and expected_player.get_at((x, y))[:3] == screen.get_at((x, y))[:3]
            for x in range(player_region.left, player_region.right)
            for y in range(player_region.top, player_region.bottom)
        )
        self.assertGreater(player_matches, 100)

        for shopkeeper in self.shopkeepers.visible_actors:
            expected_shopkeeper = pygame.Surface(
                screen.get_size(),
                pygame.SRCALPHA,
            )
            shopkeeper.draw(expected_shopkeeper, camera)
            actor_region = expected_shopkeeper.get_bounding_rect(min_alpha=1)
            actor_matches = sum(
                expected_shopkeeper.get_at((x, y)).a > 0
                and expected_shopkeeper.get_at((x, y))[:3]
                == screen.get_at((x, y))[:3]
                for x in range(actor_region.left, actor_region.right)
                for y in range(actor_region.top, actor_region.bottom)
            )
            self.assertGreater(actor_matches, 100, shopkeeper.name)

    def test_stall_signs_reflect_day_sunset_and_night(self):
        self.assertEqual(
            self.world.marketplace_sign_text("exchange"),
            "EXCHANGE",
        )
        self.world.set_marketplace_phase("evening")
        self.assertEqual(
            self.world.marketplace_sign_text("exchange"),
            "CLOSING",
        )
        self.world.set_marketplace_phase("night")
        self.assertEqual(
            self.world.marketplace_sign_text("exchange"),
            "CLOSED",
        )
        with self.assertRaises(ValueError):
            self.world.set_marketplace_phase("late-night")

    def test_marketplace_lanterns_cast_warm_light_after_dusk(self):
        location = self.world.market_locations[0]
        camera = Camera()
        camera.offset.update(location.rect.left - 100, location.rect.top - 100)
        screen = pygame.Surface((1280, 720))
        screen.fill((0, 0, 0))
        lantern_position = (
            round(
                (location.rect.right - 21 - camera.offset.x)
                * camera.zoom
            ),
            round(
                (location.rect.y + 15 - camera.offset.y)
                * camera.zoom
            ),
        )

        self.world.set_marketplace_phase("day")
        self.world.draw_marketplace_lanterns(screen, camera)
        self.assertEqual(screen.get_at(lantern_position)[:3], (0, 0, 0))

        self.world.set_marketplace_phase("night")
        self.world.draw_marketplace_lanterns(screen, camera)
        red, green, blue = screen.get_at(lantern_position)[:3]
        self.assertGreater(red, green)
        self.assertGreater(green, blue)

    def test_marketplace_safe_area_blocks_both_monsters(self):
        safe_area = self.world.marketplace_safe_area
        player_rect = pygame.Rect(0, 0, 22, 12)
        player_rect.center = safe_area.center

        snake = SandSnake(self.world.bounds, self.world.solid_rects)
        self.assertFalse(
            snake.update(
                0.1,
                True,
                player_rect,
                safe_areas=(safe_area,),
            )
        )
        self.assertFalse(snake.visible)
        snake.safe_areas = (safe_area,)
        snake_rect = pygame.Rect(0, 0, *snake.COLLISION_SIZE)
        snake_rect.center = (safe_area.left + 12, safe_area.top + 12)
        self.assertFalse(snake._position_is_clear(snake_rect))

        shadow = NightMonster(self.world.bounds, self.world.solid_rects)
        self.assertFalse(
            shadow.update(
                0.1,
                True,
                player_rect,
                safe_areas=(safe_area,),
            )
        )
        self.assertFalse(shadow.alert)
        shadow.safe_areas = (safe_area,)
        shadow.home_area = safe_area.copy()
        shadow_rect = pygame.Rect(0, 0, *shadow.COLLISION_SIZE)
        shadow_rect.center = (safe_area.left + 12, safe_area.top + 12)
        self.assertFalse(shadow._position_is_clear(shadow_rect))

    def test_existing_purchase_and_sale_paths_remain_available_when_open(self):
        with tempfile.TemporaryDirectory() as folder:
            progression = UpgradeManager(os.path.join(folder, "upgrades.json"))
            progression.coins = 100
            progression.carried_treasures.append(
                CarriedTreasure(TREASURE_CATALOG[0], "Working", 12)
            )

            self.assertTrue(marketplace_services_available("day"))
            self.assertTrue(progression.purchase("backpack"))
            sold = progression.sell_one_treasure(1, "Working")

            self.assertIsNotNone(sold)
            self.assertEqual(progression.coins, 62)
            self.assertEqual(progression.carried_treasures, [])

    def test_treasure_exchange_rectangles_support_empty_and_populated_stacks(self):
        from game.hud import exchange_item_rects, exchange_sell_button_rects

        self.assertEqual(exchange_item_rects(0), ())
        self.assertEqual(exchange_sell_button_rects(0), ())
        for count in (1, 2, 5):
            items = exchange_item_rects(count)
            sells = exchange_sell_button_rects(count)
            self.assertEqual(len(items), count)
            self.assertEqual(len(sells), count)
            for item, sell in zip(items, sells):
                self.assertEqual(sell.right, item.right - 12)
                self.assertGreaterEqual(sell.width, 120)

    def test_shop_upgrade_rectangles_are_valid_for_every_upgrade(self):
        from game.hud import shop_upgrade_rects
        from game.upgrades import UPGRADE_CATALOG

        rectangles = shop_upgrade_rects()
        self.assertEqual(len(rectangles), len(UPGRADE_CATALOG))
        for rect in rectangles:
            self.assertGreater(rect.width, 0)
            self.assertGreater(rect.height, 0)


if __name__ == "__main__":
    unittest.main()
