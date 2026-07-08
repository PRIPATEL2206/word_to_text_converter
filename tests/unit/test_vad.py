"""Tests for Voice Activity Detection."""
import numpy as np
import pytest

from src.infrastructure.audio.vad import VoiceActivityDetector


class TestVoiceActivityDetector:
    """Tests for VAD."""

    def test_silence_detection(self):
        vad = VoiceActivityDetector(energy_threshold=0.01)
        # Generate silence
        silence = np.zeros(480, dtype=np.float32)

        result = vad.process(silence, 30)
        assert result is False
        assert vad.is_speaking is False

    def test_speech_detection(self):
        vad = VoiceActivityDetector(energy_threshold=0.01, silence_duration_ms=100)

        # Generate loud signal (speech)
        speech = np.random.randn(480).astype(np.float32) * 0.5

        # Need multiple frames to trigger
        for _ in range(5):
            vad.process(speech, 30)

        assert vad.is_speaking is True

    def test_speech_to_silence_transition(self):
        vad = VoiceActivityDetector(
            energy_threshold=0.01,
            silence_duration_ms=100,
        )

        speech = np.random.randn(480).astype(np.float32) * 0.5
        silence = np.zeros(480, dtype=np.float32)

        # Start with speech
        for _ in range(5):
            vad.process(speech, 30)
        assert vad.is_speaking is True

        # Transition to silence
        for _ in range(10):
            vad.process(silence, 30)
        assert vad.is_speaking is False

    def test_reset(self):
        vad = VoiceActivityDetector()
        speech = np.random.randn(480).astype(np.float32) * 0.5

        for _ in range(5):
            vad.process(speech, 30)

        vad.reset()
        assert vad.is_speaking is False
