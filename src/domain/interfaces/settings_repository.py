"""Settings repository interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from src.domain.models.settings import AppSettings


class ISettingsRepository(ABC):
    """Abstract interface for settings persistence."""

    @abstractmethod
    def load(self) -> AppSettings:
        """Load settings from storage."""
        ...

    @abstractmethod
    def save(self, settings: AppSettings) -> None:
        """Save settings to storage."""
        ...

    @abstractmethod
    def get(self, key: str, default: Any = None) -> Any:
        """Get a specific setting value by dot-notation key."""
        ...

    @abstractmethod
    def set(self, key: str, value: Any) -> None:
        """Set a specific setting value by dot-notation key."""
        ...

    @abstractmethod
    def reset_to_defaults(self) -> AppSettings:
        """Reset all settings to defaults."""
        ...
