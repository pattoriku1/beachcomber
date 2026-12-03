"""Cosmetic definitions and the saved character wardrobe."""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Cosmetic:
    item_id: str
    category: str
    name: str
    price: int
    description: str
    color: tuple[int, int, int]
    accent_color: tuple[int, int, int]


COSMETIC_CATEGORIES = (
    ("headwear", "Headwear"),
    ("hairstyle", "Hairstyles"),
    ("outfit", "Outfits"),
    ("backpack", "Backpacks"),
)

COSMETIC_CATALOG = (
    Cosmetic(
        "no_headwear",
        "headwear",
        "No Headwear",
        0,
        "A breezy, bareheaded beach look.",
        (0, 0, 0),
        (0, 0, 0),
    ),
    Cosmetic(
        "straw_sunhat",
        "headwear",
        "Straw Sunhat",
        0,
        "A sunny hat for long days by the shore.",
        (235, 182, 83),
        (255, 226, 146),
    ),
    Cosmetic(
        "sailor_cap",
        "headwear",
        "Sailor Cap",
        65,
        "A neat cap with a bright ocean-blue brim.",
        (238, 241, 225),
        (57, 156, 190),
    ),
    Cosmetic(
        "flower_crown",
        "headwear",
        "Flower Crown",
        90,
        "Tiny beach flowers tucked into a leafy crown.",
        (74, 145, 105),
        (245, 139, 137),
    ),
    Cosmetic(
        "shell_barrette",
        "headwear",
        "Shell Barrette",
        55,
        "A little pearly shell clip for windblown hair.",
        (239, 218, 180),
        (255, 245, 211),
    ),
    Cosmetic(
        "beach_waves",
        "hairstyle",
        "Beach Waves",
        0,
        "Soft, tousled hair warmed by the sun.",
        (104, 67, 45),
        (156, 105, 66),
    ),
    Cosmetic(
        "braids",
        "hairstyle",
        "Beach Braids",
        0,
        "Two tidy braids ready for exploring.",
        (88, 55, 42),
        (174, 116, 68),
    ),
    Cosmetic(
        "curly_bob",
        "hairstyle",
        "Curly Bob",
        65,
        "Bouncy curls with a playful shape.",
        (91, 56, 42),
        (181, 111, 62),
    ),
    Cosmetic(
        "high_ponytail",
        "hairstyle",
        "High Ponytail",
        80,
        "A high ponytail that stays out of the way.",
        (116, 68, 42),
        (196, 128, 69),
    ),
    Cosmetic(
        "sunny_curls",
        "hairstyle",
        "Sunny Curls",
        95,
        "A cloud of golden curls.",
        (177, 115, 49),
        (226, 169, 80),
    ),
    Cosmetic(
        "beach_tee",
        "outfit",
        "Beach Tee",
        0,
        "A comfy coral tee and classic beach shorts.",
        (207, 89, 73),
        (255, 177, 133),
    ),
    Cosmetic(
        "sailor_stripes",
        "outfit",
        "Sailor Stripes",
        0,
        "A breezy blue-and-cream striped top.",
        (57, 142, 169),
        (246, 235, 203),
    ),
    Cosmetic(
        "coral_dress",
        "outfit",
        "Coral Dress",
        110,
        "A bright coral outfit with a swishy hem.",
        (220, 105, 105),
        (255, 196, 160),
    ),
    Cosmetic(
        "sunset_hoodie",
        "outfit",
        "Sunset Hoodie",
        125,
        "A cozy hoodie in warm sunset colors.",
        (222, 130, 77),
        (247, 185, 108),
    ),
    Cosmetic(
        "tidepool_overalls",
        "outfit",
        "Tidepool Overalls",
        150,
        "Sturdy teal overalls with a little front pocket.",
        (64, 139, 131),
        (227, 185, 112),
    ),
    Cosmetic(
        "no_backpack",
        "backpack",
        "No Backpack",
        0,
        "Travel light with nothing on your back.",
        (0, 0, 0),
        (0, 0, 0),
    ),
    Cosmetic(
        "shell_satchel",
        "backpack",
        "Shell Satchel",
        0,
        "A small sandy satchel for beach finds.",
        (185, 126, 78),
        (238, 205, 143),
    ),
    Cosmetic(
        "turtle_pack",
        "backpack",
        "Turtle Pack",
        100,
        "A friendly green pack with a shell pattern.",
        (69, 139, 99),
        (157, 195, 115),
    ),
    Cosmetic(
        "starfish_pack",
        "backpack",
        "Starfish Pack",
        110,
        "A sunny orange pack with a starfish badge.",
        (218, 130, 69),
        (246, 195, 103),
    ),
    Cosmetic(
        "driftwood_pack",
        "backpack",
        "Driftwood Pack",
        135,
        "A sturdy little pack in driftwood browns.",
        (125, 91, 66),
        (190, 151, 105),
    ),
)

COSMETICS_BY_ID = {item.item_id: item for item in COSMETIC_CATALOG}
COSMETICS_BY_CATEGORY = {
    category: tuple(
        item for item in COSMETIC_CATALOG if item.category == category
    )
    for category, _ in COSMETIC_CATEGORIES
}
STARTER_COSMETIC_IDS = {
    item.item_id for item in COSMETIC_CATALOG if item.price == 0
}
DEFAULT_EQUIPPED = {
    "headwear": "no_headwear",
    "hairstyle": "beach_waves",
    "outfit": "beach_tee",
    "backpack": "no_backpack",
}


class CosmeticWardrobe:
    """Track owned and equipped cosmetics, saving changes locally."""

    def __init__(self, save_path=None):
        project_folder = Path(__file__).resolve().parent.parent
        self.save_path = (
            Path(save_path)
            if save_path is not None
            else project_folder / "data" / "cosmetics.json"
        )
        self.owned = set(STARTER_COSMETIC_IDS)
        self.equipped = DEFAULT_EQUIPPED.copy()
        self._load()

    def owns(self, item_id):
        return item_id in self.owned

    def purchase_or_equip(self, item_id, progression):
        """Buy a locked cosmetic or equip it when already owned."""
        item = COSMETICS_BY_ID[item_id]
        if item_id in self.owned:
            if self.equipped[item.category] == item_id:
                return "already_equipped"
            self.equipped[item.category] = item_id
            self.save()
            return "equipped"

        if not progression.spend_coins(item.price):
            return "insufficient_coins"

        self.owned.add(item_id)
        self.equipped[item.category] = item_id
        self.save()
        return "purchased"

    def unequip(self, category):
        """Return a category to its free starting appearance."""
        self.equipped[category] = DEFAULT_EQUIPPED[category]
        self.save()

    def reset(self):
        """Restore the starting wardrobe and owned starter cosmetics."""
        self.owned = set(STARTER_COSMETIC_IDS)
        self.equipped = DEFAULT_EQUIPPED.copy()
        self.save()

    def save(self):
        save_data = {
            "version": 1,
            "owned": sorted(self.owned),
            "equipped": self.equipped,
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
        if not self.save_path.exists():
            return

        save_data = json.loads(self.save_path.read_text(encoding="utf-8"))
        if (
            not isinstance(save_data, dict)
            or type(save_data.get("version")) is not int
            or save_data["version"] != 1
            or not isinstance(save_data.get("owned"), list)
            or not isinstance(save_data.get("equipped"), dict)
        ):
            raise ValueError("The cosmetics save file has an invalid format.")

        saved_owned = set(save_data["owned"])
        if not saved_owned.issubset(COSMETICS_BY_ID):
            raise ValueError("The cosmetics save file contains an unknown item.")
        self.owned.update(saved_owned)

        for category, item_id in save_data["equipped"].items():
            if category not in DEFAULT_EQUIPPED or item_id not in COSMETICS_BY_ID:
                raise ValueError("The cosmetics save file has an invalid outfit.")
            if COSMETICS_BY_ID[item_id].category != category:
                raise ValueError("A cosmetic is saved in the wrong category.")
            if item_id not in self.owned:
                raise ValueError("An equipped cosmetic is not owned.")
            self.equipped[category] = item_id
