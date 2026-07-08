"""Pytest configuration and shared fixtures."""
import pytest
import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from src.domain.events.event_bus import EventBus
from src.domain.models.settings import AppSettings


@pytest.fixture
def event_bus():
    """Fresh event bus instance."""
    return EventBus()


@pytest.fixture
def default_settings():
    """Default application settings."""
    return AppSettings()


@pytest.fixture
def tmp_data_dir(tmp_path):
    """Temporary data directory."""
    return tmp_path


@pytest.fixture
def mock_audio_capture():
    """Mock audio capture."""
    mock = AsyncMock()
    mock.is_capturing = False
    mock.list_devices.return_value = []
    mock.get_default_device.return_value = None
    return mock


@pytest.fixture
def mock_speech_provider():
    """Mock speech provider."""
    mock = AsyncMock()
    mock.name = "MockProvider"
    mock.is_local = True
    mock.is_available = True
    return mock


@pytest.fixture
def mock_clipboard():
    """Mock clipboard service."""
    mock = MagicMock()
    mock.copy_text.return_value = True
    mock.get_text.return_value = None
    mock.has_text.return_value = False
    return mock


@pytest.fixture
def mock_keyboard():
    """Mock keyboard service."""
    mock = MagicMock()
    mock.paste.return_value = True
    mock.register_hotkey.return_value = "mock-id"
    return mock
