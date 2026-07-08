"""Dependency injection container."""
from __future__ import annotations

from loguru import logger

from src.application.services.app_controller import AppController
from src.application.services.dictation_service import DictationService
from src.application.services.hotkey_service import HotkeyService
from src.domain.events.event_bus import EventBus
from src.domain.interfaces.audio_capture import IAudioCapture
from src.domain.interfaces.clipboard_service import IClipboardService
from src.domain.interfaces.history_repository import IHistoryRepository
from src.domain.interfaces.keyboard_service import IKeyboardService
from src.domain.interfaces.settings_repository import ISettingsRepository
from src.domain.interfaces.speech_provider import ISpeechProvider
from src.infrastructure.audio.sounddevice_capture import SoundDeviceCapture
from src.infrastructure.clipboard.win_clipboard import WindowsClipboardService
from src.infrastructure.keyboard.keyboard_service import WindowsKeyboardService
from src.infrastructure.storage.json_settings import JsonSettingsRepository
from src.infrastructure.storage.sqlite_history import SQLiteHistoryRepository
from src.providers.provider_factory import SpeechProviderFactory


class DependencyContainer:
    """IoC container for managing application dependencies.

    Centralizes object creation and lifecycle management.
    All dependencies are wired here, nowhere else.
    """

    def __init__(self) -> None:
        self._instances: dict[str, object] = {}
        self._event_bus = EventBus()

    @property
    def event_bus(self) -> EventBus:
        return self._event_bus

    def build(self) -> AppController:
        """Build and wire all dependencies. Returns the main controller."""
        logger.info("Building dependency container...")

        # Infrastructure
        settings_repo = self._get_settings_repo()
        settings = settings_repo.load()

        audio_capture = self._get_audio_capture()
        clipboard = self._get_clipboard()
        keyboard = self._get_keyboard()
        history = self._get_history_repo()

        # Speech provider from settings
        speech_provider = self._get_speech_provider(settings.provider)

        # Application services
        dictation = DictationService(
            audio_capture=audio_capture,
            speech_provider=speech_provider,
            clipboard=clipboard,
            keyboard=keyboard,
            history=history,
            event_bus=self._event_bus,
        )

        hotkey_service = HotkeyService(keyboard=keyboard)

        # Controller
        controller = AppController(
            dictation=dictation,
            hotkeys=hotkey_service,
            settings_repo=settings_repo,
            event_bus=self._event_bus,
        )

        self._instances["controller"] = controller
        self._instances["dictation"] = dictation
        self._instances["settings_repo"] = settings_repo

        logger.info("Dependency container built successfully")
        return controller

    def _get_settings_repo(self) -> ISettingsRepository:
        if "settings_repo" not in self._instances:
            self._instances["settings_repo"] = JsonSettingsRepository()
        return self._instances["settings_repo"]

    def _get_audio_capture(self) -> IAudioCapture:
        if "audio_capture" not in self._instances:
            self._instances["audio_capture"] = SoundDeviceCapture()
        return self._instances["audio_capture"]

    def _get_clipboard(self) -> IClipboardService:
        if "clipboard" not in self._instances:
            self._instances["clipboard"] = WindowsClipboardService()
        return self._instances["clipboard"]

    def _get_keyboard(self) -> IKeyboardService:
        if "keyboard" not in self._instances:
            self._instances["keyboard"] = WindowsKeyboardService()
        return self._instances["keyboard"]

    def _get_history_repo(self) -> IHistoryRepository:
        if "history" not in self._instances:
            self._instances["history"] = SQLiteHistoryRepository()
        return self._instances["history"]

    def _get_speech_provider(self, provider_settings) -> ISpeechProvider:
        """Create speech provider based on settings."""
        provider_type = provider_settings.active_provider

        kwargs = {}
        if provider_type == "faster_whisper":
            kwargs = {
                "model_size": provider_settings.whisper_model_size,
                "device": provider_settings.whisper_device,
                "compute_type": provider_settings.whisper_compute_type,
            }
        elif provider_type == "azure_speech":
            kwargs = {
                "speech_key": provider_settings.azure_speech_key,
                "speech_region": provider_settings.azure_speech_region,
            }
        elif provider_type == "openai_whisper":
            kwargs = {
                "api_key": provider_settings.openai_api_key,
            }

        return SpeechProviderFactory.create(provider_type, **kwargs)
