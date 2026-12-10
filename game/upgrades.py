"""Upgrade definitions and saved player progression."""

import json
from math import ceil
from dataclasses import dataclass
from pathlib import Path

from game import settings
from game.treasure import (
    SPECIAL_ARTIFACTS_BY_INDEX,
    TREASURE_CATALOG,
    TREASURE_CONDITIONS,
    CarriedTreasure,
    Treasure,
    TreasureDefinition,
)


@dataclass(frozen=True)
class UpgradeLevel:
    level: int
    value: int | float
    price: int


@dataclass(frozen=True)
class UpgradeDefinition:
    name: str
    effect: str
    unit: str
    levels: tuple[UpgradeLevel, ...]


@dataclass(frozen=True)
class InventoryStack:
    definition: TreasureDefinition
    condition: str
    quantity: int
    unit_price: int


UPGRADE_CATALOG = {
    "detector": UpgradeDefinition(
        "Tidefinder",
        "Detection range",
        "tiles",
        (
            UpgradeLevel(1, 5, 0),
            UpgradeLevel(2, 7, 350),
            UpgradeLevel(3, 9, 800),
            UpgradeLevel(4, 12, 1500),
            UpgradeLevel(5, 15, 2600),
        ),
    ),
    "shovel": UpgradeDefinition(
        "Shovel",
        "Dig time",
        "sec",
        (
            UpgradeLevel(1, 6.0, 0),
            UpgradeLevel(2, 5.0, 250),
            UpgradeLevel(3, 4.0, 550),
            UpgradeLevel(4, 3.0, 1000),
            UpgradeLevel(5, 2.0, 1800),
        ),
    ),
    "backpack": UpgradeDefinition(
        "Backpack",
        "Carry capacity",
        "treasures",
        (
            UpgradeLevel(1, 3, 0),
            UpgradeLevel(2, 5, 50),
            UpgradeLevel(3, 8, 125),
            UpgradeLevel(4, 12, 250),
        ),
    ),
}

SHOVEL_USES_BY_LEVEL = {1: 25, 2: 35, 3: 45, 4: 60, 5: 75}
MATERIAL_PRICES = {"planks": 40, "metal_scraps": 30}
TIDEGLASS_LENS_PRICE = 1200
FLASHLIGHT_PRICE = 180
BATTERY_PACK_PRICE = 60
BATTERY_PACK_SECONDS = 300
MAX_FLASHLIGHT_CHARGE = 1800
FIELD_REPAIR_KIT_PRICE = 120
DRY_BAG_PRICE = 150
SUPPLY_ITEM_KEYS = (
    "planks",
    "metal_scraps",
    "flashlight",
    "battery_pack",
    "repair_kit",
    "dry_bag",
)


class UpgradeManager:
    """Track coins, upgrades, and a saved backpack between game sessions."""

    def __init__(self, save_path=None):
        project_folder = Path(__file__).resolve().parent.parent
        self.save_path = (
            Path(save_path)
            if save_path is not None
            else project_folder / "data" / "upgrades.json"
        )
        self.coins = 0
        self.levels = {key: 1 for key in UPGRADE_CATALOG}
        self.shovel_durability = SHOVEL_USES_BY_LEVEL[1]
        self.detector_durability = 25
        self.materials = {"planks": 0, "metal_scraps": 0}
        self.detector_lens = False
        # Existing saves and ordinary Continue sessions retain their tools.
        # A confirmed New Game resets these to false for the opening handoff.
        self.equipment = {
            "detector": True,
            "shovel": True,
            "flashlight": False,
        }
        self.flashlight_charge = 0.0
        self.dry_bag_owned = False
        self.starter_kit_available = False
        self.carried_treasures: list[CarriedTreasure] = []
        self.collection_discoveries_synced = False
        self._load()

    def current_upgrade(self, key):
        """Return the active level for an upgrade category."""
        return UPGRADE_CATALOG[key].levels[self.levels[key] - 1]

    @property
    def detector_range(self):
        """Return the Tidefinder range in world pixels for signal systems."""
        pixels_per_tile = settings.DETECTOR_RANGE / 5
        return round(self.current_upgrade("detector").value * pixels_per_tile)

    @property
    def max_shovel_durability(self):
        return SHOVEL_USES_BY_LEVEL[self.levels["shovel"]]

    @property
    def carry_capacity(self):
        return int(self.current_upgrade("backpack").value) + (
            2 if self.dry_bag_owned else 0
        )

    def purchase_flashlight(self):
        if self.owns_equipment("flashlight") or self.coins < FLASHLIGHT_PRICE:
            return False
        self.coins -= FLASHLIGHT_PRICE
        self.equipment["flashlight"] = True
        self.flashlight_charge = 360.0
        self.save()
        return True

    def purchase_battery_pack(self):
        if (
            not self.owns_equipment("flashlight")
            or self.coins < BATTERY_PACK_PRICE
            or self.flashlight_charge >= MAX_FLASHLIGHT_CHARGE
        ):
            return False
        self.coins -= BATTERY_PACK_PRICE
        self.flashlight_charge = min(
            MAX_FLASHLIGHT_CHARGE,
            self.flashlight_charge + BATTERY_PACK_SECONDS,
        )
        self.save()
        return True

    def drain_flashlight(self, seconds):
        if type(seconds) not in (int, float) or seconds < 0:
            raise ValueError("Flashlight drain must be a non-negative duration.")
        if not self.owns_equipment("flashlight") or self.flashlight_charge <= 0:
            self.flashlight_charge = 0.0
            return False
        self.flashlight_charge = max(0.0, self.flashlight_charge - seconds)
        return self.flashlight_charge > 0

    def purchase_field_repair_kit(self, equipment):
        if equipment not in ("detector", "shovel"):
            raise KeyError(equipment)
        damaged = (
            self.detector_repair_cost > 0
            if equipment == "detector"
            else self.shovel_repair_cost > 0
        )
        if not damaged or self.coins < FIELD_REPAIR_KIT_PRICE:
            return False
        self.coins -= FIELD_REPAIR_KIT_PRICE
        if equipment == "detector":
            self.detector_durability = 25
        else:
            self.shovel_durability = self.max_shovel_durability
        self.save()
        return True

    def purchase_dry_bag(self):
        if self.dry_bag_owned or self.coins < DRY_BAG_PRICE:
            return False
        self.coins -= DRY_BAG_PRICE
        self.dry_bag_owned = True
        self.save()
        return True

    @property
    def shovel_repair_cost(self):
        missing_uses = self.max_shovel_durability - self.shovel_durability
        if missing_uses <= 0:
            return 0
        return ceil(missing_uses * self.levels["shovel"] / 2)

    def use_shovel(self):
        """Spend one shovel use on a completed excavation."""
        if not self.owns_equipment("shovel") or self.shovel_durability <= 0:
            return False
        self.shovel_durability -= 1
        self.save()
        return True

    def repair_shovel(self):
        """Repair a worn shovel if owned and the wallet covers the cost."""
        cost = self.shovel_repair_cost
        if (
            not self.owns_equipment("shovel")
            or cost <= 0
            or self.coins < cost
        ):
            return False
        self.coins -= cost
        self.shovel_durability = self.max_shovel_durability
        self.save()
        return True

    @property
    def detector_repair_cost(self):
        missing_uses = 25 - self.detector_durability
        return ceil(missing_uses / 2) if missing_uses > 0 else 0

    def use_detector(self):
        if not self.owns_equipment("detector") or self.detector_durability <= 0:
            return False
        self.detector_durability -= 1
        self.save()
        return True

    def repair_detector(self):
        cost = self.detector_repair_cost
        if not self.owns_equipment("detector") or cost <= 0 or self.coins < cost:
            return False
        self.coins -= cost
        self.detector_durability = 25
        self.save()
        return True

    def owns_equipment(self, key):
        """Return whether the player has unlocked a gameplay tool."""
        if key not in self.equipment:
            raise KeyError(key)
        return self.equipment[key]

    def grant_equipment(self, key):
        """Unlock and persist a gameplay tool, returning whether it was new."""
        if key not in self.equipment:
            raise KeyError(key)
        if self.equipment[key]:
            return False
        self.equipment[key] = True
        self.save()
        return True

    def purchase_material(self, material, price):
        """Buy one crafting material from the supply shop."""
        if material not in self.materials:
            raise KeyError(material)
        if type(price) is not int or price < 0 or self.coins < price:
            return False
        self.coins -= price
        self.materials[material] += 1
        self.save()
        return True

    def purchase_tideglass_lens(self):
        """Install the directional lens after reaching Tidefinder Mk. V."""
        if (
            self.detector_lens
            or not self.owns_equipment("detector")
            or self.levels["detector"] < len(UPGRADE_CATALOG["detector"].levels)
            or self.coins < TIDEGLASS_LENS_PRICE
        ):
            return False
        self.coins -= TIDEGLASS_LENS_PRICE
        self.detector_lens = True
        self.save()
        return True

    def craft_shovel(self):
        """Craft a replacement shovel at the workbench from the recipe."""
        if self.owns_equipment("shovel") and self.shovel_durability > 0:
            return False
        if self.materials["planks"] < 1 or self.materials["metal_scraps"] < 3:
            return False
        self.materials["planks"] -= 1
        self.materials["metal_scraps"] -= 3
        if not self.owns_equipment("shovel"):
            self.levels["shovel"] = 1
            self.equipment["shovel"] = True
        self.shovel_durability = self.max_shovel_durability
        self.save()
        return True

    def collect_starter_kit(self):
        """Collect the cottage kit once and persist both tool unlocks."""
        if not self.starter_kit_available:
            return False
        self.equipment.update(detector=True, shovel=True)
        self.starter_kit_available = False
        self.save()
        return True

    def next_upgrade(self, key):
        """Return the next level, or None when the upgrade is maxed out."""
        current_level = self.levels[key]
        levels = UPGRADE_CATALOG[key].levels
        if current_level >= len(levels):
            return None
        return levels[current_level]

    def add_coins(self, amount):
        """Add earned coins to the saved wallet."""
        if type(amount) is not int or amount < 0:
            raise ValueError("Coin amounts must be non-negative integers.")
        self.coins += amount
        self.save()

    def spend_coins(self, amount):
        """Spend coins when the wallet can cover the requested price."""
        if type(amount) is not int or amount < 0:
            raise ValueError("Coin amounts must be non-negative integers.")
        if self.coins < amount:
            return False

        self.coins -= amount
        self.save()
        return True

    def add_to_backpack(self, treasure: Treasure) -> CarriedTreasure:
        """Store a found treasure until it is sold at the shop."""
        if treasure.definition.story_artifact:
            raise ValueError("Story artifacts cannot be stored in the backpack.")
        capacity = self.carry_capacity
        if len(self.carried_treasures) >= capacity:
            raise ValueError("The backpack is full.")

        carried = CarriedTreasure(
            treasure.definition,
            treasure.condition,
            treasure.coin_value,
        )
        self.carried_treasures.append(carried)
        self.save()
        return carried

    @property
    def inventory_stacks(self) -> tuple[InventoryStack, ...]:
        """Group carried items by treasure type and condition for the exchange."""
        stacks = []
        for definition in TREASURE_CATALOG:
            for condition in TREASURE_CONDITIONS:
                matching_items = [
                    item
                    for item in self.carried_treasures
                    if item.definition.index == definition.index
                    and item.condition == condition
                    and not item.definition.story_artifact
                ]
                if matching_items:
                    stacks.append(
                        InventoryStack(
                            definition,
                            condition,
                            len(matching_items),
                            matching_items[0].coin_value,
                        )
                    )
        return tuple(stacks)

    def sell_one_treasure(self, item_index, condition):
        """Sell one matching carried item and immediately save the wallet."""
        for index, item in enumerate(self.carried_treasures):
            if (
                item.definition.index == item_index
                and item.condition == condition
                and not item.definition.story_artifact
            ):
                sold_item = self.carried_treasures.pop(index)
                self.coins += sold_item.coin_value
                self.save()
                return sold_item
        return None

    def sell_backpack(self) -> int:
        """Credit all carried treasure values and empty the saved backpack."""
        saleable_treasures = [
            treasure
            for treasure in self.carried_treasures
            if not treasure.definition.story_artifact
        ]
        sale_value = sum(treasure.coin_value for treasure in saleable_treasures)
        self.coins += sale_value
        self.carried_treasures = [
            treasure
            for treasure in self.carried_treasures
            if treasure.definition.story_artifact
        ]
        self.save()
        return sale_value

    def mark_collection_discoveries_synced(self):
        """Persist completion of the one-time legacy backpack migration."""
        self.collection_discoveries_synced = True
        self.save()

    def purchase(self, key):
        """Buy the next level if the wallet can cover its price."""
        next_level = self.next_upgrade(key)
        if next_level is None or self.coins < next_level.price:
            return False

        self.coins -= next_level.price
        self.levels[key] = next_level.level
        if key == "shovel":
            self.shovel_durability = self.max_shovel_durability
        self.save()
        return True

    def reset(self):
        """Restore starting currency, equipment levels, and backpack."""
        self.coins = 0
        self.levels = {key: 1 for key in UPGRADE_CATALOG}
        self.shovel_durability = SHOVEL_USES_BY_LEVEL[1]
        self.detector_durability = 25
        self.materials = {"planks": 0, "metal_scraps": 0}
        self.detector_lens = False
        self.equipment = {
            "detector": False,
            "shovel": False,
            "flashlight": False,
        }
        self.flashlight_charge = 0.0
        self.dry_bag_owned = False
        self.starter_kit_available = True
        self.carried_treasures = []
        self.collection_discoveries_synced = False
        self.save()

    def save(self):
        """Save progression using an atomic file replacement."""
        save_data = {
            "version": 1,
            "coins": self.coins,
            "levels": self.levels,
            "shovel_durability": self.shovel_durability,
            "detector_durability": self.detector_durability,
            "materials": self.materials,
            "detector_lens": self.detector_lens,
            "flashlight_charge": self.flashlight_charge,
            "dry_bag_owned": self.dry_bag_owned,
            "equipment": self.equipment,
            "starter_kit_available": self.starter_kit_available,
            "collection_discoveries_synced": (
                self.collection_discoveries_synced
            ),
            "backpack": [
                {
                    "item_index": item.definition.index,
                    "condition": item.condition,
                }
                for item in self.carried_treasures
            ],
        }
        temporary_path = self.save_path.with_suffix(
            self.save_path.suffix + ".tmp"
        )

        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path.write_text(
            json.dumps(save_data, indent=2),
            encoding="utf-8",
        )
        temporary_path.replace(self.save_path)

    def _load(self):
        """Load saved progress, leaving a new game at its starting levels."""
        if not self.save_path.exists():
            return

        save_data = json.loads(self.save_path.read_text(encoding="utf-8"))
        if (
            not isinstance(save_data, dict)
            or type(save_data.get("version")) is not int
            or save_data["version"] != 1
            or type(save_data.get("coins")) is not int
            or save_data["coins"] < 0
            or not isinstance(save_data.get("levels"), dict)
        ):
            raise ValueError("The upgrades save file has an invalid format.")

        saved_levels = save_data["levels"]
        saved_equipment = save_data.get("equipment")
        if saved_equipment is not None:
            legacy_equipment_keys = {"detector", "shovel"}
            if (
                not isinstance(saved_equipment, dict)
                or set(saved_equipment)
                not in (legacy_equipment_keys, set(self.equipment))
                or any(
                    type(owned) is not bool
                    for owned in saved_equipment.values()
                )
            ):
                raise ValueError(
                    "The upgrades save file has invalid equipment data."
                )
            self.equipment.update(saved_equipment)
        saved_kit_available = save_data.get("starter_kit_available")
        if saved_kit_available is None:
            saved_kit_available = not all(self.equipment.values())
        if type(saved_kit_available) is not bool:
            raise ValueError(
                "The upgrades save file has invalid starter kit data."
            )
        self.starter_kit_available = saved_kit_available
        discoveries_synced = save_data.get(
            "collection_discoveries_synced",
            False,
        )
        if type(discoveries_synced) is not bool:
            raise ValueError(
                "The upgrades save file has invalid collection sync data."
            )

        for key, level in saved_levels.items():
            if key not in UPGRADE_CATALOG:
                raise ValueError(f"Unknown upgrade in save file: {key}")
            if (
                type(level) is not int
                or level < 1
                or level > len(UPGRADE_CATALOG[key].levels)
            ):
                raise ValueError(f"Invalid level saved for upgrade: {key}")

        saved_backpack = save_data.get("backpack", [])
        if not isinstance(saved_backpack, list):
            raise ValueError("The upgrades save file has invalid backpack data.")

        definitions = {item.index: item for item in TREASURE_CATALOG}
        for saved_item in saved_backpack:
            if not isinstance(saved_item, dict):
                raise ValueError("The upgrades save file has invalid backpack data.")

            item_index = saved_item.get("item_index")
            condition = saved_item.get("condition")
            if type(item_index) is not int or item_index not in definitions:
                raise ValueError("The upgrades save file has an invalid treasure.")
            if condition not in TREASURE_CONDITIONS:
                raise ValueError("The upgrades save file has an invalid condition.")

            definition = definitions[item_index]
            if item_index in SPECIAL_ARTIFACTS_BY_INDEX:
                raise ValueError(
                    "The upgrades save file contains a permanent story artifact."
                )
            coin_value = round(
                settings.RARITY_BASE_VALUES[definition.rarity]
                * settings.CONDITION_MULTIPLIERS[condition]
            )
            self.carried_treasures.append(
                CarriedTreasure(definition, condition, coin_value)
            )

        self.coins = save_data["coins"]
        self.levels.update(saved_levels)
        saved_shovel_durability = save_data.get(
            "shovel_durability",
            self.max_shovel_durability,
        )
        if (
            type(saved_shovel_durability) is not int
            or saved_shovel_durability < 0
            or saved_shovel_durability > self.max_shovel_durability
        ):
            raise ValueError(
                "The upgrades save file has invalid shovel durability."
            )
        self.shovel_durability = saved_shovel_durability
        detector_durability = save_data.get("detector_durability", 25)
        if type(detector_durability) is not int or not 0 <= detector_durability <= 25:
            raise ValueError("The upgrades save file has invalid detector durability.")
        self.detector_durability = detector_durability

        saved_materials = save_data.get(
            "materials",
            {"planks": 0, "metal_scraps": 0},
        )
        if (
            not isinstance(saved_materials, dict)
            or set(saved_materials) != set(self.materials)
            or any(
                type(quantity) is not int or quantity < 0
                for quantity in saved_materials.values()
            )
        ):
            raise ValueError("The upgrades save file has invalid materials.")
        self.materials.update(saved_materials)
        detector_lens = save_data.get("detector_lens", False)
        if type(detector_lens) is not bool:
            raise ValueError("The upgrades save file has invalid lens data.")
        self.detector_lens = detector_lens
        flashlight_charge = save_data.get("flashlight_charge", 0.0)
        if (
            type(flashlight_charge) not in (int, float)
            or not 0 <= flashlight_charge <= MAX_FLASHLIGHT_CHARGE
        ):
            raise ValueError("The upgrades save file has invalid flashlight charge.")
        self.flashlight_charge = float(flashlight_charge)
        dry_bag_owned = save_data.get("dry_bag_owned", False)
        if type(dry_bag_owned) is not bool:
            raise ValueError("The upgrades save file has invalid container data.")
        self.dry_bag_owned = dry_bag_owned
        self.collection_discoveries_synced = discoveries_synced
        capacity = self.carry_capacity
        if len(self.carried_treasures) > capacity:
            raise ValueError("The saved backpack exceeds its carry capacity.")
