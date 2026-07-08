"""Voice Activity Detection."""
from __future__ import annotations

import numpy as np
from loguru import logger


class VoiceActivityDetector:
    """Detects voice activity in audio chunks.

    Uses energy-based detection with adaptive threshold.
    Can be enhanced with WebRTC VAD for better accuracy.
    """

    def __init__(
        self,
        energy_threshold: float = 0.01,
        silence_duration_ms: int = 700,
        sample_rate: int = 16000,
    ) -> None:
        self._energy_threshold = energy_threshold
        self._silence_duration_ms = silence_duration_ms
        self._sample_rate = sample_rate
        self._is_speaking = False
        self._silence_frames = 0
        self._speech_frames = 0
        self._min_speech_frames = 3  # Minimum frames to consider speech
        self._adaptive_threshold = energy_threshold
        self._energy_history: list[float] = []
        self._max_history = 100

    def process(self, audio_data: np.ndarray, chunk_duration_ms: int) -> bool:
        """Process audio chunk and return whether speech is detected.

        Args:
            audio_data: Audio samples as numpy array.
            chunk_duration_ms: Duration of chunk in ms.

        Returns:
            True if speech is detected.
        """
        energy = self._calculate_energy(audio_data)
        self._update_adaptive_threshold(energy)

        is_speech = energy > self._adaptive_threshold

        if is_speech:
            self._speech_frames += 1
            self._silence_frames = 0
            if self._speech_frames >= self._min_speech_frames:
                if not self._is_speaking:
                    logger.debug("Speech started")
                self._is_speaking = True
        else:
            self._silence_frames += 1
            silence_ms = self._silence_frames * chunk_duration_ms
            if silence_ms >= self._silence_duration_ms:
                if self._is_speaking:
                    logger.debug(f"Speech ended after {silence_ms}ms silence")
                self._is_speaking = False
                self._speech_frames = 0

        return self._is_speaking

    def reset(self) -> None:
        """Reset VAD state."""
        self._is_speaking = False
        self._silence_frames = 0
        self._speech_frames = 0
        self._energy_history.clear()

    @property
    def is_speaking(self) -> bool:
        """Current speech state."""
        return self._is_speaking

    def _calculate_energy(self, audio_data: np.ndarray) -> float:
        """Calculate RMS energy of audio."""
        float_data = audio_data.astype(np.float32)
        if audio_data.dtype == np.int16:
            float_data = float_data / 32768.0
        return float(np.sqrt(np.mean(float_data ** 2)))

    def _update_adaptive_threshold(self, energy: float) -> None:
        """Update adaptive threshold based on ambient noise."""
        self._energy_history.append(energy)
        if len(self._energy_history) > self._max_history:
            self._energy_history.pop(0)

        if len(self._energy_history) >= 20:
            # Set threshold above ambient noise floor
            sorted_energies = sorted(self._energy_history)
            noise_floor = sorted_energies[len(sorted_energies) // 4]  # 25th percentile
            self._adaptive_threshold = max(
                self._energy_threshold,
                noise_floor * 2.5,
            )
