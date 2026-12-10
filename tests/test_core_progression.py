"""Persistence and adjustment tests for core survival stats."""

import json
import tempfile
import unittest
from pathlib import Path

from game.core_progression import CoreProgression, MAX_ENERGY, MAX_HEALTH


class CoreProgressionTests(unittest.TestCase):
    def make_progression(self, folder):
        return CoreProgression(Path(folder) / "core.json")

    def test_health_and_energy_adjustments_are_bounded_and_persist(self):
        with tempfile.TemporaryDirectory() as folder:
            progression = self.make_progression(folder)
            self.assertEqual(progression.health, MAX_HEALTH)
            self.assertEqual(progression.energy, MAX_ENERGY)

            progression.damage_health(35)
            progression.consume_energy(25)
            progression.heal(500)
            progression.restore_energy(500)
            self.assertEqual(progression.health, MAX_HEALTH)
            self.assertEqual(progression.energy, MAX_ENERGY)

            progression.damage_health(35)
            progression.consume_energy(25)
            progression.save()
            restored = self.make_progression(folder)
            self.assertEqual(restored.health, 65)
            self.assertEqual(restored.energy, 75)

    def test_sleep_and_new_game_reset_restore_both_stats(self):
        with tempfile.TemporaryDirectory() as folder:
            progression = self.make_progression(folder)
            progression.damage_health(60)
            progression.consume_energy(80)
            progression.recover_after_sleep()
            self.assertEqual(progression.health, MAX_HEALTH)
            self.assertEqual(progression.energy, MAX_ENERGY)

            progression.damage_health(12)
            progression.consume_energy(15)
            progression.reset()
            restored = self.make_progression(folder)
            self.assertEqual(restored.health, MAX_HEALTH)
            self.assertEqual(restored.energy, MAX_ENERGY)

    def test_invalid_adjustments_and_corrupt_saved_stats_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            progression = self.make_progression(folder)
            for value in (-1, float("nan"), float("inf"), True):
                with self.subTest(value=value):
                    with self.assertRaises(ValueError):
                        progression.heal(value)

            progression.save_path.write_text(
                json.dumps({"version": 1, "health": 101, "energy": 100}),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                self.make_progression(folder)
