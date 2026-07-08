"""Keyboard service interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable


class IKeyboardService(ABC):
    """Abstract interface for keyboard simulation and hotkeys."""

    @abstractmethod
    def paste(self) -> bool:
        """Simulate paste operation (Ctrl+V).

        Returns:
            True if paste was triggered successfully.
        """
        ...

    @abstractmethod
    def type_text(self, text: str, interval: float = 0.0) -> None:
        """Type text character by character.

        Args:
            text: Text to type.
            interval: Delay between keystrokes in seconds.
        """
        ...

    @abstractmethod
    def register_hotkey(self, keys: str, callback: Callable[[], None]) -> str:
        """Register a global hotkey.

        Args:
            keys: Key combination (e.g., 'ctrl+alt+s').
            callback: Function to call when hotkey is pressed.

        Returns:
            Registration ID for later removal.
        """
        ...

    @abstractmethod
    def unregister_hotkey(self, registration_id: str) -> None:
        """Unregister a previously registered hotkey."""
        ...

    @abstractmethod
    def unregister_all(self) -> None:
        """Unregister all hotkeys."""
        ...
