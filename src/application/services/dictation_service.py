"""Core dictation service - orchestrates the full speech-to-paste pipeline."""
from __future__ import annotations

import asyncio
import time
from typing import Callable

import numpy as np
from loguru import logger

from src.domain.events.event_bus import Event, EventBus, Events
from src.domain.interfaces.audio_capture import IAudioCapture
from src.domain.interfaces.clipboard_service import IClipboardService
from src.domain.interfaces.history_repository import IHistoryRepository
from src.domain.interfaces.keyboard_service import IKeyboardService
from src.domain.interfaces.speech_provider import ISpeechProvider
from src.domain.models.audio import AudioConfig
from src.domain.models.enums import DictationMode, ListeningState
from src.domain.models.transcription import Transcription
from src.infrastructure.audio.vad import VoiceActivityDetector


class DictationService:
    """Main dictation service orchestrating the voice-to-cursor pipeline.

    Coordinates:
    - Audio capture from microphone
    - Voice activity detection
    - Speech-to-text conversion
    - Clipboard management
    - Auto-paste execution
    - History recording

    This is the central application service that ties all components together.
    """

    def __init__(
        self,
        audio_capture: IAudioCapture,
        speech_provider: ISpeechProvider,
        clipboard: IClipboardService,
        keyboard: IKeyboardService,
        history: IHistoryRepository,
        event_bus: EventBus,
    ) -> None:
        self._audio = audio_capture
        self._speech = speech_provider
        self._clipboard = clipboard
        self._keyboard = keyboard
        self._history = history
        self._event_bus = event_bus

        # State
        self._state = ListeningState.IDLE
        self._mode = DictationMode.IMMEDIATE
        self._is_running = False
        self._task: asyncio.Task | None = None
        self._last_text: str = ""
        self._last_paste_time: float = 0.0
        self._min_paste_interval: float = 0.3  # Prevent duplicate pastes

        # VAD
        self._vad = VoiceActivityDetector()

        # Callbacks
        self._on_transcription: Callable[[Transcription], None] | None = None
        self._on_state_change: Callable[[ListeningState], None] | None = None
        self._on_preview_request: Callable[[str], asyncio.Future] | None = None

    @property
    def state(self) -> ListeningState:
        """Current listening state."""
        return self._state

    @property
    def mode(self) -> DictationMode:
        """Current dictation mode."""
        return self._mode

    @property
    def last_text(self) -> str:
        """Last transcribed text."""
        return self._last_text

    def set_mode(self, mode: DictationMode) -> None:
        """Set dictation mode."""
        self._mode = mode
        self._event_bus.publish_sync(Events.MODE_CHANGED, mode=mode.name)
        logger.info(f"Dictation mode changed to: {mode.name}")

    def set_on_transcription(self, callback: Callable[[Transcription], None]) -> None:
        """Set callback for new transcriptions."""
        self._on_transcription = callback

    def set_on_state_change(self, callback: Callable[[ListeningState], None]) -> None:
        """Set callback for state changes."""
        self._on_state_change = callback

    def set_on_preview_request(self, callback: Callable[[str], asyncio.Future]) -> None:
        """Set callback for preview mode approval requests."""
        self._on_preview_request = callback

    async def start(self, audio_config: AudioConfig | None = None) -> None:
        """Start the dictation pipeline."""
        if self._state == ListeningState.LISTENING:
            logger.warning("Already listening")
            return

        config = audio_config or AudioConfig()

        try:
            # Initialize speech provider if needed
            if not self._speech.is_available:
                await self._speech.initialize()

            # Start audio capture
            await self._audio.start(config)

            # Start processing loop
            self._is_running = True
            self._task = asyncio.create_task(self._processing_loop())

            self._set_state(ListeningState.LISTENING)
            self._event_bus.publish_sync(Events.LISTENING_STARTED)
            logger.info("Dictation started")

        except Exception as e:
            self._set_state(ListeningState.ERROR)
            self._event_bus.publish_sync(Events.LISTENING_ERROR, error=str(e))
            logger.error(f"Failed to start dictation: {e}")
            raise

    async def stop(self) -> None:
        """Stop the dictation pipeline."""
        self._is_running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        await self._audio.stop()
        self._vad.reset()

        self._set_state(ListeningState.IDLE)
        self._event_bus.publish_sync(Events.LISTENING_STOPPED)
        logger.info("Dictation stopped")

    async def pause(self) -> None:
        """Pause dictation."""
        if self._state == ListeningState.LISTENING:
            await self._audio.pause()
            self._set_state(ListeningState.PAUSED)
            self._event_bus.publish_sync(Events.LISTENING_PAUSED)
            logger.info("Dictation paused")

    async def resume(self) -> None:
        """Resume dictation."""
        if self._state == ListeningState.PAUSED:
            await self._audio.resume()
            self._set_state(ListeningState.LISTENING)
            self._event_bus.publish_sync(Events.LISTENING_RESUMED)
            logger.info("Dictation resumed")

    async def toggle_mode(self) -> None:
        """Cycle through dictation modes."""
        modes = list(DictationMode)
        current_idx = modes.index(self._mode)
        next_idx = (current_idx + 1) % len(modes)
        self.set_mode(modes[next_idx])

    async def _processing_loop(self) -> None:
        """Main audio processing loop."""
        audio_buffer: list[np.ndarray] = []
        buffer_start_time: float = 0.0
        is_accumulating = False

        try:
            async for chunk in self._audio.get_audio_stream():
                if not self._is_running:
                    break

                # Voice Activity Detection
                is_speech = self._vad.process(
                    chunk.data,
                    int(chunk.duration_ms),
                )

                # Emit audio level for UI
                self._event_bus.publish_sync(
                    Events.AUDIO_LEVEL_UPDATE,
                    level=chunk.energy_level,
                )

                if is_speech:
                    if not is_accumulating:
                        is_accumulating = True
                        buffer_start_time = time.time()
                        audio_buffer.clear()
                    audio_buffer.append(chunk.data)
                else:
                    # Speech ended - process buffer
                    if is_accumulating and audio_buffer:
                        is_accumulating = False
                        await self._process_audio_buffer(audio_buffer, buffer_start_time)
                        audio_buffer.clear()

        except asyncio.CancelledError:
            # Process any remaining buffer
            if audio_buffer:
                await self._process_audio_buffer(audio_buffer, buffer_start_time)
        except Exception as e:
            logger.error(f"Processing loop error: {e}")
            self._set_state(ListeningState.ERROR)
            self._event_bus.publish_sync(Events.LISTENING_ERROR, error=str(e))

    async def _process_audio_buffer(
        self, buffer: list[np.ndarray], start_time: float
    ) -> None:
        """Process accumulated audio buffer through speech provider."""
        if not buffer:
            return

        self._set_state(ListeningState.PROCESSING)
        self._event_bus.publish_sync(Events.TRANSCRIPTION_STARTED)

        try:
            # Combine buffer into single array
            audio_data = np.concatenate(buffer)

            # Convert to bytes for provider
            audio_bytes = audio_data.astype(np.int16).tobytes()

            # Transcribe
            transcription = await self._speech.transcribe(audio_bytes)

            if transcription.text.strip():
                self._last_text = transcription.text.strip()

                # Execute based on dictation mode
                await self._execute_dictation(transcription)

                # Save to history
                await self._history.save(transcription)

                # Notify listeners
                self._event_bus.publish_sync(
                    Events.TRANSCRIPTION_COMPLETE,
                    text=transcription.text,
                    confidence=transcription.confidence,
                )

                if self._on_transcription:
                    self._on_transcription(transcription)

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            self._event_bus.publish_sync(Events.TRANSCRIPTION_ERROR, error=str(e))
        finally:
            if self._is_running:
                self._set_state(ListeningState.LISTENING)

    async def _execute_dictation(self, transcription: Transcription) -> None:
        """Execute dictation action based on current mode."""
        text = transcription.text.strip()

        if self._mode == DictationMode.IMMEDIATE:
            # Copy to clipboard and paste immediately
            if self._clipboard.copy_text(text):
                self._event_bus.publish_sync(Events.CLIPBOARD_UPDATED, text=text)

                # Prevent duplicate pastes
                now = time.time()
                if now - self._last_paste_time >= self._min_paste_interval:
                    await asyncio.sleep(0.05)  # Brief delay for clipboard sync
                    if self._keyboard.paste():
                        self._last_paste_time = now
                        self._event_bus.publish_sync(Events.PASTE_EXECUTED, text=text)
                    else:
                        self._event_bus.publish_sync(Events.PASTE_ERROR, error="Paste failed")

        elif self._mode == DictationMode.CLIPBOARD_ONLY:
            # Copy to clipboard only
            if self._clipboard.copy_text(text):
                self._event_bus.publish_sync(Events.CLIPBOARD_UPDATED, text=text)

        elif self._mode == DictationMode.PREVIEW:
            # Request user approval before pasting
            if self._on_preview_request:
                try:
                    approved = await self._on_preview_request(text)
                    if approved:
                        if self._clipboard.copy_text(text):
                            self._event_bus.publish_sync(Events.CLIPBOARD_UPDATED, text=text)
                            self._keyboard.paste()
                            self._event_bus.publish_sync(Events.PASTE_EXECUTED, text=text)
                except Exception as e:
                    logger.error(f"Preview approval error: {e}")
            else:
                # Fallback to clipboard only if no preview handler
                self._clipboard.copy_text(text)

    def _set_state(self, state: ListeningState) -> None:
        """Update state and notify listeners."""
        if self._state != state:
            self._state = state
            if self._on_state_change:
                self._on_state_change(state)
