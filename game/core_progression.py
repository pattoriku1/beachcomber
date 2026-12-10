"""Persistent health and energy foundations for player survival."""

import json
import math
from pathlib import Path


MAX_HEALTH = 100.0
MAX_ENERGY = 100.0


class CoreProgression:
    """Store player health and energy and provide validated adjustments."""

    def __init__(self, save_path=None):
        project_folder = Path(__file__).resolve().parent.parent
        self.save_path = (
            Path(save_path)
            if save_path is not None
            else project_folder / "data" / "core_progression.json"
        )
        self.health = MAX_HEALTH
        self.energy = MAX_ENERGY
        self._load()

    @staticmethod
    def _amount(value):
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError("Survival adjustments must be finite and non-negative.")
        return float(value)

    def damage_health(self, amount):
        self.health = max(0.0, self.health - self._amount(amount))
        return self.health

    def heal(self, amount):
        self.health = min(MAX_HEALTH, self.health + self._amount(amount))
        return self.health

    def consume_energy(self, amount):
        amount = self._amount(amount)
        spent = min(self.energy, amount)
        self.energy -= spent
        return spent

    def restore_energy(self, amount):
        self.energy = min(MAX_ENERGY, self.energy + self._amount(amount))
        return self.energy

    def recover_after_sleep(self):
        self.health = MAX_HEALTH
        self.energy = MAX_ENERGY
        self.save()

    def reset(self):
        self.health = MAX_HEALTH
        self.energy = MAX_ENERGY
        self.save()

    def save(self):
        data = {
            "version": 1,
            "health": self.health,
            "energy": self.energy,
        }
        temporary_path = self.save_path.with_suffix(
            self.save_path.suffix + ".tmp"
        )
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temporary_path.replace(self.save_path)

    def _load(self):
        if not self.save_path.exists():
            return
        data = json.loads(self.save_path.read_text(encoding="utf-8"))
        if (
            not isinstance(data, dict)
            or type(data.get("version")) is not int
            or data["version"] != 1
        ):
            raise ValueError("The survival save file has an invalid format.")
        for key, maximum in (("health", MAX_HEALTH), ("energy", MAX_ENERGY)):
            value = data.get(key, maximum)
            if (
                type(value) not in (int, float)
                or not math.isfinite(value)
                or not 0 <= value <= maximum
            ):
                raise ValueError(f"The saved {key} value is invalid.")
            setattr(self, key, float(value))
