"""Domain interfaces (ports)."""
from src.domain.interfaces.speech_provider import ISpeechProvider
from src.domain.interfaces.audio_capture import IAudioCapture
from src.domain.interfaces.clipboard_service import IClipboardService
from src.domain.interfaces.keyboard_service import IKeyboardService
from src.domain.interfaces.history_repository import IHistoryRepository
from src.domain.interfaces.settings_repository import ISettingsRepository

__all__ = [
    "ISpeechProvider",
    "IAudioCapture",
    "IClipboardService",
    "IKeyboardService",
    "IHistoryRepository",
    "ISettingsRepository",
]
