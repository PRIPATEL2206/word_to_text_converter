"""Windows keyboard service implementation."""
from __future__ import annotations

import time
import uuid
from typing import Callable

import keyboard
from loguru import logger

from src.domain.interfaces.keyboard_service import IKeyboardService


class WindowsKeyboardService(IKeyboardService):
    """Keyboard service using the keyboard library.

    Provides global hotkey registration and keyboard simulation
    for paste operations across all Windows applications.
    """

    def __init__(self, paste_delay: float = 0.05) -> None:
        self._paste_delay = paste_delay
        self._hotkeys: dict[str, str] = {}  # registration_id -> keys
        self._callbacks: dict[str, Callable[[], None]] = {}

    def paste(self) -> bool:
        """Simulate Ctrl+V paste operation."""
        try:
            # Small delay to ensure clipboard is ready
            time.sleep(self._paste_delay)
            keyboard.send("ctrl+v")
            logger.debug("Paste command sent (Ctrl+V)")
            return True
        except Exception as e:
            logger.error(f"Failed to simulate paste: {e}")
            return False

    def type_text(self, text: str, interval: float = 0.0) -> None:
        """Type text character by character.

        Useful as fallback when paste doesn't work in certain apps.
        """
        try:
            keyboard.write(text, delay=interval)
            logger.debug(f"Typed text: {text[:30]}...")
        except Exception as e:
            logger.error(f"Failed to type text: {e}")

    def register_hotkey(self, keys: str, callback: Callable[[], None]) -> str:
        """Register a global hotkey."""
        registration_id = str(uuid.uuid4())[:8]

        try:
            keyboard.add_hotkey(keys, callback, suppress=True)
            self._hotkeys[registration_id] = keys
            self._callbacks[registration_id] = callback
            logger.info(f"Registered hotkey: {keys} (ID: {registration_id})")
            return registration_id
        except Exception as e:
            logger.error(f"Failed to register hotkey '{keys}': {e}")
            raise

    def unregister_hotkey(self, registration_id: str) -> None:
        """Unregister a hotkey by registration ID."""
        keys = self._hotkeys.pop(registration_id, None)
        self._callbacks.pop(registration_id, None)

        if keys:
            try:
                keyboard.remove_hotkey(keys)
                logger.info(f"Unregistered hotkey: {keys}")
            except Exception as e:
                logger.warning(f"Error unregistering hotkey '{keys}': {e}")

    def unregister_all(self) -> None:
        """Unregister all hotkeys."""
        for reg_id in list(self._hotkeys.keys()):
            self.unregister_hotkey(reg_id)
        keyboard.unhook_all_hotkeys()
        logger.info("All hotkeys unregistered")
