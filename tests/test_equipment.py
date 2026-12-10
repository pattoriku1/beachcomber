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
from game.animation import AnimationController
from game.hud import draw_shop, shop_buy_button_rect, shop_repair_button_rect
from game.treasure import TREASURE_CATALOG, Treasure, TreasureField
from game.upgrades import SHOVEL_USES_BY_LEVEL, UpgradeManager
from game.world import BeachWorld


class ShovelDurabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def make_manager(self, folder):
        return UpgradeManager(Path(folder) / "upgrades.json")

    def test_supply_purchases_persist_flashlight_batteries_and_dry_bag(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            manager.add_coins(1000)
            self.assertTrue(manager.purchase_flashlight())
            self.assertEqual(manager.flashlight_charge, 360)
            self.assertTrue(manager.drain_flashlight(45))
            manager.save()
            self.assertTrue(manager.purchase_battery_pack())
            self.assertEqual(manager.flashlight_charge, 615)
            base_capacity = manager.carry_capacity
            self.assertTrue(manager.purchase_dry_bag())
            self.assertEqual(manager.carry_capacity, base_capacity + 2)

            restored = self.make_manager(folder)
            self.assertTrue(restored.owns_equipment("flashlight"))
            self.assertEqual(restored.flashlight_charge, 615)
            self.assertTrue(restored.dry_bag_owned)
            self.assertEqual(restored.carry_capacity, base_capacity + 2)

    def test_flashlight_charge_stops_at_zero_and_battery_has_a_cap(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            manager.add_coins(5000)
            manager.purchase_flashlight()
            for _ in range(10):
                manager.purchase_battery_pack()
            self.assertEqual(manager.flashlight_charge, 1800)
            self.assertFalse(manager.drain_flashlight(1801))
            self.assertEqual(manager.flashlight_charge, 0)
            self.assertTrue(manager.purchase_battery_pack())
            self.assertEqual(manager.flashlight_charge, 300)

    def test_field_repair_kit_repairs_selected_equipment(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            manager.add_coins(500)
            manager.use_detector()
            manager.use_shovel()
            self.assertTrue(manager.purchase_field_repair_kit("detector"))
            self.assertEqual(manager.detector_durability, 25)
            self.assertEqual(manager.shovel_durability, 24)
            self.assertTrue(manager.purchase_field_repair_kit("shovel"))
            self.assertEqual(manager.shovel_durability, 25)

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
            manager.add_coins(250)
            self.assertTrue(manager.purchase("shovel"))
            self.assertEqual(manager.shovel_durability, 35)
            self.assertEqual(
                manager.max_shovel_durability,
                SHOVEL_USES_BY_LEVEL[2],
            )
            manager.use_shovel()
            self.assertEqual(manager.shovel_repair_cost, 1)

    def test_five_shovel_tiers_match_the_equipment_progression(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            expected = (
                (1, 6.0, 0, 25),
                (2, 5.0, 250, 35),
                (3, 4.0, 550, 45),
                (4, 3.0, 1000, 60),
                (5, 2.0, 1800, 75),
            )

            for level, dig_time, price, uses in expected:
                upgrade = manager.current_upgrade("shovel")
                self.assertEqual(
                    (upgrade.level, upgrade.value, upgrade.price,
                     manager.max_shovel_durability),
                    (level, dig_time, price, uses),
                )
                next_upgrade = manager.next_upgrade("shovel")
                if next_upgrade is not None:
                    manager.add_coins(next_upgrade.price)
                    self.assertTrue(manager.purchase("shovel"))

            self.assertIsNone(manager.next_upgrade("shovel"))
            reloaded = self.make_manager(folder)
            self.assertEqual(reloaded.levels["shovel"], 5)
            self.assertEqual(reloaded.shovel_durability, 75)

    def test_legacy_save_uses_full_durability_at_saved_upgrade_tier(self):
        with tempfile.TemporaryDirectory() as folder:
            save_path = Path(folder) / "upgrades.json"
            manager = UpgradeManager(save_path)
            manager.add_coins(250)
            manager.purchase("shovel")
            save_data = json.loads(save_path.read_text(encoding="utf-8"))
            save_data.pop("shovel_durability")
            save_data.pop("materials")
            save_path.write_text(json.dumps(save_data), encoding="utf-8")

            loaded = UpgradeManager(save_path)

            self.assertEqual(loaded.shovel_durability, 35)
            self.assertEqual(loaded.materials, {"planks": 0, "metal_scraps": 0})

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
            draw_shop(
                screen,
                pygame.font.Font(None, 28),
                pygame.font.Font(None, 23),
                pygame.font.Font(None, 42),
                manager,
                manager.carried_treasures,
                1,
                "",
                shop_type="supply",
            )

    def test_detector_scans_persist_and_stop_at_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            for expected in range(24, -1, -1):
                self.assertTrue(manager.use_detector())
                self.assertEqual(manager.detector_durability, expected)

            self.assertFalse(manager.use_detector())
            reloaded = self.make_manager(folder)
            self.assertEqual(reloaded.detector_durability, 0)

    def test_detector_repair_prices_missing_uses_and_restores_condition(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            for _ in range(25):
                manager.use_detector()

            self.assertEqual(manager.detector_repair_cost, 13)
            manager.add_coins(12)
            self.assertFalse(manager.repair_detector())
            manager.add_coins(1)
            self.assertTrue(manager.repair_detector())
            self.assertEqual(manager.coins, 0)
            self.assertEqual(manager.detector_durability, 25)
            self.assertFalse(manager.repair_detector())

    def test_legacy_upgrade_save_defaults_detector_to_full_condition(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "upgrades.json"
            manager = self.make_manager(folder)
            manager.use_detector()
            data = json.loads(path.read_text(encoding="utf-8"))
            data.pop("detector_durability")
            path.write_text(json.dumps(data), encoding="utf-8")

            self.assertEqual(UpgradeManager(path).detector_durability, 25)

    def test_tidefinder_has_five_range_and_price_tiers(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            expected = (
                (1, 5, 0, 260),
                (2, 7, 350, 364),
                (3, 9, 800, 468),
                (4, 12, 1500, 624),
                (5, 15, 2600, 780),
            )

            for level, detection_range, price, detection_pixels in expected:
                current = manager.current_upgrade("detector")
                self.assertEqual(
                    (current.level, current.value, current.price),
                    (level, detection_range, price),
                )
                self.assertEqual(manager.detector_range, detection_pixels)
                next_level = manager.next_upgrade("detector")
                if next_level is not None:
                    manager.add_coins(next_level.price)
                    self.assertTrue(manager.purchase("detector"))

            self.assertIsNone(manager.next_upgrade("detector"))
            reloaded = self.make_manager(folder)
            self.assertEqual(reloaded.levels["detector"], 5)

    def test_tideglass_lens_requires_mk_five_and_persists(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            manager.add_coins(10000)
            self.assertFalse(manager.purchase_tideglass_lens())

            while manager.next_upgrade("detector") is not None:
                next_level = manager.next_upgrade("detector")
                manager.coins += next_level.price
                manager.purchase("detector")

            self.assertTrue(manager.purchase_tideglass_lens())
            self.assertTrue(manager.detector_lens)
            self.assertFalse(manager.purchase_tideglass_lens())
            self.assertTrue(self.make_manager(folder).detector_lens)

    def test_material_purchases_persist_and_crafting_restores_broken_shovel(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = self.make_manager(folder)
            manager.add_coins(130)
            self.assertTrue(manager.purchase_material("planks", 40))
            self.assertTrue(manager.purchase_material("metal_scraps", 30))
            self.assertTrue(manager.purchase_material("metal_scraps", 30))
            self.assertFalse(manager.craft_shovel())
            self.assertTrue(manager.purchase_material("metal_scraps", 30))
            manager.shovel_durability = 0
            manager.save()

            reloaded = self.make_manager(folder)
            self.assertEqual(reloaded.materials, {"planks": 1, "metal_scraps": 3})
            self.assertTrue(reloaded.craft_shovel())
            self.assertEqual(reloaded.materials, {"planks": 0, "metal_scraps": 0})
            self.assertEqual(reloaded.shovel_durability, 25)
            self.assertEqual(reloaded.coins, 0)


class ShovelDiggingFeedbackTests(unittest.TestCase):
    def test_world_regions_produce_four_digging_ground_types(self):
        ground_at = lambda point: TreasureField._ground_type_at(
            pygame.Vector2(point)
        )
        self.assertEqual(ground_at((settings.MARKETPLACE_CENTER_X, 700)), "wet")
        self.assertEqual(ground_at((settings.MARKETPLACE_CENTER_X, 1100)), "compacted")
        self.assertEqual(ground_at((100, 1100)), "soft")
        self.assertEqual(ground_at((100, settings.RIVER_BASE_Y + 200)), "rocky")

    def test_ground_type_changes_dig_effort_and_player_faces_target(self):
        treasure = Treasure(
            pygame.Vector2(0, 0),
            TREASURE_CATALOG[0],
            "Working",
            5,
            "rocky",
        )
        self.assertEqual(treasure.dig_time_multiplier, 1.5)

        animation = AnimationController()
        animation.update(
            0.1,
            pygame.Vector2(),
            "digging",
            pygame.Vector2(0, -40),
        )
        self.assertEqual(animation.pose.direction, "up")
        self.assertEqual(animation.pose.state, "digging")


if __name__ == "__main__":
    unittest.main()
