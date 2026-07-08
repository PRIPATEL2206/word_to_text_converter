"""Speech provider interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncIterator, Callable

from src.domain.models.audio import AudioChunk
from src.domain.models.transcription import Transcription, TranscriptionSegment


class ISpeechProvider(ABC):
    """Abstract interface for speech recognition providers.

    All speech providers must implement this interface.
    Provider switching requires no changes to business logic.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider display name."""
        ...

    @property
    @abstractmethod
    def is_local(self) -> bool:
        """Whether provider runs locally (no network needed)."""
        ...

    @property
    @abstractmethod
    def is_available(self) -> bool:
        """Whether provider is ready to use."""
        ...

    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the provider (load models, connect services)."""
        ...

    @abstractmethod
    async def shutdown(self) -> None:
        """Clean up provider resources."""
        ...

    @abstractmethod
    async def transcribe(self, audio_data: bytes, sample_rate: int = 16000) -> Transcription:
        """Transcribe a complete audio buffer.

        Args:
            audio_data: Raw audio bytes (PCM 16-bit).
            sample_rate: Audio sample rate.

        Returns:
            Complete transcription result.
        """
        ...

    @abstractmethod
    async def transcribe_stream(
        self,
        audio_stream: AsyncIterator[AudioChunk],
    ) -> AsyncIterator[TranscriptionSegment]:
        """Stream transcription from audio chunks.

        Args:
            audio_stream: Async iterator of audio chunks.

        Yields:
            Transcription segments as they become available.
        """
        ...

    @abstractmethod
    def set_language(self, language: str) -> None:
        """Set recognition language.

        Args:
            language: Language code (e.g., 'en', 'es', 'fr').
        """
        ...

    @abstractmethod
    def get_supported_languages(self) -> list[str]:
        """Get list of supported language codes."""
        ...
