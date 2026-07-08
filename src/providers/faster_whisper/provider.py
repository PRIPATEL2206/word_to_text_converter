"""Faster-Whisper speech recognition provider.

Uses CTranslate2-optimized Whisper models for fast local transcription.
This is the recommended default provider for privacy and speed.
"""
from __future__ import annotations

import asyncio
import io
import tempfile
import time
from collections.abc import AsyncIterator
from pathlib import Path

import numpy as np
from loguru import logger

from src.domain.interfaces.speech_provider import ISpeechProvider
from src.domain.models.audio import AudioChunk
from src.domain.models.transcription import Transcription, TranscriptionSegment


class FasterWhisperProvider(ISpeechProvider):
    """Local speech recognition using Faster-Whisper.

    Provides high-quality offline transcription using optimized
    Whisper models via CTranslate2.
    """

    def __init__(
        self,
        model_size: str = "base",
        device: str = "cpu",
        compute_type: str = "int8",
        language: str = "en",
        **kwargs,
    ) -> None:
        self._model_size = model_size
        self._device = device
        self._compute_type = compute_type
        self._language = language
        self._model = None
        self._is_initialized = False

    @property
    def name(self) -> str:
        return f"Faster-Whisper ({self._model_size})"

    @property
    def is_local(self) -> bool:
        return True

    @property
    def is_available(self) -> bool:
        return self._is_initialized

    async def initialize(self) -> None:
        """Load the Whisper model."""
        try:
            from faster_whisper import WhisperModel

            logger.info(
                f"Loading Faster-Whisper model: {self._model_size} "
                f"(device={self._device}, compute={self._compute_type})"
            )

            # Run model loading in thread pool to not block event loop
            loop = asyncio.get_event_loop()
            self._model = await loop.run_in_executor(
                None,
                lambda: WhisperModel(
                    self._model_size,
                    device=self._device,
                    compute_type=self._compute_type,
                ),
            )
            self._is_initialized = True
            logger.info("Faster-Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Faster-Whisper: {e}")
            raise

    async def shutdown(self) -> None:
        """Release model resources."""
        self._model = None
        self._is_initialized = False
        logger.info("Faster-Whisper provider shut down")

    async def transcribe(self, audio_data: bytes, sample_rate: int = 16000) -> Transcription:
        """Transcribe audio buffer."""
        if not self._model:
            raise RuntimeError("Provider not initialized. Call initialize() first.")

        start_time = time.time()

        # Convert bytes to numpy array
        audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

        # Run transcription in thread pool
        loop = asyncio.get_event_loop()
        segments_raw, info = await loop.run_in_executor(
            None,
            lambda: self._model.transcribe(
                audio_array,
                language=self._language,
                beam_size=5,
                vad_filter=True,
                vad_parameters=dict(
                    min_silence_duration_ms=500,
                    speech_pad_ms=200,
                ),
            ),
        )

        # Process segments
        segments = []
        full_text_parts = []

        for seg in segments_raw:
            segment = TranscriptionSegment(
                text=seg.text.strip(),
                start_time=seg.start,
                end_time=seg.end,
                confidence=seg.avg_logprob if hasattr(seg, 'avg_logprob') else 0.8,
                language=self._language,
            )
            segments.append(segment)
            full_text_parts.append(seg.text.strip())

        elapsed = time.time() - start_time
        full_text = " ".join(full_text_parts)

        transcription = Transcription(
            text=full_text,
            segments=segments,
            language=info.language if info else self._language,
            confidence=sum(s.confidence for s in segments) / max(len(segments), 1),
            duration_seconds=elapsed,
            provider="faster_whisper",
            is_final=True,
        )

        logger.debug(
            f"Transcribed {len(audio_data)} bytes in {elapsed:.2f}s: '{full_text[:80]}...'"
        )
        return transcription

    async def transcribe_stream(
        self, audio_stream: AsyncIterator[AudioChunk]
    ) -> AsyncIterator[TranscriptionSegment]:
        """Stream transcription - accumulates chunks then transcribes."""
        if not self._model:
            raise RuntimeError("Provider not initialized.")

        buffer: list[np.ndarray] = []
        buffer_duration = 0.0
        min_duration_ms = 1000  # Minimum 1 second before transcribing

        async for chunk in audio_stream:
            if not chunk.is_speech:
                # If we have buffered speech and hit silence, transcribe
                if buffer and buffer_duration >= min_duration_ms:
                    audio_data = np.concatenate(buffer)
                    audio_bytes = (audio_data * 32768).astype(np.int16).tobytes()

                    result = await self.transcribe(audio_bytes, chunk.sample_rate)
                    for segment in result.segments:
                        yield segment

                    buffer.clear()
                    buffer_duration = 0.0
                continue

            buffer.append(chunk.data)
            buffer_duration += chunk.duration_ms

            # Transcribe every 3 seconds of speech
            if buffer_duration >= 3000:
                audio_data = np.concatenate(buffer)
                audio_bytes = (audio_data * 32768).astype(np.int16).tobytes()

                result = await self.transcribe(audio_bytes, chunk.sample_rate)
                for segment in result.segments:
                    yield segment

                buffer.clear()
                buffer_duration = 0.0

        # Transcribe remaining buffer
        if buffer:
            audio_data = np.concatenate(buffer)
            audio_bytes = (audio_data * 32768).astype(np.int16).tobytes()
            result = await self.transcribe(audio_bytes)
            for segment in result.segments:
                yield segment

    def set_language(self, language: str) -> None:
        """Set recognition language."""
        self._language = language
        logger.info(f"Language set to: {language}")

    def get_supported_languages(self) -> list[str]:
        """Get supported languages (Whisper supports 99 languages)."""
        return [
            "en", "es", "fr", "de", "it", "pt", "nl", "pl", "ru",
            "zh", "ja", "ko", "ar", "hi", "tr", "vi", "th", "id",
            "cs", "ro", "hu", "el", "da", "fi", "no", "sv", "he",
            "uk", "bg", "hr", "sk", "sl", "sr", "ca", "lt", "lv",
        ]
