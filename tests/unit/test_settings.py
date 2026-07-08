"""Tests for settings repository."""
import json
import tempfile
import pytest
from pathlib import Path

from src.infrastructure.storage.json_settings import JsonSettingsRepository
from src.domain.models.settings import AppSettings


class TestJsonSettingsRepository:
    """Tests for JSON settings persistence."""

    def test_load_creates_default(self, tmp_path):
        path = str(tmp_path / "settings.json")
        repo = JsonSettingsRepository(settings_path=path)

        settings = repo.load()

        assert settings.language == "en"
        assert settings.auto_paste is True
        assert Path(path).exists()

    def test_save_and_load(self, tmp_path):
        path = str(tmp_path / "settings.json")
        repo = JsonSettingsRepository(settings_path=path)

        settings = AppSettings(language="es", auto_paste=False)
        repo.save(settings)

        # Load again
        repo2 = JsonSettingsRepository(settings_path=path)
        loaded = repo2.load()

        assert loaded.language == "es"
        assert loaded.auto_paste is False

    def test_get_by_dot_notation(self, tmp_path):
        path = str(tmp_path / "settings.json")
        repo = JsonSettingsRepository(settings_path=path)
        repo.load()

        assert repo.get("language") == "en"
        assert repo.get("hotkeys.start_listening") == "ctrl+alt+s"
        assert repo.get("nonexistent", "default") == "default"

    def test_set_by_dot_notation(self, tmp_path):
        path = str(tmp_path / "settings.json")
        repo = JsonSettingsRepository(settings_path=path)
        repo.load()

        repo.set("language", "fr")
        assert repo.get("language") == "fr"

        # Verify persistence
        with open(path) as f:
            data = json.load(f)
        assert data["language"] == "fr"

    def test_reset_to_defaults(self, tmp_path):
        path = str(tmp_path / "settings.json")
        repo = JsonSettingsRepository(settings_path=path)

        settings = AppSettings(language="de")
        repo.save(settings)

        reset = repo.reset_to_defaults()
        assert reset.language == "en"
