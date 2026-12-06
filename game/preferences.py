"""Persist audio preferences between game runs."""

import json
from pathlib import Path

from game import settings
from game.input_manager import (
    default_key_bindings,
    deserialize_key_bindings,
    normalize_key_bindings,
    serialize_key_bindings,
)
from game.mobile_controls import (
    default_mobile_control_settings,
    normalize_mobile_control_settings,
)


class GamePreferences:
    """Load, validate, and save audio and control preferences."""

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
        self.key_bindings = default_key_bindings()
        self.key_bindings_invalid = False
        self.mobile_control_settings = default_mobile_control_settings()
        self.mobile_control_settings_invalid = False
        self._load()

    def save(self):
        self.mobile_control_settings = normalize_mobile_control_settings(
            self.mobile_control_settings
        )
        save_data = {
            "version": 1,
            "master_volume": self.master_volume,
            "sfx_volume": self.sfx_volume,
            "ambient_volume": self.ambient_volume,
            "monster_volume": self.monster_volume,
            "muted": self.muted,
            "key_bindings": serialize_key_bindings(self.key_bindings),
            "mobile_controls": self.mobile_control_settings,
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
        self.key_bindings_invalid = False
        self.mobile_control_settings_invalid = False

    def set_key_bindings(self, key_bindings):
        """Set validated keyboard bindings for the application input manager."""
        self.key_bindings = normalize_key_bindings(key_bindings)
        self.key_bindings_invalid = False

    def restore_default_key_bindings(self):
        """Restore and persist the original keyboard controls."""
        self.key_bindings = default_key_bindings()
        self.save()

    def set_mobile_control_settings(self, control_settings):
        """Set validated mobile control size, opacity, and layout preferences."""
        self.mobile_control_settings = normalize_mobile_control_settings(
            control_settings
        )
        self.mobile_control_settings_invalid = False

    def restore_default_mobile_control_layout(self):
        """Reset mobile control sizes and positions without changing opacity."""
        defaults = default_mobile_control_settings()
        defaults["opacity"] = self.mobile_control_settings["opacity"]
        self.set_mobile_control_settings(defaults)
        self.save()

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
        if "key_bindings" in save_data:
            try:
                self.key_bindings = deserialize_key_bindings(
                    save_data["key_bindings"]
                )
            except ValueError:
                self.key_bindings = default_key_bindings()
                self.key_bindings_invalid = True
        if "mobile_controls" in save_data:
            try:
                self.mobile_control_settings = normalize_mobile_control_settings(
                    save_data["mobile_controls"]
                )
            except ValueError:
                self.mobile_control_settings = default_mobile_control_settings()
                self.mobile_control_settings_invalid = True
