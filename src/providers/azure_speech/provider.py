"""Azure Cognitive Services Speech provider.

Cloud-based speech recognition with high accuracy and streaming support.
Requires Azure subscription and API key.
"""
from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator

import numpy as np
from loguru import logger

from src.domain.interfaces.speech_provider import ISpeechProvider
from src.domain.models.audio import AudioChunk
from src.domain.models.transcription import Transcription, TranscriptionSegment


class AzureSpeechProvider(ISpeechProvider):
    """Azure Cognitive Services speech recognition.

    Provides cloud-based recognition with excellent accuracy
    and real-time streaming capabilities.
    """

    def __init__(
        self,
        speech_key: str = "",
        speech_region: str = "",
        language: str = "en-US",
        **kwargs,
    ) -> None:
        self._speech_key = speech_key
        self._speech_region = speech_region
        self._language = language
        self._is_initialized = False
        self._speech_config = None

    @property
    def name(self) -> str:
        return "Azure Speech Services"

    @property
    def is_local(self) -> bool:
        return False

    @property
    def is_available(self) -> bool:
        return self._is_initialized and bool(self._speech_key)

    async def initialize(self) -> None:
        """Initialize Azure Speech SDK."""
        if not self._speech_key or not self._speech_region:
            raise ValueError("Azure Speech key and region are required")

        try:
            import azure.cognitiveservices.speech as speechsdk

            self._speech_config = speechsdk.SpeechConfig(
                subscription=self._speech_key,
                region=self._speech_region,
            )
            self._speech_config.speech_recognition_language = self._language
            self._is_initialized = True
            logger.info(f"Azure Speech initialized (region: {self._speech_region})")
        except ImportError:
            logger.error("azure-cognitiveservices-speech package not installed")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Azure Speech: {e}")
            raise

    async def shutdown(self) -> None:
        """Shutdown Azure Speech."""
        self._speech_config = None
        self._is_initialized = False

    async def transcribe(self, audio_data: bytes, sample_rate: int = 16000) -> Transcription:
        """Transcribe using Azure Speech Services."""
        if not self._speech_config:
            raise RuntimeError("Provider not initialized")

        try:
            import azure.cognitiveservices.speech as speechsdk

            start_time = time.time()

            # Create audio stream from bytes
            stream = speechsdk.audio.PushAudioInputStream()
            stream.write(audio_data)
            stream.close()

            audio_config = speechsdk.audio.AudioConfig(stream=stream)
            recognizer = speechsdk.SpeechRecognizer(
                speech_config=self._speech_config,
                audio_config=audio_config,
            )

            # Perform recognition
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, recognizer.recognize_once
            )

            elapsed = time.time() - start_time

            if result.reason == speechsdk.ResultReason.RecognizedSpeech:
                segment = TranscriptionSegment(
                    text=result.text,
                    start_time=0.0,
                    end_time=elapsed,
                    confidence=0.9,
                    language=self._language,
                )
                return Transcription(
                    text=result.text,
                    segments=[segment],
                    language=self._language,
                    confidence=0.9,
                    duration_seconds=elapsed,
                    provider="azure_speech",
                    is_final=True,
                )
            else:
                logger.warning(f"Azure Speech recognition failed: {result.reason}")
                return Transcription(text="", provider="azure_speech", is_final=True)

        except Exception as e:
            logger.error(f"Azure transcription error: {e}")
            return Transcription(text="", provider="azure_speech", is_final=True)

    async def transcribe_stream(
        self, audio_stream: AsyncIterator[AudioChunk]
    ) -> AsyncIterator[TranscriptionSegment]:
        """Stream transcription with Azure continuous recognition."""
        # Azure supports continuous recognition natively
        # This implementation buffers and sends periodically
        buffer: list[np.ndarray] = []

        async for chunk in audio_stream:
            if chunk.is_speech:
                buffer.append(chunk.data)

                # Send every 2 seconds of audio
                total_samples = sum(len(b) for b in buffer)
                if total_samples >= 32000:  # 2 seconds at 16kHz
                    audio_data = np.concatenate(buffer)
                    audio_bytes = (audio_data * 32768).astype(np.int16).tobytes()

                    result = await self.transcribe(audio_bytes)
                    if result.text:
                        for segment in result.segments:
                            yield segment

                    buffer.clear()

        # Final buffer
        if buffer:
            audio_data = np.concatenate(buffer)
            audio_bytes = (audio_data * 32768).astype(np.int16).tobytes()
            result = await self.transcribe(audio_bytes)
            if result.text:
                for segment in result.segments:
                    yield segment

    def set_language(self, language: str) -> None:
        """Set recognition language (Azure uses locale codes like en-US)."""
        # Map simple codes to Azure locale codes
        locale_map = {
            "en": "en-US", "es": "es-ES", "fr": "fr-FR",
            "de": "de-DE", "it": "it-IT", "pt": "pt-BR",
            "zh": "zh-CN", "ja": "ja-JP", "ko": "ko-KR",
            "ar": "ar-SA", "hi": "hi-IN", "ru": "ru-RU",
        }
        self._language = locale_map.get(language, f"{language}-{language.upper()}")
        if self._speech_config:
            self._speech_config.speech_recognition_language = self._language

    def get_supported_languages(self) -> list[str]:
        """Azure supports 100+ languages."""
        return [
            "en", "es", "fr", "de", "it", "pt", "nl", "pl", "ru",
            "zh", "ja", "ko", "ar", "hi", "tr", "vi", "th", "id",
        ]
