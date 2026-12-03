"""Collection index tracking and local save-file management."""

import json
from pathlib import Path

from game.treasure import (
    TREASURE_CATALOG,
    TREASURE_CONDITIONS,
    WATCH_TREASURE_INDEX,
)


class CollectionBook:
    """Track discovered treasure and save its condition counts locally."""

    def __init__(self, save_path=None):
        project_folder = Path(__file__).resolve().parent.parent
        self.save_path = (
            Path(save_path)
            if save_path is not None
            else project_folder / "data" / "collection.json"
        )
        self._condition_counts = {
            item.index: {condition: 0 for condition in TREASURE_CONDITIONS}
            for item in TREASURE_CATALOG
        }
        self._load()

    @property
    def discovered_count(self):
        """Return the number of unique treasure types discovered."""
        return sum(
            1
            for condition_counts in self._condition_counts.values()
            if sum(condition_counts.values()) > 0
        )

    @property
    def time_display_unlocked(self):
        """Return whether the permanently collected watch has been found."""
        return self.quantity(WATCH_TREASURE_INDEX) > 0

    @property
    def discovered_indexes(self):
        """Return the indexes currently revealed in the permanent collection."""
        return {
            item_index
            for item_index, condition_counts in self._condition_counts.items()
            if sum(condition_counts.values()) > 0
        }

    @property
    def total_collected(self):
        """Return the total number of treasures collected, including repeats."""
        return sum(
            sum(condition_counts.values())
            for condition_counts in self._condition_counts.values()
        )

    def quantity(self, item_index):
        """Return how many copies of one treasure type have been found."""
        return sum(self._condition_counts[item_index].values())

    def condition_counts(self, item_index):
        """Return a copy of the condition totals for one treasure type."""
        return self._condition_counts[item_index].copy()

    def record(self, treasure):
        """Add a collected treasure and save the updated index."""
        self.record_many([treasure])

    def record_many(self, treasures):
        """Add several sold treasures and save them in one write."""
        for treasure in treasures:
            counts = self._condition_counts[treasure.definition.index]
            if treasure.condition not in counts:
                raise ValueError(
                    f"Unknown treasure condition: {treasure.condition}"
                )

        for treasure in treasures:
            counts = self._condition_counts[treasure.definition.index]
            counts[treasure.condition] += 1
        self.save()

    def reset(self):
        """Clear saved collection discoveries for a new adventure."""
        self._condition_counts = {
            item.index: {condition: 0 for condition in TREASURE_CONDITIONS}
            for item in TREASURE_CATALOG
        }
        self.save()

    def save(self):
        """Write collection progress using an atomic file replacement."""
        items = {
            str(item_index): condition_counts
            for item_index, condition_counts in self._condition_counts.items()
            if sum(condition_counts.values()) > 0
        }
        save_data = {"version": 1, "items": items}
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
        """Load a saved collection, leaving a new collection empty."""
        if not self.save_path.exists():
            return

        save_data = json.loads(self.save_path.read_text(encoding="utf-8"))
        if (
            not isinstance(save_data, dict)
            or type(save_data.get("version")) is not int
            or save_data["version"] != 1
            or not isinstance(save_data.get("items"), dict)
        ):
            raise ValueError("The collection save file has an invalid format.")

        for saved_index, saved_conditions in save_data["items"].items():
            if not isinstance(saved_index, str) or not saved_index.isdigit():
                raise ValueError(
                    "The collection save file has an invalid item index."
                )

            item_index = int(saved_index)
            if item_index not in self._condition_counts:
                raise ValueError(
                    f"Unknown item index in collection save: {item_index}"
                )
            if not isinstance(saved_conditions, dict):
                raise ValueError("The collection save file has invalid condition data.")

            for condition, count in saved_conditions.items():
                if (
                    condition not in TREASURE_CONDITIONS
                    or type(count) is not int
                    or count < 0
                ):
                    raise ValueError("The collection save file has invalid counts.")
                self._condition_counts[item_index][condition] = count
