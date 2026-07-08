"""JSON-based settings repository."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from loguru import logger

from src.domain.interfaces.settings_repository import ISettingsRepository
from src.domain.models.settings import AppSettings, AudioSettings, HotkeyConfig, ProviderSettings


class JsonSettingsRepository(ISettingsRepository):
    """Settings persistence using JSON file.

    Stores application settings in a human-readable JSON file.
    """

    def __init__(self, settings_path: str = "data/settings.json") -> None:
        self._path = Path(settings_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._settings: AppSettings | None = None

    def load(self) -> AppSettings:
        """Load settings from JSON file."""
        if self._path.exists():
            try:
                with open(self._path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._settings = self._dict_to_settings(data)
                logger.info(f"Settings loaded from {self._path}")
            except (json.JSONDecodeError, KeyError) as e:
                logger.warning(f"Error loading settings, using defaults: {e}")
                self._settings = AppSettings()
        else:
            self._settings = AppSettings()
            self.save(self._settings)
            logger.info("Created default settings file")

        return self._settings

    def save(self, settings: AppSettings) -> None:
        """Save settings to JSON file."""
        self._settings = settings
        data = asdict(settings)

        with open(self._path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        logger.debug(f"Settings saved to {self._path}")

    def get(self, key: str, default: Any = None) -> Any:
        """Get setting by dot-notation key."""
        if not self._settings:
            self.load()

        parts = key.split(".")
        obj: Any = self._settings

        for part in parts:
            if hasattr(obj, part):
                obj = getattr(obj, part)
            else:
                return default
        return obj

    def set(self, key: str, value: Any) -> None:
        """Set setting by dot-notation key."""
        if not self._settings:
            self.load()

        parts = key.split(".")
        obj = self._settings

        for part in parts[:-1]:
            if hasattr(obj, part):
                obj = getattr(obj, part)
            else:
                return

        if hasattr(obj, parts[-1]):
            setattr(obj, parts[-1], value)
            self.save(self._settings)

    def reset_to_defaults(self) -> AppSettings:
        """Reset to default settings."""
        self._settings = AppSettings()
        self.save(self._settings)
        logger.info("Settings reset to defaults")
        return self._settings

    def _dict_to_settings(self, data: dict) -> AppSettings:
        """Convert dictionary to AppSettings."""
        hotkeys_data = data.get("hotkeys", {})
        audio_data = data.get("audio", {})
        provider_data = data.get("provider", {})

        return AppSettings(
            language=data.get("language", "en"),
            dictation_mode=data.get("dictation_mode", "immediate"),
            auto_paste=data.get("auto_paste", True),
            start_with_windows=data.get("start_with_windows", False),
            minimize_to_tray=data.get("minimize_to_tray", True),
            show_notifications=data.get("show_notifications", True),
            confidence_threshold=data.get("confidence_threshold", 0.6),
            hotkeys=HotkeyConfig(**hotkeys_data) if hotkeys_data else HotkeyConfig(),
            audio=AudioSettings(**audio_data) if audio_data else AudioSettings(),
            provider=ProviderSettings(**provider_data) if provider_data else ProviderSettings(),
        )
