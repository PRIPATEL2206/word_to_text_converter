"""Integration tests for the dictation pipeline."""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np

from src.application.services.dictation_service import DictationService
from src.domain.events.event_bus import EventBus
from src.domain.models.audio import AudioChunk, AudioConfig
from src.domain.models.enums import DictationMode, ListeningState
from src.domain.models.transcription import Transcription, TranscriptionSegment


@pytest.fixture
def mock_services():
    """Create mock services for testing."""
    audio = AsyncMock()
    speech = AsyncMock()
    clipboard = MagicMock()
    keyboard = MagicMock()
    history = AsyncMock()
    event_bus = EventBus()

    # Configure defaults
    speech.is_available = True
    clipboard.copy_text.return_value = True
    keyboard.paste.return_value = True

    return {
        "audio_capture": audio,
        "speech_provider": speech,
        "clipboard": clipboard,
        "keyboard": keyboard,
        "history": history,
        "event_bus": event_bus,
    }


@pytest.fixture
def dictation_service(mock_services):
    """Create dictation service with mocks."""
    return DictationService(**mock_services)


class TestDictationService:
    """Tests for DictationService."""

    @pytest.mark.asyncio
    async def test_initial_state(self, dictation_service):
        assert dictation_service.state == ListeningState.IDLE
        assert dictation_service.mode == DictationMode.IMMEDIATE

    @pytest.mark.asyncio
    async def test_start_listening(self, dictation_service, mock_services):
        mock_services["audio_capture"].get_audio_stream = AsyncMock(
            return_value=self._empty_stream()
        )

        await dictation_service.start()
        assert dictation_service.state == ListeningState.LISTENING

        await dictation_service.stop()
        assert dictation_service.state == ListeningState.IDLE

    @pytest.mark.asyncio
    async def test_pause_resume(self, dictation_service, mock_services):
        mock_services["audio_capture"].get_audio_stream = AsyncMock(
            return_value=self._empty_stream()
        )

        await dictation_service.start()
        await dictation_service.pause()
        assert dictation_service.state == ListeningState.PAUSED

        await dictation_service.resume()
        assert dictation_service.state == ListeningState.LISTENING

        await dictation_service.stop()

    @pytest.mark.asyncio
    async def test_mode_toggle(self, dictation_service):
        assert dictation_service.mode == DictationMode.IMMEDIATE

        await dictation_service.toggle_mode()
        assert dictation_service.mode == DictationMode.CLIPBOARD_ONLY

        await dictation_service.toggle_mode()
        assert dictation_service.mode == DictationMode.PREVIEW

        await dictation_service.toggle_mode()
        assert dictation_service.mode == DictationMode.IMMEDIATE

    @pytest.mark.asyncio
    async def test_set_mode(self, dictation_service):
        dictation_service.set_mode(DictationMode.CLIPBOARD_ONLY)
        assert dictation_service.mode == DictationMode.CLIPBOARD_ONLY

    async def _empty_stream(self):
        """Create an empty async generator."""
        return
        yield
