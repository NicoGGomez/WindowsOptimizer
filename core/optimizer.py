import winreg
import json
import os

from pathlib import Path
from core.windows_settings import WindowsSettings

class Optimizer:

    def __init__(self):
        self.settings = WindowsSettings()

        app_data = Path(os.getenv("APPDATA", str(Path.home())))
        self.backup_dir = app_data / "WindowsOptimizer"
        self.backup_file = self.backup_dir / "backup.json"

        self.registry_values = [
            (self.settings.ACCESSIBILITY_DESKTOP_KEY,
             self.settings.USER_PREFERENCES_MASK),
            (self.settings.DESKTOP_KEY, "MinAnimate"),
            (self.settings.EXPLORER_KEY, "TaskbarAnimations"),
            (self.settings.PERSONALIZE_KEY, "EnableTransparency"),
            (self.settings.VISUAL_EFFECTS_KEY, "VisualFXSetting"),
        ]

    def get_state(self):
        return self.settings.get_state()

    def _read_backup_entry(self, key_path, value_name):
        entry = {"key": key_path, "name": value_name, "exists": False}
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                key_path,
                0,
                winreg.KEY_READ,
            ) as key:
                value, value_type = winreg.QueryValueEx(key, value_name)
                if isinstance(value, (bytes, bytearray)):
                    entry["value"] = bytes(value).hex()
                    entry["encoding"] = "hex"
                else:
                    entry["value"] = value
                entry["exists"] = True
                entry["type"] = value_type
        except FileNotFoundError:
            pass
        return entry

    def create_backup(self):
        backup = [
            self._read_backup_entry(key_path, value_name)
            for key_path, value_name in self.registry_values
        ]
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        with self.backup_file.open("w", encoding="utf-8") as file:
            json.dump(backup, file, indent=4)

    def _ensure_backup(self):
        if not self.backup_file.exists():
            self.create_backup()
            return

        # Keep an older backup intact, but add newly managed values (notably
        # UserPreferencesMask) if the backup predates this version.
        with self.backup_file.open("r", encoding="utf-8") as file:
            backup = json.load(file)
        existing = {(item["key"], item["name"]) for item in backup}
        changed = False
        for key_path, value_name in self.registry_values:
            if (key_path, value_name) not in existing:
                backup.append(self._read_backup_entry(key_path, value_name))
                changed = True
        if changed:
            with self.backup_file.open("w", encoding="utf-8") as file:
                json.dump(backup, file, indent=4)

    def apply(self, animations, transparency):
        self._ensure_backup()
        self.settings.set_animations(animations)
        self.settings.set_transparency(transparency)

    def restore(self):
        if not self.backup_file.exists():
            raise FileNotFoundError("No existe una copia de seguridad.")

        with self.backup_file.open("r", encoding="utf-8") as file:
            backup = json.load(file)

        changed_keys = set()
        
        for entry in backup:
            key_path = entry["key"]
            value_name = entry["name"]
            changed_keys.add(key_path)

            if entry["exists"]:
                value = entry["value"]
                if entry.get("encoding") == "hex":
                    value = bytes.fromhex(value)
                self.settings.write_value(
                    key_path,
                    value_name,
                    value,
                    entry["type"],
                )
            else:
                try:
                    with winreg.OpenKey(
                        winreg.HKEY_CURRENT_USER,
                        key_path,
                        0,
                        winreg.KEY_SET_VALUE,
                    ) as key:
                        winreg.DeleteValue(key, value_name)
                except FileNotFoundError:
                    pass

        # Notify each affected area only after all original values are restored.
        for key_path in sorted(changed_keys):
            self.settings.notify_windows(key_path)

        self.settings.notify_windows("WindowMetrics")
        self.settings.notify_windows("ImmersiveColorSet")

        self.backup_file.unlink()
