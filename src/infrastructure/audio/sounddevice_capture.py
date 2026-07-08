"""Audio capture implementation using sounddevice."""
from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from typing import Callable

import numpy as np
import sounddevice as sd
from loguru import logger

from src.domain.interfaces.audio_capture import IAudioCapture
from src.domain.models.audio import AudioChunk, AudioConfig, AudioDevice


class SoundDeviceCapture(IAudioCapture):
    """Audio capture using sounddevice library.

    Provides real-time audio capture from system microphones
    with async streaming support.
    """

    def __init__(self) -> None:
        self._config: AudioConfig = AudioConfig()
        self._stream: sd.InputStream | None = None
        self._is_capturing: bool = False
        self._is_paused: bool = False
        self._queue: asyncio.Queue[AudioChunk] = asyncio.Queue(maxsize=100)
        self._device_id: int | None = None
        self._on_error: Callable[[Exception], None] | None = None
        self._start_time: float = 0.0

    async def start(self, config: AudioConfig) -> None:
        """Start audio capture."""
        self._config = config
        self._start_time = time.time()

        try:
            self._stream = sd.InputStream(
                device=self._device_id,
                samplerate=config.sample_rate,
                channels=config.channels,
                dtype=config.dtype,
                blocksize=config.chunk_size,
                callback=self._audio_callback,
            )
            self._stream.start()
            self._is_capturing = True
            self._is_paused = False
            logger.info(
                f"Audio capture started: {config.sample_rate}Hz, "
                f"chunk={config.chunk_duration_ms}ms, device={self._device_id}"
            )
        except Exception as e:
            logger.error(f"Failed to start audio capture: {e}")
            self._is_capturing = False
            if self._on_error:
                self._on_error(e)
            raise

    async def stop(self) -> None:
        """Stop audio capture."""
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        self._is_capturing = False
        self._is_paused = False
        # Drain the queue
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        logger.info("Audio capture stopped")

    async def pause(self) -> None:
        """Pause capture without releasing device."""
        if self._stream and self._is_capturing:
            self._is_paused = True
            logger.info("Audio capture paused")

    async def resume(self) -> None:
        """Resume paused capture."""
        if self._stream and self._is_paused:
            self._is_paused = False
            logger.info("Audio capture resumed")

    def get_audio_stream(self) -> AsyncIterator[AudioChunk]:
        """Get async iterator of audio chunks."""
        return self._audio_generator()

    async def _audio_generator(self) -> AsyncIterator[AudioChunk]:
        """Generate audio chunks from the queue."""
        while self._is_capturing:
            try:
                chunk = await asyncio.wait_for(self._queue.get(), timeout=1.0)
                yield chunk
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

    def list_devices(self) -> list[AudioDevice]:
        """List available input devices."""
        devices = []
        device_list = sd.query_devices()
        default_input = sd.default.device[0]

        for i, dev in enumerate(device_list):
            if dev["max_input_channels"] > 0:
                devices.append(
                    AudioDevice(
                        id=i,
                        name=dev["name"],
                        channels=dev["max_input_channels"],
                        sample_rate=dev["default_samplerate"],
                        is_default=(i == default_input),
                        host_api=sd.query_hostapis(dev["hostapi"])["name"],
                    )
                )
        return devices

    def get_default_device(self) -> AudioDevice | None:
        """Get default input device."""
        devices = self.list_devices()
        for device in devices:
            if device.is_default:
                return device
        return devices[0] if devices else None

    def set_device(self, device_id: int) -> None:
        """Set active input device."""
        self._device_id = device_id
        logger.info(f"Audio device set to ID: {device_id}")

    @property
    def is_capturing(self) -> bool:
        """Whether currently capturing."""
        return self._is_capturing and not self._is_paused

    def set_on_error(self, callback: Callable[[Exception], None]) -> None:
        """Set error callback."""
        self._on_error = callback

    def _audio_callback(
        self,
        indata: np.ndarray,
        frames: int,
        time_info: dict,
        status: sd.CallbackFlags,
    ) -> None:
        """Sounddevice callback - runs in separate thread."""
        if status:
            logger.warning(f"Audio callback status: {status}")

        if self._is_paused:
            return

        # Calculate energy level
        audio_data = indata[:, 0] if indata.ndim > 1 else indata.flatten()
        energy = float(np.sqrt(np.mean(audio_data.astype(np.float32) ** 2)))

        chunk = AudioChunk(
            data=audio_data.copy(),
            sample_rate=self._config.sample_rate,
            timestamp=time.time() - self._start_time,
            energy_level=energy,
            is_speech=energy > 0.01,  # Basic threshold, VAD refines this
        )

        try:
            self._queue.put_nowait(chunk)
        except asyncio.QueueFull:
            # Drop oldest chunk if queue is full
            try:
                self._queue.get_nowait()
                self._queue.put_nowait(chunk)
            except (asyncio.QueueEmpty, asyncio.QueueFull):
                pass
