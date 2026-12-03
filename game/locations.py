"""Hidden-location layouts and their guaranteed story-artifact sites."""

from dataclasses import dataclass

from game.treasure import EXPEDITION_KEY_INDEX


@dataclass(frozen=True)
class LocationProp:
    kind: str
    rect: tuple
    solid_rect: tuple


@dataclass(frozen=True)
class StoryArtifactSpawn:
    treasure_index: int
    position: tuple


@dataclass(frozen=True)
class HiddenLocationDefinition:
    id: str
    name: str
    required_milestone_id: str
    bounds: tuple
    discovery_area: tuple
    clue_area: tuple
    clue_message: str
    journal_description: str
    notification: str
    reward_artifacts: tuple
    interior_props: tuple
    required_artifact_index: int = None


STARTING_STORY_ARTIFACTS = (
    StoryArtifactSpawn(12, (1280, 1210)),
)

HIDDEN_LOCATIONS = (
    HiddenLocationDefinition(
        id="forgotten_cove",
        name="The Forgotten Cove",
        required_milestone_id="arrival",
        bounds=(1870, 700, 500, 480),
        discovery_area=(2040, 1045, 200, 80),
        clue_area=(2040, 978, 92, 72),
        clue_message=(
            "The ship's log says the crew hauled their equipment inland "
            "before the first night on the island."
        ),
        journal_description=(
            "A narrow sand pocket shelters a wreck and salt-stiff logbook. "
            "Its marks suggest the expedition came ashore here."
        ),
        notification=(
            "Forgotten Cove discovered: A wreck lies beyond the stone headland."
        ),
        reward_artifacts=(
            StoryArtifactSpawn(6, (2000, 1040)),
            StoryArtifactSpawn(10, (2260, 1040)),
            StoryArtifactSpawn(21, (2160, 1135)),
        ),
        interior_props=(
            LocationProp("rock", (1880, 735, 76, 46), (1886, 750, 64, 25)),
            LocationProp("rock", (1902, 710, 52, 36), (1906, 722, 44, 21)),
            LocationProp("rock", (2284, 770, 82, 48), (2290, 785, 70, 26)),
            LocationProp("plant", (2260, 826, 42, 40), (2274, 853, 14, 10)),
            LocationProp("cove_shipwreck", (1940, 810, 250, 150), (1970, 918, 190, 24)),
            LocationProp("cove_debris", (2200, 840, 82, 38), (0, 0, 0, 0)),
            LocationProp("cove_crate", (2225, 935, 56, 48), (2230, 957, 46, 26)),
            LocationProp("cove_debris", (2145, 1010, 58, 24), (0, 0, 0, 0)),
            LocationProp("snake_tracks", (1905, 1045, 124, 30), (0, 0, 0, 0)),
            LocationProp("snake_warning_sign", (2306, 1018, 38, 64), (0, 0, 0, 0)),
        ),
    ),
    HiddenLocationDefinition(
        id="overgrown_ruins",
        name="The Overgrown Ruins",
        required_milestone_id="expedition",
        bounds=(380, 2020, 560, 500),
        discovery_area=(570, 2070, 180, 85),
        clue_area=(735, 2295, 92, 78),
        clue_message=(
            "The same three-pronged mark found on the spyglass is carved "
            "beneath the settlement's oldest stone."
        ),
        journal_description=(
            "A grass-choked settlement surrounds an old marker. The spyglass's "
            "initials appear again in its broken walls."
        ),
        notification=(
            "Overgrown Ruins discovered: Expedition markings surface in an "
            "abandoned settlement."
        ),
        reward_artifacts=(
            StoryArtifactSpawn(15, (850, 2390)),
            StoryArtifactSpawn(22, (610, 2450)),
        ),
        interior_props=(
            LocationProp("ruins_house", (470, 2110, 174, 124), (482, 2172, 148, 48)),
            LocationProp("ruins_column", (700, 2100, 44, 84), (710, 2162, 24, 18)),
            LocationProp("ruins_column", (824, 2180, 44, 84), (834, 2242, 24, 18)),
            LocationProp("ruins_vines", (680, 2260, 112, 52), (0, 0, 0, 0)),
            LocationProp("ruins_marker", (735, 2310, 92, 78), (0, 0, 0, 0)),
            LocationProp("ruins_stones", (470, 2350, 100, 46), (0, 0, 0, 0)),
            LocationProp("ruins_marked_tree", (870, 2200, 48, 108), (0, 0, 0, 0)),
            LocationProp("ruins_warning_sign", (400, 2280, 38, 54), (0, 0, 0, 0)),
        ),
    ),
    HiddenLocationDefinition(
        id="sealed_passage",
        name="The Sealed Passage",
        required_milestone_id="secret",
        bounds=(1560, 2020, 560, 500),
        discovery_area=(1745, 2070, 190, 85),
        clue_area=(1818, 2190, 96, 76),
        clue_message=(
            "The carved lines match the sextant's impossible bearing, but "
            "the door still bars the way beyond."
        ),
        journal_description=(
            "A carved doorway stands beyond the threshold. Its markings echo "
            "the expedition's artifacts; the deeper way remains sealed."
        ),
        notification=(
            "Sealed Passage discovered: The Expedition Key opens the stone "
            "door beyond the sextant's impossible bearing."
        ),
        reward_artifacts=(
            StoryArtifactSpawn(20, (1980, 2250)),
            StoryArtifactSpawn(23, (2030, 2420)),
        ),
        interior_props=(
            LocationProp("passage_arch", (1702, 2058, 276, 106), (1732, 2110, 216, 32)),
            LocationProp("passage_rune", (1815, 2165, 102, 82), (0, 0, 0, 0)),
            LocationProp("sealed_door", (1740, 2310, 200, 168), (1762, 2338, 156, 140)),
            LocationProp("passage_debris", (1950, 2155, 72, 32), (0, 0, 0, 0)),
        ),
        required_artifact_index=EXPEDITION_KEY_INDEX,
    ),
)

HIDDEN_LOCATIONS_BY_ID = {
    location.id: location for location in HIDDEN_LOCATIONS
}
LOCATION_IDS = frozenset(HIDDEN_LOCATIONS_BY_ID)
