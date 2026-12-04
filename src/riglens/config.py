"""Configuration stored in an INI file compatible with the observed key set."""

from __future__ import annotations

import configparser
import os
from pathlib import Path

SECTION = "RigLens"
DEFAULTS: dict[str, str] = {
    "VERSION": "0.1.0",
    "USE_ACPI": "1",
    "USE_SMBUS": "0",
    "USE_SMART": "1",
    "USE_LHM": "1",
    "USE_HWINFO": "1",
    "USE_LHMLIB": "1",
    "LHM_DLL": "",
    "USE_DISPLAY": "1",
    "USE_USBXPRESS": "0",
    "UPDATES": "0",
    "MINIMIZE_TO_TRAY": "1",
    "AUTOSTART": "0",
    "ASK_ELEVATE": "1",
    "DARKTHEME": "1",
    "TEMP_UNIT": "0",
    "LANGUAGE": "pt",
    "INTERVAL_MS": "1000",
    "UPDATE_URL": "",
}


def default_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "riglens" / "riglens.ini"


class Config:
    """Thin typed view over the INI file."""

    def __init__(self, path: str | os.PathLike[str] | None = None) -> None:
        self.path = Path(path) if path else default_path()
        self._cp = configparser.ConfigParser()
        self.load()

    # ------------------------------------------------------------------ io
    def load(self) -> None:
        self._cp.clear()
        if self.path.is_file():
            self._cp.read(self.path, encoding="utf-8")
        if not self._cp.has_section(SECTION):
            self._cp.add_section(SECTION)
        for key, value in DEFAULTS.items():
            if not self._cp.has_option(SECTION, key):
                self._cp.set(SECTION, key, value)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as fh:
            self._cp.write(fh)

    # -------------------------------------------------------------- getters
    def get_str(self, key: str) -> str:
        return self._cp.get(SECTION, key, fallback="")

    def get_int(self, key: str) -> int:
        try:
            return int(self.get_str(key))
        except ValueError:
            return int(DEFAULTS.get(key, "0"))

    def get_bool(self, key: str) -> bool:
        return self.get_int(key) != 0

    def set(self, key: str, value: str | int | bool) -> None:
        if isinstance(value, bool):
            value = 1 if value else 0
        self._cp.set(SECTION, key, str(value))

    # ----------------------------------------------------------- properties
    @property
    def interval_ms(self) -> int:
        return max(200, self.get_int("INTERVAL_MS"))

    @property
    def temp_unit(self) -> int:
        return 1 if self.get_int("TEMP_UNIT") else 0

    @property
    def language(self) -> str:
        return self.get_str("LANGUAGE") or "pt"

    @property
    def minimize_to_tray(self) -> bool:
        return self.get_bool("MINIMIZE_TO_TRAY")

    @property
    def autostart(self) -> bool:
        return self.get_bool("AUTOSTART")

    @property
    def ask_elevate(self) -> bool:
        return self.get_bool("ASK_ELEVATE")

    @property
    def dark_theme(self) -> bool:
        return self.get_bool("DARKTHEME")

    @property
    def use_acpi(self) -> bool:
        return self.get_bool("USE_ACPI")

    @property
    def use_smbus(self) -> bool:
        return self.get_bool("USE_SMBUS")

    @property
    def use_smart(self) -> bool:
        return self.get_bool("USE_SMART")

    @property
    def use_lhm(self) -> bool:
        return self.get_bool("USE_LHM")

    @property
    def use_lhmlib(self) -> bool:
        return self.get_bool("USE_LHMLIB")

    @property
    def use_hwinfo(self) -> bool:
        return self.get_bool("USE_HWINFO")

    @property
    def use_display(self) -> bool:
        return self.get_bool("USE_DISPLAY")

    @property
    def updates_at_startup(self) -> bool:
        return self.get_bool("UPDATES")
