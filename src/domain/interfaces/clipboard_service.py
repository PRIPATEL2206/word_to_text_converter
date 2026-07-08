"""Clipboard service interface."""
from __future__ import annotations

from abc import ABC, abstractmethod


class IClipboardService(ABC):
    """Abstract interface for clipboard operations."""

    @abstractmethod
    def copy_text(self, text: str) -> bool:
        """Copy text to system clipboard.

        Args:
            text: Text to copy.

        Returns:
            True if successful.
        """
        ...

    @abstractmethod
    def get_text(self) -> str | None:
        """Get current clipboard text content.

        Returns:
            Clipboard text or None if empty/non-text.
        """
        ...

    @abstractmethod
    def clear(self) -> None:
        """Clear clipboard contents."""
        ...

    @abstractmethod
    def has_text(self) -> bool:
        """Check if clipboard contains text."""
        ...
