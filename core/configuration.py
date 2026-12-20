from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


DEFAULTS: dict[str, Any] = {
    "main_dir": "",
    "threads": 16,
    "splits": 16,
    "fragments": 8,
    "proxy": "",
    "cookies": "",
    "cookies_browser": "firefox",
    "impersonate": "chrome",
    "rate": "",
    "force_ipv4": False,
    "sleep": 0,
    "compat": True,
    "subs": False,
    "metadata": True,
    "thumbnail": True,
    "chapters": True,
    "sponsorblock": False,
    "archive": False,
    "auto_open": True,
    "notify": True,
    "auto_update": True,
    "update_channel": "stable",
    "language": "EN",
    "existing_file": "overwrite",
}


class ConfigError(ValueError):
    pass


class Config:
    def __init__(self, path: Path | None = None) -> None:
        if path is not None:
            self.path = path
        elif "XDG_CONFIG_HOME" in __import__("os").environ:
            self.path = Path(__import__("os").environ["XDG_CONFIG_HOME"]) / "alif" / "config.json"
        else:
            self.path = Path.home() / ".config" / "alif" / "config.json"

        self.data = deepcopy(DEFAULTS)
        self.warnings: list[str] = []
        if not self.data["main_dir"]:
            self.data["main_dir"] = str(Path.home() / "Downloads" / "ALIF")
        self.load()

    def load(self) -> None:
        if not self.path.is_file():
            return
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                raise ConfigError("configuration root must be a JSON object")
            self.data.update(loaded)
            self.validate()
        except json.JSONDecodeError as exc:
            backup = self.path.with_suffix(".json.bak")
            try:
                backup.write_text(self.path.read_text(encoding="utf-8"), encoding="utf-8")
            except OSError:
                backup = None
            self.data = deepcopy(DEFAULTS)
            if not self.data["main_dir"]:
                self.data["main_dir"] = str(Path.home() / "Downloads" / "ALIF")
            suffix = f" Backup saved to {backup}." if backup else " Could not create a backup."
            self.warnings.append(f"Invalid JSON configuration; defaults loaded.{suffix}")
        except OSError as exc:
            raise ConfigError(str(exc)) from exc

    def validate(self) -> None:
        integer_fields = ("threads", "splits", "fragments", "sleep")
        ranges = {
            "threads": (1, 16),
            "splits": (1, 64),
            "fragments": (1, 32),
            "sleep": (0, 60),
        }
        for field in integer_fields:
            value = self.data[field]
            if not isinstance(value, int) or isinstance(value, bool):
                raise ConfigError(f"{field} must be an integer")
            low, high = ranges[field]
            if not low <= value <= high:
                raise ConfigError(f"{field} must be between {low} and {high}")

        for field in (
            "proxy", "cookies", "cookies_browser", "impersonate", "rate",
            "update_channel", "language", "main_dir",
        ):
            if not isinstance(self.data[field], str):
                raise ConfigError(f"{field} must be a string")

        for field in (
            "force_ipv4", "compat", "subs", "metadata", "thumbnail",
            "chapters", "sponsorblock", "archive", "auto_open",
            "notify", "auto_update",
        ):
            if not isinstance(self.data[field], bool):
                raise ConfigError(f"{field} must be true or false")

        if self.data["language"] not in ("EN", "BN"):
            raise ConfigError("language must be EN or BN")
        if self.data["cookies_browser"] not in (
            "chrome", "chromium", "firefox", "edge", "brave", "opera", "vivaldi",
        ):
            raise ConfigError("cookies_browser must name a supported browser")
        if self.data["update_channel"] not in ("stable", "nightly", "master"):
            raise ConfigError("update_channel must be stable, nightly, or master")
        if self.data["existing_file"] not in ("overwrite", "skip", "rename"):
            raise ConfigError("existing_file must be overwrite, skip, or rename")

    def save(self) -> None:
        self.validate()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        temporary.replace(self.path)

    def directory(self, name: str) -> Path:
        path = Path(self.data["main_dir"]).expanduser().resolve()
        output = path / name
        output.mkdir(parents=True, exist_ok=True)
        return output
