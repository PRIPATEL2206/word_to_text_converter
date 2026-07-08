"""OpenAI Whisper API provider.

Cloud-based transcription using OpenAI's Whisper API.
High quality but requires API key and internet connection.
"""
from __future__ import annotations

import asyncio
import io
import time
import wave
from collections.abc import AsyncIterator

import numpy as np
from loguru import logger

from src.domain.interfaces.speech_provider import ISpeechProvider
from src.domain.models.audio import AudioChunk
from src.domain.models.transcription import Transcription, TranscriptionSegment


class OpenAIWhisperProvider(ISpeechProvider):
    """OpenAI Whisper API speech recognition.

    Uses the OpenAI API for cloud-based transcription.
    """

    def __init__(self, api_key: str = "", language: str = "en", **kwargs) -> None:
        self._api_key = api_key
        self._language = language
        self._client = None
        self._is_initialized = False

    @property
    def name(self) -> str:
        return "OpenAI Whisper API"

    @property
    def is_local(self) -> bool:
        return False

    @property
    def is_available(self) -> bool:
        return self._is_initialized and bool(self._api_key)

    async def initialize(self) -> None:
        """Initialize OpenAI client."""
        if not self._api_key:
            raise ValueError("OpenAI API key is required")

        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=self._api_key)
            self._is_initialized = True
            logger.info("OpenAI Whisper provider initialized")
        except ImportError:
            logger.error("openai package not installed")
            raise

    async def shutdown(self) -> None:
        """Shutdown provider."""
        self._client = None
        self._is_initialized = False

    async def transcribe(self, audio_data: bytes, sample_rate: int = 16000) -> Transcription:
        """Transcribe using OpenAI Whisper API."""
        if not self._client:
            raise RuntimeError("Provider not initialized")

        start_time = time.time()

        # Convert raw bytes to WAV format for API
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data)
        wav_buffer.seek(0)
        wav_buffer.name = "audio.wav"

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self._client.audio.transcriptions.create(
                    model="whisper-1",
                    file=wav_buffer,
                    language=self._language,
                    response_format="verbose_json",
                ),
            )

            elapsed = time.time() - start_time
            text = result.text if hasattr(result, 'text') else str(result)

            segments = []
            if hasattr(result, 'segments') and result.segments:
                for seg in result.segments:
                    segments.append(TranscriptionSegment(
                        text=seg.get("text", "").strip(),
                        start_time=seg.get("start", 0.0),
                        end_time=seg.get("end", 0.0),
                        confidence=seg.get("avg_logprob", 0.8),
                        language=self._language,
                    ))
            else:
                segments.append(TranscriptionSegment(
                    text=text,
                    start_time=0.0,
                    end_time=elapsed,
                    confidence=0.9,
                    language=self._language,
                ))

            return Transcription(
                text=text,
                segments=segments,
                language=self._language,
                confidence=0.9,
                duration_seconds=elapsed,
                provider="openai_whisper",
                is_final=True,
            )

        except Exception as e:
            logger.error(f"OpenAI transcription error: {e}")
            return Transcription(text="", provider="openai_whisper", is_final=True)

    async def transcribe_stream(
        self, audio_stream: AsyncIterator[AudioChunk]
    ) -> AsyncIterator[TranscriptionSegment]:
        """Stream transcription by buffering and sending to API."""
        buffer: list[np.ndarray] = []

        async for chunk in audio_stream:
            if chunk.is_speech:
                buffer.append(chunk.data)

                total_samples = sum(len(b) for b in buffer)
                if total_samples >= 48000:  # 3 seconds at 16kHz
                    audio_data = np.concatenate(buffer)
                    audio_bytes = (audio_data * 32768).astype(np.int16).tobytes()

                    result = await self.transcribe(audio_bytes)
                    if result.text:
                        for segment in result.segments:
                            yield segment
                    buffer.clear()

        if buffer:
            audio_data = np.concatenate(buffer)
            audio_bytes = (audio_data * 32768).astype(np.int16).tobytes()
            result = await self.transcribe(audio_bytes)
            if result.text:
                for segment in result.segments:
                    yield segment

    def set_language(self, language: str) -> None:
        """Set recognition language."""
        self._language = language

    def get_supported_languages(self) -> list[str]:
        """Whisper API supports 57 languages."""
        return [
            "en", "es", "fr", "de", "it", "pt", "nl", "pl", "ru",
            "zh", "ja", "ko", "ar", "hi", "tr", "vi", "th", "id",
            "cs", "ro", "hu", "el", "da", "fi", "no", "sv",
        ]
