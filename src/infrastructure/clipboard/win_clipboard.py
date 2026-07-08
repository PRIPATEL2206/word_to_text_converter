"""Windows clipboard service implementation."""
from __future__ import annotations

import time
from loguru import logger

from src.domain.interfaces.clipboard_service import IClipboardService


class WindowsClipboardService(IClipboardService):
    """Clipboard service using Windows API via pyperclip.

    Handles clipboard operations with retry logic for
    cases where clipboard is locked by another application.
    """

    def __init__(self, max_retries: int = 3, retry_delay: float = 0.1) -> None:
        self._max_retries = max_retries
        self._retry_delay = retry_delay
        self._last_content: str = ""

    def copy_text(self, text: str) -> bool:
        """Copy text to clipboard with retry logic."""
        import pyperclip

        for attempt in range(self._max_retries):
            try:
                pyperclip.copy(text)
                self._last_content = text
                logger.debug(f"Copied to clipboard: {text[:50]}...")
                return True
            except Exception as e:
                if attempt < self._max_retries - 1:
                    logger.warning(
                        f"Clipboard copy attempt {attempt + 1} failed: {e}, retrying..."
                    )
                    time.sleep(self._retry_delay)
                else:
                    logger.error(f"Failed to copy to clipboard after {self._max_retries} attempts: {e}")
                    return False
        return False

    def get_text(self) -> str | None:
        """Get clipboard text content."""
        import pyperclip

        try:
            text = pyperclip.paste()
            return text if text else None
        except Exception as e:
            logger.error(f"Failed to get clipboard text: {e}")
            return None

    def clear(self) -> None:
        """Clear clipboard."""
        import pyperclip

        try:
            pyperclip.copy("")
            self._last_content = ""
        except Exception as e:
            logger.error(f"Failed to clear clipboard: {e}")

    def has_text(self) -> bool:
        """Check if clipboard has text."""
        text = self.get_text()
        return text is not None and len(text) > 0
