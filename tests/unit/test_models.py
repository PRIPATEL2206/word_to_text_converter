"""Tests for domain models."""
import pytest
from datetime import datetime

from src.domain.models.enums import ListeningState, DictationMode, SpeechProvider
from src.domain.models.transcription import Transcription, TranscriptionSegment
from src.domain.models.audio import AudioConfig, AudioDevice, AudioChunk
from src.domain.models.settings import AppSettings, HotkeyConfig


class TestTranscriptionSegment:
    """Tests for TranscriptionSegment model."""

    def test_create_segment(self):
        seg = TranscriptionSegment(
            text="hello world",
            start_time=0.0,
            end_time=1.5,
            confidence=0.95,
        )
        assert seg.text == "hello world"
        assert seg.duration == 1.5
        assert seg.confidence == 0.95
        assert seg.language == "en"

    def test_segment_duration_calculation(self):
        seg = TranscriptionSegment(
            text="test",
            start_time=2.5,
            end_time=5.0,
            confidence=0.8,
        )
        assert seg.duration == 2.5

    def test_segment_is_frozen(self):
        seg = TranscriptionSegment(
            text="test", start_time=0.0, end_time=1.0, confidence=0.9
        )
        with pytest.raises(Exception):
            seg.text = "modified"


class TestTranscription:
    """Tests for Transcription model."""

    def test_create_empty_transcription(self):
        t = Transcription()
        assert t.text == ""
        assert t.word_count == 0
        assert t.segments == []
        assert t.is_final is False

    def test_word_count(self):
        t = Transcription(text="hello world this is a test")
        assert t.word_count == 6

    def test_append_segment(self):
        t = Transcription()
        seg1 = TranscriptionSegment(
            text="hello", start_time=0.0, end_time=0.5, confidence=0.9
        )
        seg2 = TranscriptionSegment(
            text="world", start_time=0.5, end_time=1.0, confidence=0.8
        )

        t.append_segment(seg1)
        t.append_segment(seg2)

        assert t.text == "hello world"
        assert len(t.segments) == 2
        assert t.confidence == 0.85  # Average
        assert t.duration_seconds == 1.0

    def test_transcription_has_uuid(self):
        t1 = Transcription()
        t2 = Transcription()
        assert t1.id != t2.id
        assert len(t1.id) == 36  # UUID format


class TestAudioConfig:
    """Tests for AudioConfig model."""

    def test_default_config(self):
        config = AudioConfig()
        assert config.sample_rate == 16000
        assert config.channels == 1
        assert config.chunk_duration_ms == 30

    def test_chunk_size_calculation(self):
        config = AudioConfig(sample_rate=16000, chunk_duration_ms=30)
        assert config.chunk_size == 480  # 16000 * 30 / 1000

    def test_bytes_per_sample(self):
        config = AudioConfig(dtype="int16")
        assert config.bytes_per_sample == 2

        config = AudioConfig(dtype="float32")
        assert config.bytes_per_sample == 4


class TestAudioDevice:
    """Tests for AudioDevice model."""

    def test_device_string_representation(self):
        device = AudioDevice(
            id=1, name="Microphone", channels=1,
            sample_rate=44100.0, is_default=True,
        )
        assert "Microphone" in str(device)
        assert "44100" in str(device)


class TestAppSettings:
    """Tests for AppSettings model."""

    def test_default_settings(self):
        settings = AppSettings()
        assert settings.language == "en"
        assert settings.dictation_mode == "immediate"
        assert settings.auto_paste is True
        assert settings.confidence_threshold == 0.6

    def test_hotkey_defaults(self):
        settings = AppSettings()
        assert settings.hotkeys.start_listening == "ctrl+alt+s"
        assert settings.hotkeys.stop_listening == "ctrl+alt+x"
        assert settings.hotkeys.pause_listening == "ctrl+alt+p"
        assert settings.hotkeys.resume_listening == "ctrl+alt+r"

    def test_provider_defaults(self):
        settings = AppSettings()
        assert settings.provider.active_provider == "faster_whisper"
        assert settings.provider.whisper_model_size == "base"


class TestEnums:
    """Tests for domain enums."""

    def test_listening_states(self):
        assert ListeningState.IDLE.name == "IDLE"
        assert ListeningState.LISTENING.name == "LISTENING"
        assert len(ListeningState) == 5

    def test_dictation_modes(self):
        assert len(DictationMode) == 3
        assert DictationMode.IMMEDIATE.name == "IMMEDIATE"

    def test_speech_providers(self):
        assert SpeechProvider.FASTER_WHISPER.value == "faster_whisper"
        assert SpeechProvider.AZURE_SPEECH.value == "azure_speech"
