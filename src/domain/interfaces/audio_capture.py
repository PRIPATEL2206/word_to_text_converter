"""Audio capture interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncIterator, Callable

from src.domain.models.audio import AudioChunk, AudioConfig, AudioDevice


class IAudioCapture(ABC):
    """Abstract interface for audio capture."""

    @abstractmethod
    async def start(self, config: AudioConfig) -> None:
        """Start audio capture with given configuration."""
        ...

    @abstractmethod
    async def stop(self) -> None:
        """Stop audio capture."""
        ...

    @abstractmethod
    async def pause(self) -> None:
        """Pause audio capture without releasing device."""
        ...

    @abstractmethod
    async def resume(self) -> None:
        """Resume paused audio capture."""
        ...

    @abstractmethod
    def get_audio_stream(self) -> AsyncIterator[AudioChunk]:
        """Get async iterator of audio chunks."""
        ...

    @abstractmethod
    def list_devices(self) -> list[AudioDevice]:
        """List available audio input devices."""
        ...

    @abstractmethod
    def get_default_device(self) -> AudioDevice | None:
        """Get the default audio input device."""
        ...

    @abstractmethod
    def set_device(self, device_id: int) -> None:
        """Set the active audio input device."""
        ...

    @property
    @abstractmethod
    def is_capturing(self) -> bool:
        """Whether currently capturing audio."""
        ...

    @abstractmethod
    def set_on_error(self, callback: Callable[[Exception], None]) -> None:
        """Set error callback for capture failures."""
        ...
