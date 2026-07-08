"""Hotkey management service."""
from __future__ import annotations

import asyncio
from typing import Callable

from loguru import logger

from src.domain.interfaces.keyboard_service import IKeyboardService
from src.domain.models.settings import HotkeyConfig


class HotkeyService:
    """Manages global hotkeys for controlling dictation.

    Registers system-wide hotkeys that work in any application.
    """

    def __init__(self, keyboard: IKeyboardService) -> None:
        self._keyboard = keyboard
        self._registrations: list[str] = []
        self._callbacks: dict[str, Callable] = {}

    def register_all(
        self,
        config: HotkeyConfig,
        on_start: Callable,
        on_stop: Callable,
        on_pause: Callable,
        on_resume: Callable,
        on_toggle_mode: Callable | None = None,
    ) -> None:
        """Register all hotkeys from configuration.

        Args:
            config: Hotkey configuration with key combinations.
            on_start: Called when start hotkey is pressed.
            on_stop: Called when stop hotkey is pressed.
            on_pause: Called when pause hotkey is pressed.
            on_resume: Called when resume hotkey is pressed.
            on_toggle_mode: Called when toggle mode hotkey is pressed.
        """
        self.unregister_all()

        hotkey_map = {
            config.start_listening: on_start,
            config.stop_listening: on_stop,
            config.pause_listening: on_pause,
            config.resume_listening: on_resume,
        }

        if on_toggle_mode and config.toggle_mode:
            hotkey_map[config.toggle_mode] = on_toggle_mode

        for keys, callback in hotkey_map.items():
            if keys:  # Skip empty hotkey strings
                try:
                    reg_id = self._keyboard.register_hotkey(keys, callback)
                    self._registrations.append(reg_id)
                    self._callbacks[keys] = callback
                    logger.info(f"Registered hotkey: {keys}")
                except Exception as e:
                    logger.error(f"Failed to register hotkey '{keys}': {e}")

    def unregister_all(self) -> None:
        """Unregister all hotkeys."""
        for reg_id in self._registrations:
            self._keyboard.unregister_hotkey(reg_id)
        self._registrations.clear()
        self._callbacks.clear()
        logger.info("All hotkeys unregistered")

    def update_hotkey(self, action: str, new_keys: str, callback: Callable) -> bool:
        """Update a single hotkey binding.

        Args:
            action: Action name (e.g., 'start_listening').
            new_keys: New key combination.
            callback: Callback function.

        Returns:
            True if successful.
        """
        try:
            reg_id = self._keyboard.register_hotkey(new_keys, callback)
            self._registrations.append(reg_id)
            self._callbacks[new_keys] = callback
            return True
        except Exception as e:
            logger.error(f"Failed to update hotkey for {action}: {e}")
            return False
