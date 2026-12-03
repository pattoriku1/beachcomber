"""Persistent, artifact-driven story journal and milestone progression."""

import json
from dataclasses import dataclass
from pathlib import Path

from game.locations import HIDDEN_LOCATIONS, LOCATION_IDS
from game.narrative import HISTORICAL_RECORDS_BY_ID
from game.narrative import MONSTER_LORE_BY_ID, MONSTER_LORE_ENTRIES
from game.treasure import (
    ANCIENT_COMPASS_INDEX,
    ANCIENT_RELIC_INDEX,
    EXPEDITION_KEY_INDEX,
    SPECIAL_ARTIFACTS_BY_INDEX,
    TREASURE_CATALOG,
)


STORY_TITLE = "The Island That Swallowed Its Past"


@dataclass(frozen=True)
class StoryClueDefinition:
    id: str
    title: str
    description: str
    notification: str
    milestone_id: str
    treasure_index: int


@dataclass(frozen=True)
class StoryMilestoneDefinition:
    id: str
    title: str
    clue_ids: tuple


@dataclass(frozen=True)
class StoryDiscovery:
    clue: StoryClueDefinition
    day: int


STORY_MILESTONES = (
    StoryMilestoneDefinition("arrival", "The Arrival", ("stopped_watch",)),
    StoryMilestoneDefinition(
        "memories",
        "Forgotten Memories",
        ("bottle_note",),
    ),
    StoryMilestoneDefinition(
        "expedition",
        "The Missing Expedition",
        ("expedition_spyglass",),
    ),
    StoryMilestoneDefinition(
        "secret",
        "The Island's Secret",
        ("sextant_bearing",),
    ),
    StoryMilestoneDefinition("truth", "The Truth", ("buried_chart",)),
)

STORY_CLUES = (
    StoryClueDefinition(
        id="stopped_watch",
        title="The Stopped Watch",
        description=(
            "An expedition captain's weathered watch; its hands stopped at an "
            "impossible hour. Someone from the lost voyage reached this island."
        ),
        notification=(
            "Captain's Watch found: Its hands stopped at an impossible hour."
        ),
        milestone_id="arrival",
        treasure_index=12,
    ),
    StoryClueDefinition(
        id="bottle_note",
        title="A Note in the Bottle",
        description=(
            "A damaged expedition letter warns the crew away from the island's "
            "interior. The surviving words hint at strange things after sunset."
        ),
        notification=(
            "Message Bottle found: The damaged letter warns against the "
            "island's interior."
        ),
        milestone_id="memories",
        treasure_index=6,
    ),
    StoryClueDefinition(
        id="expedition_spyglass",
        title="The Expedition Spyglass",
        description=(
            "This preserved expedition spyglass bears repeated cliffside "
            "markings. Its owner watched something move near the distant cliffs."
        ),
        notification=(
            "Antique Spyglass found: Its scratches mark movement near the "
            "island cliffs."
        ),
        milestone_id="expedition",
        treasure_index=10,
    ),
    StoryClueDefinition(
        id="sextant_bearing",
        title="A Broken Bearing",
        description=(
            "The gilded sextant bears coordinates no ordinary map can place. "
            "They point somewhere beyond the known coast."
        ),
        notification=(
            "Gilded Sextant found: Its engraved coordinates match no "
            "ordinary chart."
        ),
        milestone_id="secret",
        treasure_index=15,
    ),
    StoryClueDefinition(
        id="buried_chart",
        title="The Buried Chart",
        description=(
            "The old map marks a place deep inland, linking the expedition's "
            "finds to a site deliberately erased from history."
        ),
        notification=(
            "Pirate King's Map found: Its inland site was deliberately "
            "erased from history."
        ),
        milestone_id="truth",
        treasure_index=20,
    ),
)

CLUES_BY_ID = {clue.id: clue for clue in STORY_CLUES}
CLUES_BY_TREASURE_INDEX = {
    clue.treasure_index: clue for clue in STORY_CLUES
}
MILESTONES_BY_ID = {
    milestone.id: milestone for milestone in STORY_MILESTONES
}
TREASURE_INDEXES = {item.index for item in TREASURE_CATALOG}
SPECIAL_ARTIFACT_LOCATION_IDS = {
    ANCIENT_COMPASS_INDEX: "forgotten_cove",
    EXPEDITION_KEY_INDEX: "overgrown_ruins",
    ANCIENT_RELIC_INDEX: "sealed_passage",
}


class StoryJournal:
    """Track clue artifacts and unlock milestones in order."""

    def __init__(self, save_path=None):
        project_folder = Path(__file__).resolve().parent.parent
        self.save_path = (
            Path(save_path)
            if save_path is not None
            else project_folder / "data" / "story.json"
        )
        self.found_artifacts = {}
        self.discovered_clues = {}
        self.unlocked_locations = set()
        self.discovered_locations = {}
        self.discovered_location_clues = {}
        self.discovered_records = {}
        self.discovered_special_artifacts = {}
        self.sealed_door_opened = False
        self.story_resolved = False
        self._load()
        self.refresh_location_unlocks()

    @property
    def current_milestone(self):
        return next(
            (
                milestone
                for milestone in STORY_MILESTONES
                if not self.is_milestone_complete(milestone.id)
            ),
            None,
        )

    @property
    def completed_milestones(self):
        return sum(
            self.is_milestone_complete(milestone.id)
            for milestone in STORY_MILESTONES
        )

    @property
    def unlocked_location_ids(self):
        return frozenset(self.unlocked_locations)

    @property
    def discovered_location_ids(self):
        return frozenset(self.discovered_locations)

    @property
    def discovered_record_ids(self):
        return frozenset(self.discovered_records)

    @property
    def discovered_location_clue_ids(self):
        return frozenset(self.discovered_location_clues)

    @property
    def monster_lore_discovery_days(self):
        return {
            entry.id: self.discovered_records[entry.record_id]
            for entry in MONSTER_LORE_ENTRIES
            if entry.record_id in self.discovered_records
        }

    def has_monster_lore(self, lore_id):
        entry = MONSTER_LORE_BY_ID.get(lore_id)
        if entry is None:
            raise KeyError(f"Unknown monster lore entry: {lore_id!r}")
        return entry.id in self.monster_lore_discovery_days

    def is_milestone_unlocked(self, milestone_id):
        milestone_index = self._milestone_index(milestone_id)
        return all(
            self.is_milestone_complete(milestone.id)
            for milestone in STORY_MILESTONES[:milestone_index]
        )

    def is_milestone_complete(self, milestone_id):
        milestone = MILESTONES_BY_ID.get(milestone_id)
        if milestone is None:
            raise KeyError(f"Unknown story milestone: {milestone_id!r}")
        return all(
            clue_id in self.discovered_clues
            for clue_id in milestone.clue_ids
        )

    def milestone_status(self, milestone_id):
        if self.is_milestone_complete(milestone_id):
            return "complete"
        if self.is_milestone_unlocked(milestone_id):
            return "in_progress"
        return "locked"

    def clues_for_milestone(self, milestone_id):
        milestone = MILESTONES_BY_ID.get(milestone_id)
        if milestone is None:
            raise KeyError(f"Unknown story milestone: {milestone_id!r}")
        return tuple(
            (CLUES_BY_ID[clue_id], self.discovered_clues[clue_id])
            for clue_id in milestone.clue_ids
            if clue_id in self.discovered_clues
        )

    def is_location_unlocked(self, location_id):
        self._validate_location_id(location_id)
        return location_id in self.unlocked_locations

    def location_status(self, location_id):
        self._validate_location_id(location_id)
        if location_id in self.discovered_locations:
            return "discovered"
        if location_id in self.unlocked_locations:
            return "unlocked"
        return "locked"

    def has_found_artifact(self, item_index):
        return (
            item_index in self.found_artifacts
            or item_index in self.discovered_special_artifacts
        )

    def refresh_location_unlocks(self):
        newly_unlocked = self._refresh_location_unlocks()
        if newly_unlocked:
            self.save()
        return newly_unlocked

    def _refresh_location_unlocks(self):
        newly_unlocked = []
        for location in HIDDEN_LOCATIONS:
            if (
                self.is_milestone_complete(location.required_milestone_id)
                and (
                    location.required_artifact_index is None
                    or location.required_artifact_index
                    in self.discovered_special_artifacts
                )
                and location.id not in self.unlocked_locations
            ):
                self.unlocked_locations.add(location.id)
                newly_unlocked.append(location.id)
        return tuple(newly_unlocked)

    def discover_location(self, location_id, day):
        self._validate_location_id(location_id)
        if type(day) is not int or day < 1:
            raise ValueError("The discovery day must be a positive integer.")
        if location_id not in self.unlocked_locations:
            return False
        if location_id in self.discovered_locations:
            return False

        self.discovered_locations[location_id] = day
        self.save()
        return True

    def discover_location_clue(self, location_id, day):
        self._validate_location_id(location_id)
        if type(day) is not int or day < 1:
            raise ValueError("The discovery day must be a positive integer.")
        if location_id not in self.discovered_locations:
            return False
        if location_id in self.discovered_location_clues:
            return False

        self.discovered_location_clues[location_id] = day
        self.save()
        return True

    def discover_special_artifact(self, item_index, day):
        if item_index not in SPECIAL_ARTIFACTS_BY_INDEX:
            raise ValueError("The special artifact index is invalid.")
        if type(day) is not int or day < 1:
            raise ValueError("The discovery day must be a positive integer.")
        required_location_id = SPECIAL_ARTIFACT_LOCATION_IDS[item_index]
        if required_location_id not in self.discovered_locations:
            return False
        if item_index in self.discovered_special_artifacts:
            return False

        self.discovered_special_artifacts[item_index] = day
        self._refresh_location_unlocks()
        self.save()
        return True

    def discover_record(self, record_id, day):
        record = HISTORICAL_RECORDS_BY_ID.get(record_id)
        if record is None:
            raise KeyError(f"Unknown historical record: {record_id!r}")
        if type(day) is not int or day < 1:
            raise ValueError("The discovery day must be a positive integer.")
        if record.location_id not in self.unlocked_locations:
            return False
        if record_id in self.discovered_records:
            return False

        self.discovered_records[record_id] = day
        self.save()
        return True

    def observe_treasure(self, item_index, day):
        """Record a special artifact and return newly revealed story clues."""
        if type(item_index) is not int or item_index not in TREASURE_INDEXES:
            raise ValueError("The story artifact index is invalid.")
        if type(day) is not int or day < 1:
            raise ValueError("The discovery day must be a positive integer.")
        if item_index not in CLUES_BY_TREASURE_INDEX:
            return ()
        if item_index in self.found_artifacts:
            return ()

        self.found_artifacts[item_index] = day
        discoveries = []
        for milestone in STORY_MILESTONES:
            if not self.is_milestone_unlocked(milestone.id):
                break
            for clue_id in milestone.clue_ids:
                clue = CLUES_BY_ID[clue_id]
                if (
                    clue.treasure_index in self.found_artifacts
                    and clue_id not in self.discovered_clues
                ):
                    clue_day = self.found_artifacts[clue.treasure_index]
                    self.discovered_clues[clue_id] = clue_day
                    discoveries.append(StoryDiscovery(clue, clue_day))
            if not self.is_milestone_complete(milestone.id):
                break

        self._refresh_location_unlocks()
        self.save()
        return tuple(discoveries)

    @property
    def is_story_ready_to_resolve(self):
        return (
            self.is_milestone_complete("truth")
            and self.has_found_artifact(ANCIENT_RELIC_INDEX)
        )

    def open_sealed_door(self):
        """Record that the Expedition Key has unsealed the stone doorway."""
        if self.sealed_door_opened:
            return False
        self.sealed_door_opened = True
        self.save()
        return True

    def resolve_story(self):
        """Mark the island's main mystery as resolved."""
        if self.story_resolved:
            return False
        self.story_resolved = True
        self.save()
        return True

    def reset(self):
        """Clear all saved story, clue, record, and location discoveries."""
        self.found_artifacts = {}
        self.discovered_clues = {}
        self.unlocked_locations = set()
        self.discovered_locations = {}
        self.discovered_location_clues = {}
        self.discovered_records = {}
        self.discovered_special_artifacts = {}
        self.sealed_door_opened = False
        self.story_resolved = False
        self.save()

    def save(self):
        save_data = {
            "version": 1,
            "found_artifacts": {
                str(index): day
                for index, day in sorted(self.found_artifacts.items())
            },
            "discovered_clues": dict(sorted(self.discovered_clues.items())),
            "unlocked_locations": sorted(self.unlocked_locations),
            "discovered_locations": dict(
                sorted(self.discovered_locations.items())
            ),
            "discovered_location_clues": dict(
                sorted(self.discovered_location_clues.items())
            ),
            "discovered_records": dict(sorted(self.discovered_records.items())),
            "special_artifacts": {
                str(index): day
                for index, day in sorted(
                    self.discovered_special_artifacts.items()
                )
            },
            "sealed_door_opened": self.sealed_door_opened,
            "story_resolved": self.story_resolved,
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

    def _milestone_index(self, milestone_id):
        for index, milestone in enumerate(STORY_MILESTONES):
            if milestone.id == milestone_id:
                return index
        raise KeyError(f"Unknown story milestone: {milestone_id!r}")

    @staticmethod
    def _validate_location_id(location_id):
        if not isinstance(location_id, str) or location_id not in LOCATION_IDS:
            raise KeyError(f"Unknown story location: {location_id!r}")

    def _load(self):
        if not self.save_path.exists():
            return

        save_data = json.loads(self.save_path.read_text(encoding="utf-8"))
        if (
            not isinstance(save_data, dict)
            or type(save_data.get("version")) is not int
            or save_data["version"] != 1
            or not isinstance(save_data.get("found_artifacts"), dict)
            or not isinstance(save_data.get("discovered_clues"), dict)
        ):
            raise ValueError("The story journal save file has an invalid format.")

        for saved_index, day in save_data["found_artifacts"].items():
            if (
                not isinstance(saved_index, str)
                or not saved_index.isdigit()
                or int(saved_index) not in CLUES_BY_TREASURE_INDEX
                or type(day) is not int
                or day < 1
            ):
                raise ValueError(
                    "The story journal save file has invalid artifacts."
                )
            self.found_artifacts[int(saved_index)] = day

        for clue_id, day in save_data["discovered_clues"].items():
            clue = CLUES_BY_ID.get(clue_id)
            if (
                clue is None
                or type(day) is not int
                or day < 1
                or clue.treasure_index not in self.found_artifacts
                or self.found_artifacts[clue.treasure_index] != day
            ):
                raise ValueError(
                    "The story journal save file has invalid discoveries."
                )
            self.discovered_clues[clue_id] = day

        saved_special_artifacts = save_data.get("special_artifacts", {})
        if not isinstance(saved_special_artifacts, dict):
            raise ValueError(
                "The story journal save file has invalid special artifacts."
            )
        for saved_index, day in saved_special_artifacts.items():
            if (
                not isinstance(saved_index, str)
                or not saved_index.isdigit()
                or int(saved_index) not in SPECIAL_ARTIFACTS_BY_INDEX
                or type(day) is not int
                or day < 1
            ):
                raise ValueError(
                    "The story journal save file has invalid special artifacts."
                )
            self.discovered_special_artifacts[int(saved_index)] = day

        saved_unlocked_locations = save_data.get("unlocked_locations", [])
        saved_discovered_locations = save_data.get(
            "discovered_locations",
            {},
        )
        if (
            not isinstance(saved_unlocked_locations, list)
            or not isinstance(saved_discovered_locations, dict)
        ):
            raise ValueError(
                "The story journal save file has invalid locations."
            )
        for location_id in saved_unlocked_locations:
            self._validate_location_id(location_id)
            location = next(
                item for item in HIDDEN_LOCATIONS if item.id == location_id
            )
            if not self.is_milestone_complete(location.required_milestone_id):
                raise ValueError(
                    "The story journal save file has locked locations unlocked."
                )
            self.unlocked_locations.add(location_id)

        if "special_artifacts" not in save_data:
            for location in HIDDEN_LOCATIONS:
                if (
                    location.required_artifact_index is not None
                    and self.is_milestone_complete(
                        location.required_milestone_id
                    )
                ):
                    self.unlocked_locations.add(location.id)

        for location_id, day in saved_discovered_locations.items():
            self._validate_location_id(location_id)
            if (
                location_id not in self.unlocked_locations
                or type(day) is not int
                or day < 1
            ):
                raise ValueError(
                    "The story journal save file has invalid discoveries."
                )
            self.discovered_locations[location_id] = day

        for item_index in self.discovered_special_artifacts:
            required_location_id = SPECIAL_ARTIFACT_LOCATION_IDS[item_index]
            if required_location_id not in self.discovered_locations:
                raise ValueError(
                    "The story journal save file has an artifact from an "
                    "undiscovered location."
                )

        saved_location_clues = save_data.get(
            "discovered_location_clues",
            {},
        )
        if not isinstance(saved_location_clues, dict):
            raise ValueError(
                "The story journal save file has invalid location clues."
            )
        for location_id, day in saved_location_clues.items():
            self._validate_location_id(location_id)
            if (
                location_id not in self.discovered_locations
                or type(day) is not int
                or day < 1
            ):
                raise ValueError(
                    "The story journal save file has invalid location clues."
                )
            self.discovered_location_clues[location_id] = day

        saved_records = save_data.get("discovered_records", {})
        if not isinstance(saved_records, dict):
            raise ValueError(
                "The story journal save file has invalid historical records."
            )
        for record_id, day in saved_records.items():
            record = HISTORICAL_RECORDS_BY_ID.get(record_id)
            if (
                record is None
                or record.location_id not in self.unlocked_locations
                or type(day) is not int
                or day < 1
            ):
                raise ValueError(
                    "The story journal save file has invalid historical records."
                )
            self.discovered_records[record_id] = day

        sealed_door_opened = save_data.get("sealed_door_opened", False)
        story_resolved = save_data.get("story_resolved", False)
        if type(sealed_door_opened) is not bool or type(story_resolved) is not bool:
            raise ValueError("The story journal save file has invalid flags.")
        self.sealed_door_opened = sealed_door_opened
        self.story_resolved = story_resolved

        for milestone_index in range(len(STORY_MILESTONES)):
            if any(
                clue_id in self.discovered_clues
                for later_milestone in STORY_MILESTONES[milestone_index + 1:]
                for clue_id in later_milestone.clue_ids
            ) and not all(
                self.is_milestone_complete(previous.id)
                for previous in STORY_MILESTONES[:milestone_index + 1]
            ):
                raise ValueError(
                    "The story journal save file has out-of-order milestones."
                )
