"""Persist audio preferences between game runs."""

import json
from pathlib import Path

from game import settings


class GamePreferences:
    """Load, validate, and save the user's audio preferences."""

    def __init__(self, save_path=None):
        project_folder = Path(__file__).resolve().parent.parent
        self.save_path = (
            Path(save_path)
            if save_path is not None
            else project_folder / "data" / "settings.json"
        )
        self.master_volume = settings.DEFAULT_MASTER_VOLUME
        self.sfx_volume = settings.DEFAULT_SFX_VOLUME
        self.ambient_volume = settings.DEFAULT_AMBIENT_VOLUME
        self.monster_volume = settings.DEFAULT_MONSTER_VOLUME
        self.muted = False
        self._load()

    def save(self):
        save_data = {
            "version": 1,
            "master_volume": self.master_volume,
            "sfx_volume": self.sfx_volume,
            "ambient_volume": self.ambient_volume,
            "monster_volume": self.monster_volume,
            "muted": self.muted,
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
        ):
            raise ValueError("The settings save file has an invalid format.")

        master_volume = save_data.get("master_volume")
        sfx_volume = save_data.get("sfx_volume")
        ambient_volume = save_data.get(
            "ambient_volume",
            settings.DEFAULT_AMBIENT_VOLUME,
        )
        monster_volume = save_data.get(
            "monster_volume",
            settings.DEFAULT_MONSTER_VOLUME,
        )
        muted = save_data.get("muted")
        numeric_values = (
            master_volume,
            sfx_volume,
            ambient_volume,
            monster_volume,
        )
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            for value in numeric_values
        ):
            raise ValueError("The settings save file contains invalid levels.")
        if any(not 0 <= value <= 1 for value in numeric_values):
            raise ValueError("The saved audio volume is outside its valid range.")
        if type(muted) is not bool:
            raise ValueError("The saved mute option must be true or false.")

        self.master_volume = float(master_volume)
        self.sfx_volume = float(sfx_volume)
        self.ambient_volume = float(ambient_volume)
        self.monster_volume = float(monster_volume)
        self.muted = muted
