"""Temporary statistics for one survival run."""

from game import settings


RARITY_RANKS = {
    rarity: rank
    for rank, rarity in enumerate(settings.RARITY_BASE_VALUES)
}


class GameSession:
    """Track survival and treasure statistics without changing permanent progress."""

    def __init__(self):
        self.treasures_collected = 0
        self.coins_earned = 0
        self.survival_bonus = 0
        self.days_survived = 0
        self.end_reason = None
        self.rarest_treasure = None
        self.newly_discovered_entries = []
        self._new_entry_indexes = set()

    def record_survived_days(self, days):
        """Record complete dawn-to-dawn survival cycles for this run."""
        if type(days) is not int or days < 0:
            raise ValueError("Survived days must be non-negative integers.")
        self.days_survived += days

    def record_survival_bonus(self, coin_amount):
        """Record a dawn reward as part of this session's coin earnings."""
        if type(coin_amount) is not int or coin_amount < 0:
            raise ValueError("Session coin earnings must be non-negative integers.")
        self.survival_bonus += coin_amount
        self.coins_earned += coin_amount

    def finish_by_monster(self):
        """Mark this run as ended by the nighttime monster."""
        self.end_reason = "caught"

    def record_treasure(self, treasure):
        """Count a found item and update the rarest item for this session."""
        definition = treasure.definition
        self.treasures_collected += 1
        if (
            self.rarest_treasure is None
            or RARITY_RANKS[definition.rarity]
            > RARITY_RANKS[self.rarest_treasure.rarity]
        ):
            self.rarest_treasure = definition

    def record_sale(self, coin_amount, newly_discovered_entries):
        """Record coins earned from selling carried treasure."""
        if type(coin_amount) is not int or coin_amount < 0:
            raise ValueError("Session coin earnings must be non-negative integers.")
        self.coins_earned += coin_amount

        self.record_discoveries(newly_discovered_entries)

    def record_discoveries(self, definitions):
        """Track first-time index entries as soon as treasures are found."""
        for definition in definitions:
            if definition.index not in self._new_entry_indexes:
                self._new_entry_indexes.add(definition.index)
                self.newly_discovered_entries.append(definition)
