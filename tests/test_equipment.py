"""Persistence and economy tests for equipment condition."""

import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.hud import draw_shop, shop_buy_button_rect, shop_repair_button_rect
from game.upgrades import SHOVEL_USES_BY_LEVEL, UpgradeManager


class ShovelDurabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def make_manager(self, folder):
        return UpgradeManager(Path(folder) / "upgrades.json")

    def test_uses_are_spent_once_and_persist_until_broken(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            self.assertEqual(manager.shovel_durability, 25)
            for expected in range(24, -1, -1):
                self.assertTrue(manager.use_shovel())
                self.assertEqual(manager.shovel_durability, expected)

            self.assertFalse(manager.use_shovel())
            reloaded = self.make_manager(folder)
            self.assertEqual(reloaded.shovel_durability, 0)

    def test_repair_requires_coins_and_restores_full_durability(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            for _ in range(25):
                manager.use_shovel()

            cost = manager.shovel_repair_cost
            self.assertEqual(cost, 13)
            manager.add_coins(cost - 1)
            self.assertFalse(manager.repair_shovel())
            self.assertEqual(manager.shovel_durability, 0)

            manager.add_coins(1)
            self.assertTrue(manager.repair_shovel())
            self.assertEqual(manager.coins, 0)
            self.assertEqual(manager.shovel_durability, 25)
            self.assertFalse(manager.repair_shovel())

    def test_shovel_upgrade_increases_uses_and_scales_repair_cost(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            manager.add_coins(60)
            self.assertTrue(manager.purchase("shovel"))
            self.assertEqual(manager.shovel_durability, 35)
            self.assertEqual(
                manager.max_shovel_durability,
                SHOVEL_USES_BY_LEVEL[2],
            )
            manager.use_shovel()
            self.assertEqual(manager.shovel_repair_cost, 1)

    def test_legacy_save_uses_full_durability_at_saved_upgrade_tier(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = Path(folder) / "upgrades.json"
            manager = UpgradeManager(save_path)
            manager.add_coins(60)
            manager.purchase("shovel")
            save_data = json.loads(save_path.read_text(encoding="utf-8"))
            save_data.pop("shovel_durability")
            save_path.write_text(json.dumps(save_data), encoding="utf-8")

            loaded = UpgradeManager(save_path)

            self.assertEqual(loaded.shovel_durability, 35)

    def test_shop_draws_repair_action_separate_from_purchase(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            screen = pygame.Surface(
                (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
            )
            draw_shop(
                screen,
                pygame.font.Font(None, 28),
                pygame.font.Font(None, 23),
                pygame.font.Font(None, 42),
                manager,
                manager.carried_treasures,
                1,
                "",
            )

            self.assertFalse(
                shop_buy_button_rect().colliderect(shop_repair_button_rect())
            )


if __name__ == "__main__":
    unittest.main()
