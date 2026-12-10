"""Randomly placed buried treasures, detection, and digging."""

import random
from dataclasses import dataclass

import pygame  # type: ignore

from game import settings


@dataclass(frozen=True)
class TreasureDefinition:
    """Permanent collection-index information for one kind of treasure."""

    index: int
    name: str
    rarity: str
    description: str
    story_artifact: bool = False
    discovery_notification: str = ""


@dataclass(frozen=True)
class Treasure:
    """A buried treasure with its generated condition and reward value."""

    position: pygame.Vector2
    definition: TreasureDefinition
    condition: str
    coin_value: int
    ground_type: str = "soft"

    @property
    def dig_time_multiplier(self):
        """Return the added effort required by the sand around this find."""
        return {
            "soft": 0.85,
            "wet": 1.0,
            "compacted": 1.2,
            "rocky": 1.5,
        }.get(self.ground_type, 1.0)


@dataclass(frozen=True)
class CarriedTreasure:
    """A discovered treasure stored in the player's backpack."""

    definition: TreasureDefinition
    condition: str
    coin_value: int


TREASURE_CATALOG = (
    TreasureDefinition(
        1, "Sand Dollar", "Common", "A smooth shell with a star pattern."
    ),
    TreasureDefinition(
        2, "Sea Glass", "Common", "A colorful piece of glass softened by the waves."
    ),
    TreasureDefinition(
        3, "Tiny Conch", "Common", "A little spiral shell from the tide line."
    ),
    TreasureDefinition(
        4, "Driftwood Carving", "Common", "A small fish carved from beach wood."
    ),
    TreasureDefinition(
        5, "Starfish Pin", "Uncommon", "A bright pin shaped like a five-armed starfish."
    ),
    TreasureDefinition(
        6, "Message Bottle", "Uncommon", "A sealed bottle with a note tucked inside."
    ),
    TreasureDefinition(
        7, "Coral Pendant", "Uncommon", "A pendant made from a smooth piece of coral."
    ),
    TreasureDefinition(
        8, "Brass Button", "Uncommon", "An old brass button with a wave stamped on it."
    ),
    TreasureDefinition(
        9, "Silver Locket", "Rare", "A silver locket with a tiny beach portrait."
    ),
    TreasureDefinition(
        10,
        "Antique Spyglass",
        "Rare",
        "A brass spyglass once used by a ship's lookout.",
    ),
    TreasureDefinition(
        11, "Pearl Necklace", "Rare", "A delicate necklace strung with sea pearls."
    ),
    TreasureDefinition(
        12, "Captain's Watch", "Rare", "A ship captain's watch stopped at high tide."
    ),
    TreasureDefinition(
        13, "Pirate Compass", "Epic", "A jeweled compass that points toward adventure."
    ),
    TreasureDefinition(
        14, "Mermaid's Comb", "Epic", "A pearl-inlaid comb from an old sea legend."
    ),
    TreasureDefinition(
        15,
        "Gilded Sextant",
        "Epic",
        "A golden navigation tool etched with constellations.",
    ),
    TreasureDefinition(
        16, "Moonlit Pearl", "Epic", "A glowing pearl with a soft blue shimmer."
    ),
    TreasureDefinition(
        17, "Sunken Crown", "Legendary", "A lost crown decorated with five ocean gems."
    ),
    TreasureDefinition(
        18, "Mermaid's Tear", "Legendary", "A rare crystal said to hold a drop of the sea."
    ),
    TreasureDefinition(
        19,
        "Golden Trident",
        "Legendary",
        "A tiny golden trident from a forgotten kingdom.",
    ),
    TreasureDefinition(
        20,
        "Pirate King's Map",
        "Legendary",
        "A weathered map marking a legendary hidden cove.",
    ),
    TreasureDefinition(
        21,
        "Ancient Compass",
        "Epic",
        "An expedition compass whose needle stirs near overlooked traces.",
        story_artifact=True,
        discovery_notification=(
            "Ancient Compass found! It can guide you toward nearby points "
            "of interest."
        ),
    ),
    TreasureDefinition(
        22,
        "Expedition Key",
        "Epic",
        "A heavy key stamped with the missing expedition's three-pronged mark.",
        story_artifact=True,
        discovery_notification=(
            "Expedition Key found! It fits the lock at the Sealed Passage."
        ),
    ),
    TreasureDefinition(
        23,
        "Ancient Relic",
        "Legendary",
        "A smooth, ancient relic whose purpose remains unclear.",
        story_artifact=True,
        discovery_notification=(
            "Ancient Relic found! Its quiet markings offer no explanation."
        ),
    ),
)
ANCIENT_COMPASS_INDEX = 21
EXPEDITION_KEY_INDEX = 22
ANCIENT_RELIC_INDEX = 23
SPECIAL_ARTIFACTS = tuple(
    item for item in TREASURE_CATALOG if item.story_artifact
)
SPECIAL_ARTIFACTS_BY_INDEX = {
    item.index: item for item in SPECIAL_ARTIFACTS
}
WATCH_TREASURE = next(
    item for item in TREASURE_CATALOG if item.name == "Captain's Watch"
)
WATCH_TREASURE_INDEX = WATCH_TREASURE.index
WATCH_SPAWN_PROBABILITY = (
    settings.RARITY_SPAWN_WEIGHTS[WATCH_TREASURE.rarity]
    / sum(settings.RARITY_SPAWN_WEIGHTS.values())
    / sum(item.rarity == WATCH_TREASURE.rarity for item in TREASURE_CATALOG)
)
TREASURE_CONDITIONS = tuple(settings.CONDITION_MULTIPLIERS)


class TreasureField:
    """Stores buried treasures without drawing them on the beach."""

    def __init__(
        self,
        count,
        starting_player_rect,
        world_bounds=None,
        obstacles=(),
    ):
        if world_bounds is None:
            world_bounds = pygame.Rect(
                0,
                0,
                settings.WORLD_WIDTH,
                settings.WORLD_HEIGHT,
            )

        self.treasures = []
        safe_start_area = starting_player_rect.inflate(
            settings.TREASURE_SAFE_START_DISTANCE * 2,
            settings.TREASURE_SAFE_START_DISTANCE * 2,
        )

        for _ in range(count):
            for _ in range(100):
                position = pygame.Vector2(
                    random.randint(world_bounds.left + 20, world_bounds.right - 20),
                    random.randint(
                        settings.TREASURE_SPAWN_MIN_Y,
                        world_bounds.bottom - 20,
                    ),
                )
                far_enough_from_start = not safe_start_area.collidepoint(position)
                clear_of_objects = not any(
                    obstacle.collidepoint(position) for obstacle in obstacles
                )
                far_enough_from_treasures = all(
                    position.distance_to(treasure.position)
                    >= settings.TREASURE_MIN_SPACING
                    for treasure in self.treasures
                )

                if (
                    far_enough_from_start
                    and clear_of_objects
                    and far_enough_from_treasures
                ):
                    rarity = random.choices(
                        tuple(settings.RARITY_BASE_VALUES),
                        weights=[
                            settings.RARITY_SPAWN_WEIGHTS[item]
                            for item in settings.RARITY_BASE_VALUES
                        ],
                        k=1,
                    )[0]
                    definition = random.choice(
                        [
                            item
                            for item in TREASURE_CATALOG
                            if item.rarity == rarity
                            and not item.story_artifact
                        ]
                    )
                    condition = random.choices(
                        TREASURE_CONDITIONS,
                        weights=[
                            settings.CONDITION_SPAWN_WEIGHTS[item]
                            for item in TREASURE_CONDITIONS
                        ],
                        k=1,
                    )[0]
                    coin_value = round(
                        settings.RARITY_BASE_VALUES[rarity]
                        * settings.CONDITION_MULTIPLIERS[condition]
                    )
                    self.treasures.append(
                        Treasure(
                            position,
                            definition,
                            condition,
                            coin_value,
                            self._ground_type_at(position),
                        )
                    )
                    break
            else:
                raise RuntimeError("Could not place all treasures on the beach.")

    def contains_definition(self, item_index):
        return any(
            treasure.definition.index == item_index
            for treasure in self.treasures
        )

    def add_fixed_treasure(self, item_index, position, obstacles=()):
        """Add a guaranteed artifact at a clear position if not already present."""
        definition = next(
            (item for item in TREASURE_CATALOG if item.index == item_index),
            None,
        )
        if definition is None:
            raise ValueError(f"Unknown treasure index: {item_index}")
        if self.contains_definition(item_index):
            return None

        point = pygame.Vector2(position)
        if any(obstacle.collidepoint(point) for obstacle in obstacles):
            raise ValueError("A fixed treasure cannot overlap a solid object.")
        condition = random.choices(
            TREASURE_CONDITIONS,
            weights=[
                settings.CONDITION_SPAWN_WEIGHTS[item]
                for item in TREASURE_CONDITIONS
            ],
            k=1,
        )[0]
        coin_value = round(
            settings.RARITY_BASE_VALUES[definition.rarity]
            * settings.CONDITION_MULTIPLIERS[condition]
        )
        treasure = Treasure(
            point,
            definition,
            condition,
            coin_value,
            self._ground_type_at(point),
        )
        self.treasures.append(treasure)
        return treasure

    @staticmethod
    def _ground_type_at(position):
        """Map broad hand-authored world regions to distinct digging sand."""
        if position.y < settings.MARKETPLACE_Y:
            return "wet"
        if position.y > settings.RIVER_BASE_Y:
            return "rocky"
        if (
            abs(position.x - settings.MARKETPLACE_CENTER_X) < 360
            and position.y < settings.RIVER_BASE_Y - 180
        ):
            return "compacted"
        return "soft"

    def nearest_position(self, player_position):
        """Return the world position of the closest buried treasure."""
        treasure = self.nearest_treasure(player_position)
        if treasure is None:
            return None
        return treasure.position

    def nearest_distance(self, player_position):
        """Return the closest buried treasure distance in world units."""
        treasure = self.nearest_treasure(player_position)
        if treasure is None:
            return None

        return pygame.Vector2(player_position).distance_to(treasure.position)

    def nearest_treasure(self, player_position):
        """Return the closest buried item for detector-specific signals."""
        player_position = pygame.Vector2(player_position)
        if not self.treasures:
            return None

        return min(
            self.treasures,
            key=lambda treasure: player_position.distance_to(
                treasure.position
            ),
        )

    def watch_distance(self, player_position):
        """Return the distance to the closest buried Captain's Watch."""
        player_position = pygame.Vector2(player_position)
        watch_treasures = [
            treasure
            for treasure in self.treasures
            if treasure.definition.index == WATCH_TREASURE_INDEX
        ]
        if not watch_treasures:
            return None
        return min(
            player_position.distance_to(treasure.position)
            for treasure in watch_treasures
        )

    def signal_strength(self, player_position, detection_range=None):
        """Return a value from 0 to 1 when treasure is within detector range."""
        if detection_range is None:
            detection_range = settings.DETECTOR_RANGE

        nearest_distance = self.nearest_distance(player_position)
        if nearest_distance is None:
            return None
        if nearest_distance > detection_range:
            return None

        return 1 - nearest_distance / detection_range

    def dig(self, player_position):
        """Return and remove nearby treasure, or return None if none is close."""
        player_position = pygame.Vector2(player_position)
        if not self.treasures:
            return None

        nearest = min(
            self.treasures,
            key=lambda treasure: player_position.distance_to(treasure.position),
        )
        if player_position.distance_to(nearest.position) > settings.DIG_RANGE:
            return None

        self.treasures.remove(nearest)
        return nearest
