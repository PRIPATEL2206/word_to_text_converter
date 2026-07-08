"""Application controller - main orchestrator."""
from __future__ import annotations

import asyncio
from typing import Callable

from loguru import logger

from src.application.services.dictation_service import DictationService
from src.application.services.hotkey_service import HotkeyService
from src.domain.events.event_bus import EventBus, Events
from src.domain.interfaces.settings_repository import ISettingsRepository
from src.domain.models.audio import AudioConfig
from src.domain.models.enums import DictationMode, ListeningState
from src.domain.models.settings import AppSettings


class AppController:
    """Main application controller.

    Coordinates between dictation service, hotkeys, settings,
    and UI layer. Acts as the single entry point for application logic.
    """

    def __init__(
        self,
        dictation: DictationService,
        hotkeys: HotkeyService,
        settings_repo: ISettingsRepository,
        event_bus: EventBus,
    ) -> None:
        self._dictation = dictation
        self._hotkeys = hotkeys
        self._settings_repo = settings_repo
        self._event_bus = event_bus
        self._settings: AppSettings | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    async def initialize(self) -> None:
        """Initialize application."""
        # Load settings
        self._settings = self._settings_repo.load()
        self._loop = asyncio.get_event_loop()

        # Set dictation mode from settings
        mode_map = {
            "immediate": DictationMode.IMMEDIATE,
            "clipboard_only": DictationMode.CLIPBOARD_ONLY,
            "preview": DictationMode.PREVIEW,
        }
        mode = mode_map.get(self._settings.dictation_mode, DictationMode.IMMEDIATE)
        self._dictation.set_mode(mode)

        # Register hotkeys
        self._register_hotkeys()

        self._event_bus.publish_sync(Events.APP_STARTED)
        logger.info("Application initialized")

    async def shutdown(self) -> None:
        """Shutdown application gracefully."""
        logger.info("Shutting down application...")

        # Stop dictation if running
        if self._dictation.state != ListeningState.IDLE:
            await self._dictation.stop()

        # Unregister hotkeys
        self._hotkeys.unregister_all()

        self._event_bus.publish_sync(Events.APP_SHUTDOWN)
        logger.info("Application shut down")

    def start_listening(self) -> None:
        """Start listening (hotkey callback - sync wrapper)."""
        if self._loop:
            asyncio.run_coroutine_threadsafe(
                self._dictation.start(self._get_audio_config()),
                self._loop,
            )

    def stop_listening(self) -> None:
        """Stop listening (hotkey callback)."""
        if self._loop:
            asyncio.run_coroutine_threadsafe(self._dictation.stop(), self._loop)

    def pause_listening(self) -> None:
        """Pause listening (hotkey callback)."""
        if self._loop:
            asyncio.run_coroutine_threadsafe(self._dictation.pause(), self._loop)

    def resume_listening(self) -> None:
        """Resume listening (hotkey callback)."""
        if self._loop:
            asyncio.run_coroutine_threadsafe(self._dictation.resume(), self._loop)

    def toggle_mode(self) -> None:
        """Toggle dictation mode (hotkey callback)."""
        if self._loop:
            asyncio.run_coroutine_threadsafe(self._dictation.toggle_mode(), self._loop)

    def update_settings(self, settings: AppSettings) -> None:
        """Update application settings."""
        self._settings = settings
        self._settings_repo.save(settings)

        # Re-register hotkeys with new config
        self._register_hotkeys()

        self._event_bus.publish_sync(Events.SETTINGS_CHANGED)
        logger.info("Settings updated")

    @property
    def dictation_state(self) -> ListeningState:
        """Current dictation state."""
        return self._dictation.state

    @property
    def dictation_mode(self) -> DictationMode:
        """Current dictation mode."""
        return self._dictation.mode

    @property
    def last_text(self) -> str:
        """Last recognized text."""
        return self._dictation.last_text

    def _register_hotkeys(self) -> None:
        """Register hotkeys from current settings."""
        if self._settings:
            self._hotkeys.register_all(
                config=self._settings.hotkeys,
                on_start=self.start_listening,
                on_stop=self.stop_listening,
                on_pause=self.pause_listening,
                on_resume=self.resume_listening,
                on_toggle_mode=self.toggle_mode,
            )

    def _get_audio_config(self) -> AudioConfig:
        """Build audio config from settings."""
        if self._settings:
            return AudioConfig(
                sample_rate=self._settings.audio.sample_rate,
                channels=self._settings.audio.channels,
                chunk_duration_ms=self._settings.audio.chunk_duration_ms,
            )
        return AudioConfig()
