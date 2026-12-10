"""Story characters, conversations, and historical records."""

from dataclasses import dataclass


NEW_GAME_OPENING_PAGES = (
    "Your eyes open beside the cottage bed. Morning light slips through the "
    "salt-streaked windows. The storm is gone, but you have no tools or supplies.",
    "If you are reading this, the lighthouse light went out before dawn.",
    "Find the brass mechanism by the western pier. It belongs in the lighthouse wheel.",
    "Leave through the cottage door. Follow the shore, and do not trust the sand after dark.",
    "A field kit with a metal detector and shovel is beside the chart table. "
    "Take it before you head to the beach.",
)


@dataclass(frozen=True)
class StoryNPCDefinition:
    id: str
    name: str
    role: str
    personality: str
    position: tuple
    skin_color: tuple
    hair_color: tuple
    shirt_color: tuple
    accent_color: tuple
    accessory: str
    prop: str
    location_id: str = None


@dataclass(frozen=True)
class HistoricalRecordDefinition:
    id: str
    title: str
    text: str
    notification: str
    location_id: str
    rect: tuple
    visual: str


@dataclass(frozen=True)
class MonsterLoreDefinition:
    id: str
    title: str
    description: str
    record_id: str


STORY_NPCS = (
    StoryNPCDefinition(
        id="old_fisherman",
        name="Elias",
        role="Old Fisherman",
        personality="patient, observant, and cautious",
        position=(1490, 650),
        skin_color=(185, 133, 99),
        hair_color=(177, 174, 151),
        shirt_color=(86, 126, 125),
        accent_color=(199, 171, 120),
        accessory="fisher_hat",
        prop="fishing_rod",
    ),
    StoryNPCDefinition(
        id="traveling_collector",
        name="Niko",
        role="Traveling Collector",
        personality="curious, charming, and easily distracted by artifacts",
        position=(1415, 820),
        skin_color=(218, 164, 125),
        hair_color=(72, 58, 48),
        shirt_color=(116, 87, 130),
        accent_color=(224, 184, 96),
        accessory="visor",
        prop="satchel",
    ),
    StoryNPCDefinition(
        id="ruins_researcher",
        name="Dr. Amara Venn",
        role="Ruins Researcher",
        personality="methodical, thoughtful, and wary of easy answers",
        position=(650, 2250),
        skin_color=(190, 145, 111),
        hair_color=(54, 51, 48),
        shirt_color=(119, 131, 103),
        accent_color=(205, 190, 147),
        accessory="spectacles",
        prop="notebook",
        location_id="overgrown_ruins",
    ),
)


HISTORICAL_RECORDS = (
    HistoricalRecordDefinition(
        id="cove_manifest",
        title="Old Supply Manifest",
        text=(
            "Three crates were assigned to the inland survey. Beside one, "
            "someone added: “Leave the marked crate unopened until morning.”"
        ),
        notification=(
            "Old Supply Manifest found and recorded in the Story Journal."
        ),
        location_id="forgotten_cove",
        rect=(2220, 900, 42, 34),
        visual="paper",
    ),
    HistoricalRecordDefinition(
        id="damaged_ship_log",
        title="Damaged Ship Log",
        text=(
            "The night watch heard a voice from inland answer the ship's bell. "
            "The captain ordered the shore party to stay near the water."
        ),
        notification=(
            "Damaged Ship Log found and recorded in the Story Journal."
        ),
        location_id="forgotten_cove",
        rect=(2010, 1000, 42, 34),
        visual="paper",
    ),
    HistoricalRecordDefinition(
        id="research_notebook",
        title="Research Notebook",
        text=(
            "The three-pronged mark predates the expedition. Its angles recur "
            "in the coast, the settlement, and the impossible bearing."
        ),
        notification=(
            "Research Notebook found and recorded in the Story Journal."
        ),
        location_id="overgrown_ruins",
        rect=(675, 2280, 42, 34),
        visual="paper",
    ),
    HistoricalRecordDefinition(
        id="inhabitants_inscription",
        title="Inscription of the First Inhabitants",
        text=(
            "“We gave the island no name. It remembers every name we take "
            "away.” The final line has been worn smooth."
        ),
        notification=(
            "Ancient Inscription found and recorded in the Story Journal."
        ),
        location_id="overgrown_ruins",
        rect=(850, 2405, 48, 34),
        visual="stone",
    ),
    HistoricalRecordDefinition(
        id="sealed_record",
        title="Sealed Record",
        text=(
            "Salt has erased most of the writing. One line remains beneath "
            "the resin seal: “When the passage opens, do not call what answers.”"
        ),
        notification=(
            "Sealed Record found; its meaning remains unclear."
        ),
        location_id="sealed_passage",
        rect=(1940, 2200, 42, 34),
        visual="sealed",
    ),
    HistoricalRecordDefinition(
        id="shoreline_ledger",
        title="High-Water Ledger",
        text=(
            "The tide pulls out, but that ridge moves against it. We called "
            "it guardian of the old coast-marker. The night I carried the "
            "captain's stopped watch near the dunes, the sand turned toward it."
        ),
        notification=(
            "High-Water Ledger found: Fishermen wrote of a guardian beneath "
            "the shoreline."
        ),
        location_id="forgotten_cove",
        rect=(2110, 1090, 42, 34),
        visual="paper",
    ),
    HistoricalRecordDefinition(
        id="ruins_watch_report",
        title="Ruins Night Watch",
        text=(
            "A tall shape stood beyond the three-pronged stones. The spyglass "
            "caught it looking back; at dawn its tracks ended at a blank wall. "
            "The report never says what it guarded."
        ),
        notification=(
            "Ruins Night Watch found: The expedition recorded a figure among "
            "the trees."
        ),
        location_id="overgrown_ruins",
        rect=(538, 2405, 42, 34),
        visual="paper",
    ),
    HistoricalRecordDefinition(
        id="sanctum_inscription",
        title="The Binding Covenant",
        text=(
            "Carved behind the stone door: “We stopped the captain's watch "
            "to anchor the tide, and set two wardens—sand and shadow—so the "
            "past would never wash away.”"
        ),
        notification=(
            "The Binding Covenant found: The island's final secret is clear."
        ),
        location_id="sealed_passage",
        rect=(1818, 2375, 46, 34),
        visual="sealed",
    ),
)

STORY_EPILOGUE_PAGES = (
    "With the Expedition Key turned and the Buried Chart beside the Ancient Relic, the island's silence finally breaks.",
    "Years ago, the lost expedition discovered that the island held memories in its tides—and tried to anchor them forever by stopping their captain's watch and sealing this passage.",
    "The Shoreline Guardian and the Shadow Beyond the Stones were never mindless beasts; they were wardens bound to keep treasure hunters from unmaking the seal.",
    "Now the passage stands open, and the island's past belongs to the living again. You are free to keep exploring the shore—its secrets are yours.",
)

HISTORICAL_RECORDS_BY_ID = {
    record.id: record for record in HISTORICAL_RECORDS
}

MONSTER_LORE_ENTRIES = (
    MonsterLoreDefinition(
        id="sand_snake",
        title="The Shoreline Guardian",
        description=(
            "Fishermen traced a moving ridge along the high-water line and "
            "called it guardian of something buried near shore. It turned "
            "toward the captain's stopped watch."
        ),
        record_id="shoreline_ledger",
    ),
    MonsterLoreDefinition(
        id="grassland_shadow",
        title="The Shape Beyond the Stones",
        description=(
            "The night watch saw a tall figure beyond the marked stones. The "
            "expedition's spyglass faced it; by dawn, its tracks ended at a "
            "blank wall."
        ),
        record_id="ruins_watch_report",
    ),
)

MONSTER_LORE_BY_ID = {
    entry.id: entry for entry in MONSTER_LORE_ENTRIES
}
MONSTER_LORE_BY_RECORD_ID = {
    entry.record_id: entry for entry in MONSTER_LORE_ENTRIES
}

STORY_NPCS_BY_ID = {npc.id: npc for npc in STORY_NPCS}


class DialogueSession:
    """Track one NPC conversation or historical-record reading."""

    def __init__(self, speaker, pages):
        if not pages or not all(isinstance(page, str) and page for page in pages):
            raise ValueError("A dialogue session needs at least one text page.")
        self.speaker = speaker
        self.pages = tuple(pages)
        self.page_index = 0
        self.revealed_characters = 0
        self.characters_per_second = 34

    @property
    def text(self):
        return self.pages[self.page_index]

    @property
    def visible_text(self):
        return self.text[: self.revealed_characters]

    @property
    def typing_complete(self):
        return self.revealed_characters >= len(self.text)

    @property
    def page_number(self):
        return self.page_index + 1

    def update(self, delta_time):
        delta_time = max(0.0, delta_time)
        if self.typing_complete:
            return False
        previous = self.revealed_characters
        self.revealed_characters = min(
            len(self.text),
            self.revealed_characters + round(delta_time * self.characters_per_second),
        )
        return self.revealed_characters > previous

    def reveal_all(self):
        self.revealed_characters = len(self.text)

    def advance(self):
        if not self.typing_complete:
            self.reveal_all()
            return True
        if self.page_index + 1 == len(self.pages):
            return False
        self.page_index += 1
        self.revealed_characters = 0
        return True


def npc_dialogue_for(npc_id, journal):
    """Return short, story-progress-aware dialogue without changing progress."""
    if npc_id == "old_fisherman":
        if getattr(journal, "story_resolved", False):
            return (
                "The tide feels lighter tonight, doesn't it? Even the old "
                "watch doesn't pull at the surf the way it used to.",
                "You gave the island back its tomorrow. That's worth more "
                "than every coin in the market.",
            )
        if journal.is_milestone_complete("truth"):
            return (
                "I thought the tide had taken every trace of them. Maybe it "
                "was carrying their story back to shore.",
                "Some histories are better found slowly. The island has waited "
                "long enough.",
            )
        if journal.has_monster_lore("sand_snake"):
            if journal.is_milestone_complete("secret"):
                return (
                    "That ledger was right about the sand turning toward the "
                    "captain's watch. The sextant's bearing points inland, "
                    "but the ridge still circles the old coast-marker.",
                    "I would not dig where it keeps watch. Whatever lies below "
                    "has had a long time to be guarded.",
                )
            if journal.is_milestone_complete("expedition"):
                return (
                    "The high-water ledger calls it a guardian. I once saw "
                    "the ridge turn toward the captain's stopped watch.",
                    "It never crossed the tide line. I don't think the sea "
                    "is what it fears.",
                )
            return (
                "You found the tide ledger. The fishermen called the moving "
                "ridge a guardian, though no one knew what it guarded.",
                "The old note says it turned toward the captain's stopped "
                "watch. Keep that strange thing covered after dark.",
            )
        if journal.is_milestone_complete("secret"):
            return (
                "Those coordinates point somewhere no sailor would chart by "
                "accident.",
                "If that passage opens, listen before you step through.",
            )
        if journal.is_milestone_complete("expedition"):
            return (
                "I saw the expedition watching the cliffs long after sunset.",
                "They said the marks up there shifted when the tide turned.",
            )
        if journal.is_milestone_complete("arrival"):
            return (
                "I remember the captain's stopped watch. He kept asking what "
                "time the tide would turn.",
                "That watch stopped before the ship reached these waters.",
            )
        return (
            "I know every bend in this coast, but some nights the current "
            "comes in against the wind.",
            "A missing expedition? Long ago. The island keeps its own counsel.",
        )

    if npc_id == "traveling_collector":
        if getattr(journal, "story_resolved", False):
            return (
                "You actually opened the Sealed Passage and lived to tell it! "
                "I've never seen an artifact tie a whole island together.",
                "Keep the shore's stories safe, friend—I'll be telling this one "
                "at every port.",
            )
        if journal.has_found_artifact(20):
            return (
                "That map names a place the official charts pretend never "
                "existed.",
                "I collect rare things. You seem to be collecting questions.",
            )
        if journal.has_found_artifact(15):
            return (
                "A sextant with impossible coordinates? That is not a flaw "
                "in the instrument.",
                "Someone wanted that bearing remembered—and hidden.",
            )
        if journal.has_found_artifact(10):
            return (
                "Those scratches on the spyglass are deliberate. Someone "
                "used it to track a regular path.",
                "I would look where the old settlement meets the grass.",
            )
        if journal.has_found_artifact(6):
            return (
                "The bottle's warning sounds like fear, not superstition.",
                "People who write “stay away” usually saw something first.",
            )
        if journal.has_found_artifact(12):
            return (
                "A captain's watch stopped at the same odd hour? Curious.",
                "Keep it. An object like that belongs in a collection, not a "
                "coin purse.",
            )
        return (
            "I travel wherever the unusual turns up. This island has more "
            "questions than souvenirs.",
            "If you find an artifact, look closely. Scratches can be a map.",
        )

    if npc_id == "ruins_researcher":
        if getattr(journal, "story_resolved", False):
            return (
                "The Binding Covenant answers every question my notebook left "
                "blank. The expedition didn't vanish—they anchored the coast.",
                "Thank you for seeing this through. The ruins finally make sense.",
            )
        if journal.has_monster_lore("grassland_shadow"):
            if journal.is_milestone_complete("secret"):
                return (
                    "The night report says the shape withdrew when the "
                    "spyglass faced it. That is observation, not proof.",
                    "The marked stones and the sealed passage share a pattern. "
                    "I still cannot say what the Shadow guards.",
                )
            return (
                "You found the night watch report. It describes a tall figure "
                "past the marked stones, watching the expedition.",
                "The spyglass may have made it retreat—or it may have wanted "
                "the explorers to follow.",
            )
        if journal.is_milestone_complete("secret"):
            return (
                "The sextant's bearing matches the marks beneath this stone.",
                "The sealed record is incomplete. I won't pretend to know "
                "what lies beyond it.",
            )
        if journal.is_milestone_complete("expedition"):
            return (
                "The three-pronged mark appears on every older foundation.",
                "The expedition noticed it too. Their notebook may tell us "
                "what they thought it meant.",
            )
        return (
            "These stones were old before the expedition arrived.",
            "I can read fragments, not intentions. The difference matters.",
        )

    raise KeyError(f"Unknown story character: {npc_id!r}")
